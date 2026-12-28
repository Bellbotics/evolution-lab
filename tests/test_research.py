import tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from enterprise import research as a, evolve as e, telemetry as t, private_run as pr
from test_evolve import metric


class Research(unittest.TestCase):
    def setUp(self):
        self.view, _, _, self.files = e.prepare(dict(demo=True))

    def test_graph(self):
        nodes = self.view["graph"]["nodes"]
        self.assertIn("Items.java", nodes["Store.java"]["refs"])
        self.assertEqual(nodes["Orders.java"]["tests"], 1)
        self.assertNotIn("CheckTest.java", nodes)

    def test_runtime(self):
        f = t.summary(
            "cpu Items#read:5 nested#call:1\nallocation Orders#count:2\ngc 1000000",
            "Hibernate: select fields\n3000000 nanoseconds spent executing 3 JDBC statements",
        )
        self.assertEqual(
            (f["samples"], f["gcMs"], f["jdbc"], f["jdbcMs"], f["sql"]), (1, 1, 3, 3, {"SELECT": 1})
        )
        self.assertIsNone(t.summary("", "")["jdbc"])
        with patch.object(a.runner, "bench", return_value=dict(metric(), telemetry=f, profile={})):
            m = a.diagnose(
                self.files, self.view["spec"], dict(load="normal", requests=30, research=True), 0
            )
        self.assertEqual(m["rank"][0]["path"], "Items.java")
        self.assertEqual(m["rank"][0]["line"], 5)
        paths, prompt = a.context(self.files, m["rank"][0], m, [], "cpu")
        self.assertIn("Store.java", paths)
        self.assertNotIn("CheckTest.java", prompt)

    def test_fault(self):
        with patch.object(a.runner, "bench", return_value=metric(ok=False)):
            with self.assertRaises(RuntimeError):
                a.diagnose(
                    self.files, self.view["spec"], dict(load="normal", requests=30, research=True), 0
                )

    def test_workload(self):
        c = dict(research=True, requests=33, traffic="mixed", load="normal")
        s, h = (a.workload(self.files, c, g) for g in ("search", "holdout"))
        self.assertEqual(len(s["load"]), 33)
        self.assertEqual(len(h["checks"]), 2)
        self.assertNotEqual(s["load"][0]["value"], h["load"][0]["value"])

    def test_protect(self):
        for i, start, end, replacement in [
            (1, 1, 2, "a"),
            (0, 4, 1, "a"),
            (0, -1, 1, "a"),
            (0, 1, 1, "System.exit(0)"),
        ]:
            with self.assertRaises(ValueError):
                a.apply(
                    self.files,
                    ["Items.java"],
                    dict(edits=[dict(file=i, start=start, end=end, replacement=replacement)]),
                )
        with self.assertRaises(ValueError):
            a.review("- validate(arg)\n+ skip(arg)")

    def test_coordinated(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        def profile(files, spec, c, g):
            rank = [
                dict(path=p, line=2, cpu=5, allocation=1, priority=5, refs=[], signals=[], roles=[])
                for p in ("Items.java", "Orders.java")
            ]
            rank[0]["refs"] = ["Orders.java"]
            return dict(rank=rank, trace={}, focus="Performance", generation=g)

        proposal = dict(
            hypothesis="Two independent loops",
            edits=[
                dict(
                    file=i,
                    start=4,
                    end=4,
                    replacement=self.files[p]
                    .decode()
                    .splitlines()[3]
                    .replace(".replaceAll(", ".replace("),
                )
                for i, p in enumerate(["Items.java", "Orders.java"])
            ],
        )
        with patch.object(pr, "ROOT", Path(tmp.name)), patch.object(pr, "images"), patch.object(
            a.discover, "models", return_value=["demo"]
        ), patch.object(a, "diagnose", side_effect=profile) as profiles, patch.object(
            a, "generate", return_value=proposal
        ), patch.object(
            e, "measure", side_effect=[metric(), metric(), metric(50), metric(55), metric()]
        ):
            key = e.handle(
                "start",
                dict(
                    demo=True,
                    token=self.view["token"],
                    approve=True,
                    research=True,
                    mode="model",
                    consent=True,
                    model="demo",
                    minutes=1,
                    attempts=1,
                    goal="performance",
                    load="normal",
                    minimum=5,
                    requests=30,
                ),
            )["id"]
            for _ in range(200):
                if not e.lab.active:
                    break
                time.sleep(0.01)
            r = e.read(key)
            self.assertEqual(len(r["changes"]), 1, r.get("trials"))
            self.assertEqual(profiles.call_count, 2)
            self.assertEqual(len(e.bundle(r["changes"][0])), 2)
            e.handle("review", dict(id=key, decision="Approve", index=0))
            self.assertEqual(e.handle("patch", dict(id=key))["patch"].count("--- a/"), 2)

    def test_correction(self):
        import json

        src = "class X { int f(int i){return i + 0;} }\n"
        row = dict(line=1, path="X.java")
        data = dict(before="i + 0", after="i", reason="Remove identity")
        with patch.object(a.discover, "models", return_value=["local"]), patch.object(
            a.discover, "local", return_value=dict(response=json.dumps(data))
        ):
            change = a.repair("local", src, row, "cpu", "bad response", 1)
            self.assertEqual(
                a.apply({"X.java": src.encode()}, ["X.java"], change)["X.java"],
                src.replace("i + 0", "i"),
            )
            with self.assertRaises(ValueError):
                a.repair("local", src * 2, row, "cpu", "bad response", 1)
            change["edits"][0]["replacement"] = "class X {"
            with self.assertRaisesRegex(ValueError, "Unbalanced"):
                a.apply({"X.java": src.encode()}, ["X.java"], change)

    def test_scoped_deletion(self):
        src = "def work\n  delay()\n  respond()\nend\n"
        goal = "Remove the delay only. Keep the response."
        with patch.object(e.lab.engine, "local", return_value={"response": '{"delete":"delay()"}'}):
            self.assertEqual(e.lab.propose("m", goal, src, "ruby", []), src.replace("  delay()\n", ""))
            with self.assertRaises(ValueError):
                e.lab.propose("m", goal, src * 2, "ruby", [])
            with self.assertRaises(ValueError):
                e.lab.propose("m", goal, "respond()\n", "ruby", [])
