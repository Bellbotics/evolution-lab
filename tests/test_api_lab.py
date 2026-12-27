import base64
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import engine
from enterprise import lab, catalog, scenarios, recipes
from enterprise.probe import twin


class APILab(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(setattr, engine, "HOME", engine.HOME)
        engine.HOME = Path(tmp.name)

    def archive(self, names):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for x in names:
                z.writestr(x, "demo")
        return buf.getvalue()

    def test_relative_only(self):
        for path in ["../temp", "/root", "a/../../main.rb", "a\\b"]:
            with self.assertRaises(ValueError):
                catalog.unpack(self.archive([path]))
        self.assertEqual(
            list(catalog.unpack(self.archive(["r/.env", "r/a.pem", "r/main.rb", "r/.git/x"]))),
            ["main.rb"],
        )

    def test_model_rotation(self):
        for lang in ["java", "ruby"]:
            roles = [lab.directive("rotate", lang, i, {"p95": 123}, "speed") for i in range(3)]
            self.assertEqual([row[0] for row in roles], [lang, "database", "resilience"])
            self.assertTrue(all("123" in row[1] for row in roles))

    def test_monorepo(self):
        archive = base64.b64encode(
            self.archive(["project/services/a/main.rb", "project/other/file.java"])
        ).decode()
        item = lab.inspect(dict(zip=archive, projectRoot="services/a"))
        self.assertEqual(item["sources"], ["main.rb"])
        self.assertIn("services/a", lab.inspect(dict(id=item["id"]))["origin"])
        with self.assertRaises(ValueError):
            lab.inspect(dict(zip=archive, projectRoot="unknown"))

    def test_unconfigured_archive_is_inspection_only(self):
        project = lab.inspect(dict(zip=base64.b64encode(self.archive(["src/file.rb"])).decode()))
        self.assertFalse(project["ready"])
        self.assertTrue(lab.inspect(dict(id=project["id"]))["sources"])
        with self.assertRaisesRegex(ValueError, "approve"):
            lab.launch(dict(projects=[project["id"]]))

    def test_ref_pinning(self):
        with patch.object(
            catalog, "github", side_effect=[dict(sha="abc"), self.archive(["app/a.java"])]
        ) as api:
            files, origin = catalog.read_input(dict(repo="demo/example", ref="feature/test"))
            self.assertEqual(origin, "demo/example@abc")
            self.assertEqual(files, {"a.java": b"demo"})
            self.assertIn("feature%2Ftest", api.call_args_list[0].args[1])
            self.assertTrue(api.call_args.args[1].endswith("/abc"))

    def test_custom_contract(self):
        files = {p.name: p.read_bytes() for p in (catalog.ROOT / "example").iterdir()}
        self.assertEqual(catalog.adapter(files)["file"], "status.rb")
        for bad in (b'"path":"/other"', b'"status":500', b'"method":"POST"'):
            cases = json.loads(files["cases.json"])
            cases["search"][0].update(json.loads(b"{" + bad + b"}"))
            with self.assertRaises(ValueError):
                catalog.adapter({**files, "cases.json": json.dumps(cases)})

    def test_twin(self):
        with patch.object(twin, "DB", str(engine.HOME / "db")):
            twin.setup()
            twin.reset(scenarios.plan()["data"])
            self.assertIsNone(twin.lookup("/item/b/C100")[1])
            self.assertEqual(len(twin.lookup("/bulk/a")[1]), 7)
            for _ in range(2):
                twin.lookup("/receipt/a/test")
            snap = twin.snapshot()
            self.assertEqual(snap["writes"], [("a", "test")])
            self.assertEqual(snap["writes"], snap["audit"])

    def test_shared_data(self):
        rows = json.loads((engine.ROOT / "web/records.json").read_text())
        scenarios.check_records(rows)
        self.assertEqual(scenarios.plan(data=rows["search"])["checks"][0]["value"]["total"], 7)
        with self.assertRaises(ValueError):
            scenarios.check_records(dict(search=rows["search"], holdout=rows["search"]))

    def test_controls(self):
        for lang in ["java", "ruby"]:
            f = lab.source(lang)
            spec = catalog.adapter(f)
            text = f[spec["file"]].decode()
            bad, good = recipes.variants(lang, text)
            self.assertIn("bulk/", good[1])
            self.assertNotEqual(bad[1], text)
            self.assertEqual(len(catalog.inventory(f)["languages"]), 1)

    def test_gate(self):
        plan = scenarios.plan(count=8)
        checks = [
            dict(status=c["status"], value=c["value"], ms=4, mime="application/json")
            for c in plan["checks"]
        ]
        load = [
            dict(status=c["status"], value=c["value"], ms=4, mime="application/json")
            for c in plan["load"]
        ]
        snap = dict(writes=plan["effects"], audit=plan["effects"], calls={"bulk": 8})

        def validate():
            return scenarios.validate(
                plan,
                dict(checks=checks, observed=snap),
                dict(samples=load, after=snap, elapsed=1),
                2,
                1048576,
                8000,
            )

        self.assertTrue(validate()["passed"])
        snap["audit"] = []
        self.assertFalse(validate()["passed"])
        snap["audit"] = plan["effects"]
        checks[0]["value"] = {}
        self.assertFalse(validate()["passed"])

    def test_incomplete_and_foreign_runs(self):
        lab.save(dict(id="b" * 12, status="running"))
        self.assertEqual(lab.read("b" * 12)["status"], "interrupted")
        with self.assertRaises(ValueError):
            lab.read("../x")

    def test_equal_speed_rechecks_retained_baseline(self):
        r = dict(
            id="b" * 12, services=[], reviews=0,
            config=dict(count=12, models=[], rounds=1, goal="performance", profile="normal"),
        )
        with patch.object(lab, "measured", return_value=dict(passed=True, checks=[], p95=10)) as measure:
            lab.process(r, "ruby")
        item = r["services"][0]
        self.assertEqual("Keep baseline", item["decision"])
        self.assertTrue(item["reservedBaseline"]["passed"])
        self.assertNotIn("winner", item)
        self.assertEqual(measure.call_args.args[2], item["source"])
        self.assertNotEqual(measure.call_args.args[3]["checks"], measure.call_args_list[0].args[3]["checks"])

    def test_holdout_blocks(self):
        def simulated(files, spec, code, plan):
            baseline = "bulk/" not in code
            return dict(
                passed=baseline or len(plan["checks"]) == 20, checks=[], p95=50 if baseline else 10
            )

        r = dict(
            id="c" * 12,
            services=[],
            reviews=0,
            config=dict(count=12, models=[], rounds=1, goal="performance", profile="normal"),
        )
        with patch.object(lab, "measured", simulated):
            lab.process(r, "ruby")
        self.assertNotIn("winner", r["services"][0])
        self.assertIn("Blocked", r["services"][0]["decision"])

    def test_publish_requires_confirmation_and_matching_source(self):
        uid = "f" * 12
        service = dict(language="ruby", source="before", winner="after")
        lab.save(dict(id=uid, status="complete", services=[service]))
        form = dict(id=uid, index=0, repo="org/app", path="src/a.rb")
        with patch.object(catalog, "github") as api:
            with self.assertRaisesRegex(ValueError, "Confirm"):
                lab.publish(form)
            api.assert_not_called()
        form["confirm"] = catalog.HOST + "/org/app/src/a.rb"
        prefix = [dict(default_branch="main", full_name="org/app"), dict(sha="ref")]
        with patch.object(
            catalog, "github", side_effect=prefix + [dict(type="file", content="")]
        ) as api:
            with self.assertRaisesRegex(ValueError, "differs"):
                lab.publish(form)
            self.assertEqual(api.call_count, 3)
        with patch.object(
            catalog,
            "github",
            side_effect=prefix
            + [dict(type="file", content="YmVmb3Jl", sha="f"), {}, {}, dict(html_url="ok")],
        ) as api:
            self.assertEqual(lab.publish(form)["url"], "ok")
            self.assertTrue(api.call_args.args[2]["draft"])
            self.assertNotEqual(api.call_args_list[4].args[2]["branch"], "main")
