import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from enterprise import autonomy as a, campaign, runner


def fixture(group="a"):
    return dict(name=group, family="list", status=200, load=True, protect=True,
                path=f"/items?group={group}&page=1&per_page=5", expectPage=dict(total=25, rows=5, page=1))


class V9(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.db = self.out / "memory"
        self.memory = a.Memory(self.db, "scope")

    def test_plan_redaction(self):
        plan = {"Node Type": "Seq Scan", "Actual Rows": 20, "Rows Removed by Filter": 80,
                "Actual Loops": 1, "Filter": "sensitive", "Shared Hit Blocks": 10}
        summary, = a.plans("LAB_PG " + json.dumps([{"Plan": plan, "Execution Time": .2}]))
        self.assertEqual(summary["scans"][0]["filtered"], 80)
        self.assertNotIn("sensitive", str(summary))
        with self.assertRaises(ValueError):
            a.plans("LAB_PG invalid")

    def test_index_scope(self):
        sql = "CREATE INDEX postal ON app.items (zip, id)"
        self.assertEqual(a.index(sql, "app.items", ["zip", "id"]), sql)
        for bad in [sql+"; DROP TABLE x", sql.replace("zip", "other"), sql.replace("app.", "dev."),
                    sql.replace("zip", "id"), sql.replace("zip", "lower(zip)")]:
            with self.assertRaises(ValueError):
                a.index(bad, "app.items", ["zip", "id"])

    @unittest.skipUnless(shutil.which("java"), "Requires JDK")
    def test_ast_unicode_and_scope(self):
        source = 'class X { String marker="😀"; int f(){return 1;} int g(){return 2;} }'
        self.assertEqual(a.edit("X.java", source, "f", "{return 4;}"), source.replace("1", "4"))
        with self.assertRaises(ValueError):
            a.edit("X.java", source, "f", "{return 4;} int h(){return 3;}")
        with self.assertRaises(SyntaxError):
            a.edit("X.java", source, "f", "{return (;}")
        with self.assertRaises(ValueError):
            a.edit("X.java", source, "f", "{System.exit(0); return 3;}")
        with self.assertRaises(ValueError):
            a.span("class X {void f(){} void f(int i){}}", "f")

    def test_compiler_repair_memory(self):
        prompts = []

        def generate(p, n):
            prompts.append(p)
            return ["private-invalid", "fixed"][n]

        def validate(s):
            if s != "fixed":
                raise runner.CompilationError("X.java:4: error: missing symbol")
            return s

        self.assertEqual(a.propose("allocation", "x", "source", "", generate, validate,
                                   self.memory), "fixed")
        self.assertIn("missing symbol", prompts[1])
        self.assertNotIn(b"private-invalid", self.db.read_bytes())
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            a.propose("allocation", "x", "source", "", generate, validate, a.Memory(self.db, "scope"))
        self.assertFalse(a.Memory(self.db, "different").history("x"))

    def test_repair_limit(self):
        attempts = []

        def invalid(raw):
            attempts.append(raw)
            raise SyntaxError("invalid body")

        with self.assertRaises(SyntaxError):
            a.propose("serialization", "x", "s", "", lambda p, n: str(n), invalid, self.memory)
        self.assertEqual(attempts, ["0", "1", "2"])

    def test_expansion(self):
        groups = dict(search=[fixture()], holdout=[fixture("b")])
        requests = list(a.pages(groups, {"list": 10}))
        self.assertEqual(len(requests), 8)
        self.assertEqual(len(set(x[1] for x in requests)), 8)
        self.assertIn(("holdout", "/items?group=b&page=26&per_page=1", "list", 25, 26, 1), requests)
        self.assertFalse(list(a.pages({"search": [dict(fixture(), method="POST")]}, {})))
        with self.assertRaises(ValueError):
            list(a.pages({"search": [dict(fixture(), path="//remote?page=1&per_page=2")]}, {}))
        with self.assertRaises(ValueError):
            a.expand(groups, {}, lambda path: b'{"data":[],"meta":{}}')

    def test_paired(self):
        orders = []

        def measure(trial, rows):
            orders.append(trial)
            return dict(passed=True, samples=[10]*len(rows), p95=9 if trial else 10,
                        profile={fixture()["path"]: dict(p95=2)})

        saved = []
        stats = a.paired([fixture()], {}, measure, lambda blocks: saved.append(list(blocks)))
        self.assertTrue(stats["passed"])
        self.assertEqual(stats["adjusted"], 7/256)
        self.assertEqual(sum(orders[::2]), 4)
        self.assertEqual(orders[::2], [not x for x in orders[1::2]])
        blocks = saved[-1]
        blocks[0]["candidate"]["p95"] = 9.5
        self.assertFalse(a.assess(blocks)["passed"])
        blocks[0]["candidate"]["p95"] = 9
        for block in blocks:
            block["candidate"]["protected"][fixture()["path"]] = 3
        self.assertFalse(a.assess(blocks)["passed"])
        with self.assertRaises(ValueError):
            a.assess(blocks[:-1])

    def test_campaign_independent_and_invalid_response(self):
        groups = {k: [dict(fixture(k), value={})] for k in ["search", "holdout"]}
        for rows in groups.values():
            del rows[0]["expectPage"]
        files = {"cases.json": json.dumps(groups).encode(), "resources/data.sql": b"-- fixture\n",
                 "openapi.json": b'{"paths":{"/items":{"get":{"responses":{"200":{}}}}}}'}
        jobs = [dict(role="database", id=k, table="app.items", columns=[k], query=k,
                     probe=0, fixture="resources/data.sql") for k in ["one", "two"]]

        def bench(tree, spec, plan=None):
            sql = tree["resources/data.sql"]
            self.assertLessEqual(sql.count(b"CREATE"), 1)
            if plan is None:
                return {}
            return dict(passed=b"(two)" not in sql, p95=9 if b"CREATE" in sql else 10,
                        samples=[1]*112, telemetry=dict(postgres=[{}]),
                        profile={r["path"]: dict(mean=1, p95=1) for r in plan["load"]})

        with patch.object(runner, "bench", side_effect=bench):
            report = campaign.experiment(files, {}, jobs, "test", self.out, self.memory,
                                         lambda m, p, n: "CREATE INDEX ix ON app.items (" +
                                         ("one" if "one" in p else "two") + ")")
        self.assertEqual([x["passed"] for x in report["trials"]], [True, False])
        self.assertTrue((self.out / "report.json").exists())

    def test_measurement_refuses_missing_responses(self):
        for bad in [dict(passed=False, samples=[1]*112), dict(passed=True, samples=[1])]:
            with self.assertRaisesRegex(ValueError, "incomplete"):
                a.paired([fixture()], {}, lambda *_: bad, lambda _: None)

    def test_hot_traffic(self):
        rows = [dict(fixture(k), family=k) for k in "abcd"]
        rows += [dict(fixture("x"), family="x", method="POST")]
        load = a.schedule(rows, dict(a=8, b=10, c=4, d=2, x=90), 12)
        self.assertEqual([sum(c["family"] == f for c in load) for f in "abcdx"], [35,35,21,21,0])

    def test_candidate_diagnostics(self):
        job = dict(id="index", role="database", fixture="resources/data.sql", probe=0,
                   table="app.items", columns=["id"], query="id equality")
        files = {"resources/data.sql": b"SELECT 1;\n"}
        sql = "CREATE INDEX ids ON app.items(id)"
        with patch.object(runner, "bench") as bench:
            tree, _, raw = campaign.candidate(files, {}, job, [dict(ms=4)], self.memory, lambda *_: sql)
        self.assertEqual(raw, sql)
        self.assertEqual(tree[job["fixture"]], files[job["fixture"]] + b"\n" + sql.encode() + b";\n")
        bench.assert_called_once_with(tree, {})

    @unittest.skipUnless(shutil.which("java"), "Requires JDK")
    def test_real_compiler_repair_roundtrip(self):
        import subprocess
        src = "class Demo { int size(){return 1;} }"
        attempts = []

        def validate(body):
            code = a.edit("Demo.java", src, "size", body)
            (self.out/"Demo.java").write_text(code)
            proc = subprocess.run(["java", "-m", "jdk.compiler/com.sun.tools.javac.Main",
                                   "-proc:none", "Demo.java"], cwd=self.out, text=True,
                                  capture_output=True, timeout=20)
            if proc.returncode:
                raise runner.CompilationError(proc.stderr)
            return code

        def generate(prompt, n):
            attempts.append(prompt)
            if n:
                self.assertIn("Demo.java:1:", prompt)
                self.assertIn(src, prompt)
                return "{return 2;}"
            return "{return missingVariable;}"

        result = a.propose("allocation", "size", src, "", generate, validate, self.memory)
        self.assertEqual(result, src.replace("1", "2"))
        self.assertTrue((self.out/"Demo.class").exists())
        self.assertEqual(len(attempts), 2)
