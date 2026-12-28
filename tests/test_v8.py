import json
import subprocess
import time
import unittest
from unittest.mock import patch

from enterprise import evolve, research, runner, validation
from test_evolve import metric


class Experiments(unittest.TestCase):
    def test_family_weights(self):
        rows = [dict(name=k, family=k, status=200, load=True) for k in "aab"]
        rows += [dict(rows[0], family="unsafe", **x) for x in
                 [dict(method="POST"), dict(body=""), dict(fault="error"), dict(status=404)]]
        seq = validation.balanced(rows, 100, 4)
        self.assertEqual(seq, validation.balanced(rows, 100, 4))
        self.assertEqual(sum(r["family"] == "b" for r in seq), 50)
        self.assertFalse(any(r["family"] == "unsafe" for r in seq))

    def test_plan_summary(self):
        rows = validation.plans('LAB_PLAN SELECT * FROM "APP"."DIR" /* APP.DIR.tableScan */ '
                                '/* scanCount: 60001 */ WHERE "LAT" BETWEEN 1 AND 2')
        self.assertEqual(rows[0]["scans"], 60001)
        self.assertEqual(rows[0]["predicates"], ["LAT"])
        self.assertNotIn("SELECT", str(rows))

    def test_exact_gate(self):
        self.assertFalse(validation.verdict([10]*6+[5, 5], 5)["passed"])
        self.assertEqual(validation.verdict([10]*7+[0], 5)["p"], 9/256)
        self.assertFalse(validation.verdict([10]*5, 5)["passed"])

    def test_order_and_regression(self):
        calls = []
        def measure(tree, phase, group, block):
            calls.append((tree, group, block))
            return metric(tree)
        c = dict(goal="performance", minimum=5)
        result = evolve.confirm(100, 80, measure, c)
        self.assertTrue(result["passed"])
        self.assertEqual(sum(x["candidateFirst"] for x in result["blocks"]), 4)
        self.assertEqual([x[2] for x in calls], [i for i in range(1, 9) for _ in range(2)])
        with self.assertRaisesRegex(ValueError, "regression"):
            evolve.confirm(100, 115, measure, c)

    def test_reasoning_request(self):
        name = "qwen3:14b"
        with patch.object(research.discover, "models", return_value=[name]), patch.object(
            research.discover, "local", return_value={"response":'{}'}) as request:
            research.generate(name, "proposal", 1)
            args = request.call_args.args[1]
            self.assertTrue(args["think"])
            self.assertEqual(args["options"]["num_ctx"], 16384)

    def test_diagnostics(self):
        response = subprocess.CompletedProcess([], 1, b"", b"/tmp/X.java:7: error: bad type\nsecret")
        with patch.object(subprocess, "run", return_value=response):
            with self.assertRaises(runner.CompilationError) as err:
                runner.docker("exec", "trial-api", "javac")
            self.assertEqual(str(err.exception), "X.java:7: error: bad type")
            response.stderr = b"Assertion failure"
            with self.assertRaises(ValueError) as err:
                runner.docker("exec", "trial-api", "javac")
            self.assertNotIsInstance(err.exception, runner.CompilationError)

    def test_repair_from_clean_parent(self):
        view, _, _, files = evolve.prepare(dict(demo=True))
        row = dict(path="Items.java", priority=2, cpu=2, allocation=1, signals=[], line=4, refs=[], roles=[])
        report = dict(rank=[row], trace={}, focus="Performance")
        config = dict(research=True, mode="model", model="local", attempts=1, goal="performance", minimum=5)
        r = dict(view, config=config, deadline=time.time()+20, changes=[], trials=[])
        line = files["Items.java"].decode().splitlines()[3]
        responses = [dict(hypothesis="literal", edits=[dict(file=0, start=4, end=4,
                     replacement=line.replace("replaceAll", method))]) for method in ["missing","replace"]]
        with patch.object(evolve, "STOP"), patch.object(evolve, "PAUSE"), patch.object(
            evolve.pr, "images"), patch.object(evolve, "save"), patch.object(
            research, "diagnose", return_value=report), patch.object(
            research, "generate", side_effect=responses) as model, patch.object(
            evolve, "measure", side_effect=[metric(), metric(), runner.CompilationError(
                "Items.java:4: error: cannot find symbol"), metric(80), metric(80), metric()]):
            evolve.STOP.is_set.return_value = evolve.PAUSE.is_set.return_value = False
            evolve.evolve(r, files)
            self.assertIn("cannot find symbol", model.call_args.args[1])
            self.assertEqual(len(r["changes"]), 1)
            self.assertNotIn("missing", r["trials"][0]["patch"])
            self.assertEqual(len(r["trials"][0]["compilerRepairs"]), 1)

    def test_protect_previous_gain(self):
        def run(tree, phase, group, block):
            return dict(metric(80 if tree else 100), protected={"ids": 7 if tree else 5})
        result = evolve.confirm(False, True, run, dict(goal="performance", minimum=5))
        self.assertEqual(result["wins"], 8)
        self.assertFalse(result["passed"])

    def test_focus_rotation(self):
        files = {"Json.java": b"serialize()", "Repo.java": b"findAll()", "Alloc.java": b"new DTO()"}
        report = dict(rank=[dict(path=p, line=1, cpu=1, allocation=2) for p in files])
        trials = []
        for topic in research.PRIORITIES:
            row = research.focused_target(files, report, trials, set())
            self.assertEqual(row["topic"], topic)
            trials.append(dict(row, status="Retained"))
        self.assertIsNone(research.focused_target(files, report, trials, set()))
        self.assertEqual(research.focused_target(files, report, [], {"Json.java"})["path"], "Repo.java")

    def test_focus_requires_local_model_and_paired_runs(self):
        opts = dict(goal="performance", attempts=3, minutes=60, requests=280, load="peak",
                    minimum=5, mode="model", model="test", research=True, traffic="balanced",
                    validate=True, focused=True, consent=True)
        with patch.object(research.discover, "models", return_value=["test"]):
            self.assertTrue(evolve.config(opts)["focused"])
            for override in [dict(validate=False), dict(mode="both"), dict(research=False),
                             dict(traffic="mixed"), dict(goal="cpu")]:
                with self.assertRaises(ValueError):
                    evolve.config({**opts, **override})

    def test_independent_recheck_without_first_edit(self):
        view, _, _, files = evolve.prepare(dict(demo=True))
        paths = ["Items.java", "Orders.java"]
        rows = [dict(path=p, priority=2, cpu=2, allocation=1, signals=[], line=4,
                     refs=[], roles=[], topic=topic) for p, topic in zip(paths, research.PRIORITIES)]
        report = dict(rank=rows, trace={}, focus="Performance")
        c = dict(research=True, mode="model", model="local", attempts=2, goal="performance",
                 focused=True, validate=True, minimum=5)
        r = dict(view, config=c, deadline=time.time()+20, changes=[], trials=[])
        edits = [dict(hypothesis="literal", edits=[dict(file=0, start=4, end=4,
                 replacement=files[p].decode().splitlines()[3].replace("replaceAll", "replace"))])
                 for p in paths]
        def bench(tree, *_):
            return metric(100 - 15 * sum(tree[p] != files[p] for p in paths))
        with patch.object(evolve, "STOP"), patch.object(evolve, "PAUSE"), patch.object(
            evolve.pr, "images"), patch.object(evolve, "save"), patch.object(
            research, "diagnose", return_value=report), patch.object(
            research, "focused_target", side_effect=rows), patch.object(
            research, "generate", side_effect=edits), patch.object(evolve, "measure", side_effect=bench), patch.object(
            evolve, "confirm", side_effect=[dict(passed=True),dict(passed=True),dict(passed=False)]) as verify:
            evolve.STOP.is_set.return_value = evolve.PAUSE.is_set.return_value = False
            evolve.evolve(r, files)
            self.assertEqual(len(r["changes"]), 1)
            self.assertEqual(verify.call_count, 3)
            parent, isolated = verify.call_args.args[:2]
            self.assertEqual(parent, files)
            self.assertEqual(isolated[paths[0]], files[paths[0]])
            self.assertNotEqual(isolated[paths[1]], files[paths[1]])
            self.assertEqual(r["trials"][-1]["status"], "Rejected")
