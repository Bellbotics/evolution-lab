import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from enterprise import autonomy, attribution as at, campaign, gguf, runner


SRC = """package example;
class App {
  String note = "🦉";
  String render(String s) {
    return s.substring(1).toLowerCase();
  }
}
"""
FILES = {"src/App.java": SRC.encode()}
LOG = """cpu org.postgresql.jdbc.Driver#read:5 org.hibernate.X#doIt:6 example.App#render:5
cpu org.hibernate.jdbc.M#call:10 example.App#render:5
cpu java.util.ArrayList#get:4
allocation com.fasterxml.jackson.databind.ser.A#write:4 example.App#render:5
allocation com.fasterxml.jackson.databind.deser.X#read:5 example.App#render:5
gc 7000000
observed 3 10"""


class Attribution(unittest.TestCase):
    def test_exclusive_and_separate(self):
        profile = at.summarize(LOG, FILES)
        self.assertEqual(profile["samples"], {"cpu": 3, "allocation": 2})
        self.assertEqual(profile["stages"]["cpu"], dict(orm=1, jdbc=1, runtime=1))
        self.assertEqual(profile["stages"]["allocation"], dict(mapping=1, serialization=1))
        self.assertEqual(profile["gcMs"], 7)
        self.assertEqual(profile["observed"], [3, 10])
        self.assertEqual(profile["sites"][0]["cpu"], 2)
        self.assertNotIn("postgresql", str(profile))

    def test_no_hotspots(self):
        for s in ("", "allocation example.App#render:5", "cpu jdk.M#run:6"):
            with self.assertRaises(ValueError):
                at.select(FILES, at.summarize(s, FILES))

    def test_unverified_model(self):
        with self.assertRaises(ValueError):
            gguf.Qwen32(__file__)

    def test_reasoning_mode(self):
        with patch("enterprise.discover.models", return_value=["qwen3:32b"]), \
             patch("enterprise.discover.local", return_value={"response": '{"replacement":"s"}'}) as call:
            self.assertEqual(campaign.local("qwen3:32b", "query", 2), "s")
            self.assertTrue(call.call_args.args[1]["think"])


@unittest.skipUnless(shutil.which("java"), "JDK required")
class ExpressionEditing(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.mem = autonomy.Memory(self.out / "memory", "v10")
        self.job, = at.select(FILES, at.summarize(LOG, FILES))

    def test_boundaries(self):
        self.assertIn('[[s.substring(1).toLowerCase()]]', at.context(SRC, self.job))
        value = "s.toLowerCase().substring(1)"
        changed = at.apply(SRC, self.job, value+";")
        self.assertEqual(changed, SRC.replace("s.substring(1).toLowerCase()", value))
        for invalid in ["s; } void extra() { int x=1", "s; void()", "return s;", "s /* hidden */",
                        "System.getenv()", "s.substring(1).toLowerCase()", "s; return s"]:
            with self.assertRaises((ValueError, SyntaxError)):
                at.apply(SRC, self.job, invalid)

    def test_repair_against_original(self):
        prompts = []

        def check(code):
            if "broken" in code:
                raise runner.CompilationError("missing symbol")
            return code

        def generate(prompt, n):
            prompts.append(prompt)
            return ["broken(s)", "s.substring(1)"][n]

        result, value = at.propose(SRC, self.job, generate, check, self.mem)
        self.assertIn("return s.substring(1);", result)
        self.assertEqual(value, "s.substring(1)")
        self.assertIn("missing symbol", prompts[1])
        self.assertIn("[[s.substring(1).toLowerCase()]]", prompts[1])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            at.propose(SRC, self.job, generate, check, self.mem)

    def test_autonomous_campaign(self):
        cases = {g: [dict(path="/items?g="+g, status=200, family="item", value={}, name=g, load=True)]
                 for g in ("search", "holdout")}
        files = dict(FILES, **{"cases.json": json.dumps(cases).encode(),
                              "openapi.json": b'{"paths":{"/items":{"get":{"responses":{"200":{}}}}}}'})
        evidence = at.summarize(LOG, FILES)

        def bench(tree, spec, plan=None):
            if plan is None:
                return {}
            return dict(passed=True, samples=[1]*112, p95=10 if tree == files else 9,
                        telemetry=dict(postgres=[], attribution=evidence),
                        profile={c["path"]: dict(mean=1, p95=1) for c in plan["load"]})

        with patch.object(runner, "bench", side_effect=bench):
            report = campaign.experiment(files, {}, None, "test", self.out, self.mem,
                                         lambda *_: "s.substring(1)")
        self.assertEqual(report["version"], 10)
        self.assertFalse(report["control"]["passed"])
        self.assertTrue((self.out / "control.json").exists())
        self.assertEqual(report["trials"][0]["adjusted"], 6/256)
        self.assertTrue(report["trials"][0]["passed"])
        self.assertEqual(report["targets"][0]["method"], "render")
