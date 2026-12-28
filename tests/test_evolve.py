import base64
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from enterprise import discover as d, evolve as e, lab, private_run as pr
from test_private import fixture


def metric(speed=100, ok=True):
    return dict(
        passed=ok,
        p95=speed,
        cpu=speed,
        memory=speed,
        rps=1000 / speed,
        downstream=0,
        checks=[],
        wall=1,
        loadErrors=0,
    )


class Evolution(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for ctx in [
            patch.object(pr, "ROOT", Path(tmp.name)),
            patch.object(pr, "images"),
            patch.object(e, "measure", side_effect=self.measured),
        ]:
            ctx.start()
            self.addCleanup(ctx.stop)
        self.c = dict(
            demo=True,
            token=e.prepare(dict(demo=True))[0]["token"],
            approve=True,
            minutes=1,
            requests=20,
            attempts=2,
            minimum=5,
            load="normal",
            mode="rules",
            goal="performance",
        )
        self.trees = []

    def measured(self, files, spec, group, c):
        changed = [k for k, v in files.items() if b".replace(" in v]
        self.trees.append(changed)
        return metric(100 - 20 * len(changed))

    def execute(self, action="start", **extra):
        key = e.handle(action, {**self.c, **extra})["id"]
        for _ in range(300):
            if lab.active is None:
                break
            time.sleep(0.01)
        self.assertIsNone(lab.active)
        return e.read(key)

    def test_chain(self):
        r = self.execute()
        self.assertEqual([t["parent"] for t in r["trials"]], [0, 1])
        self.assertEqual(len(r["changes"]), 2)
        self.assertEqual(len(self.trees[-2]), 2)
        self.assertEqual(len(self.trees[-1]), 1)
        self.assertNotIn("changes", e.public(r))
        self.assertEqual(e.prepare(self.c)[1], (e.root(r["id"]) / "original.zip").read_bytes())
        e.handle("review", dict(id=r["id"], decision="Reject", index=0))
        with self.assertRaises(ValueError):
            self.execute("continue", id=r["id"])

    def test_restart(self):
        r = self.execute(attempts=1)
        r = self.execute("continue", id=r["id"])
        self.assertEqual(len(r["changes"]), 2)
        self.assertEqual(len(r["trials"]), 2)

    def test_guards(self):
        for change in [
            dict(approve=False),
            dict(token="bad"),
            dict(mode="model"),
            dict(minutes=721),
            dict(attempts=501),
            dict(minimum=0),
        ]:
            with self.assertRaises(ValueError):
                self.execute(**change)

    def test_pause(self):
        with patch.object(pr, "images", side_effect=lambda *args: e.PAUSE.set()):
            r = self.execute()
        self.assertEqual(r["status"], "paused")
        self.assertFalse(r["trials"])
        self.assertEqual(self.execute("continue", id=r["id"])["status"], "complete")

    def test_stop(self):
        with patch.object(pr, "images", side_effect=lambda *args: e.STOP.set()):
            self.assertEqual(self.execute()["status"], "stopped")

    def test_no_gain(self):
        with patch.object(e, "measure", return_value=metric()):
            r = self.execute()
        self.assertFalse(r["changes"])
        self.assertEqual(len(r["trials"]), 2)

    def test_holdout(self):
        with patch.object(
            e, "measure", side_effect=[metric(), metric(), metric(50), metric(40, False), metric()]
        ):
            self.assertFalse(self.execute(attempts=1)["changes"])

    def test_no_supplied_answer(self):
        raw, p = fixture()
        profile = json.loads(p)
        profile["edits"] = "deliberately invalid"
        view, _, _, files = e.prepare(
            dict(zip=base64.b64encode(raw).decode(), profile=json.dumps(profile))
        )
        self.assertIn(b"sleep(25)", files["Basket.java"])
        self.assertFalse(view["rules"])

    def test_model_inherits_previous(self):
        def edit(model, s, row, goal, history, n):
            return "literal", s.replace(".replaceAll(", ".replace(")

        with patch.object(d, "models", return_value=["local"]), patch.object(
            d, "generate", side_effect=edit
        ) as ai:
            r = self.execute(mode="model", consent=True, model="local")
            self.assertEqual(len(r["changes"]), 2)
            self.assertEqual(ai.call_args.args[4][0]["status"], "Retained")

    def test_schema(self):
        with patch.object(
            d,
            "local",
            side_effect=[
                {"models": [dict(name="demo")]},
                {"response": json.dumps(dict(reason="cost", before="old", after="new"))},
            ],
        ):
            self.assertEqual(
                d.generate("demo", "old", dict(line=1, path="a.java", signals=[]), "cpu", [], 1)[1],
                "new",
            )

    def test_metrics(self):
        for g in e.GOALS:
            self.assertFalse(e.qualifies(metric(130), metric(), dict(goal=g, minimum=5)))

    def test_spike_not_a_win(self):
        with patch.object(
            e, "measure", side_effect=[metric(), metric(), metric(70), metric(99), metric(180)]
        ):
            r = self.execute(attempts=1)
        self.assertEqual(r["trials"][0]["gain"], 1)
        self.assertFalse(r["changes"])

    def test_export_only_approved_prefix(self):
        r = self.execute()
        args = dict(id=r["id"])
        with self.assertRaises(ValueError):
            e.handle("patch", args)
        e.handle("review", dict(args, decision="Approve", index=1))
        with self.assertRaises(ValueError):
            e.handle("patch", args)
        e.handle("review", dict(args, decision="Approve", index=0))
        self.assertEqual(e.handle("patch", args)["patch"].count("--- a/"), 2)
        e.handle("review", dict(args, decision="Reject", index=1))
        self.assertEqual(e.handle("patch", args)["patch"].count("--- a/"), 1)

    def test_no_network_when_rules_only(self):
        with patch.object(d, "local", side_effect=AssertionError) as model:
            self.execute()
            model.assert_not_called()

    def test_limit_boundary(self):
        with patch.object(e.time, "time", side_effect=[0, 0, 1000, 1000, 1000, 1000, 1000]):
            r = self.execute()
        self.assertEqual(r["status"], "paused")
        self.assertFalse(r["trials"])

    def test_bad_model_edit(self):
        with patch.object(
            d,
            "local",
            side_effect=[
                {"models": [dict(name="demo")]},
                {"response": json.dumps(dict(reason="ambiguous", before="old", after="new"))},
            ],
        ):
            with self.assertRaises(ValueError):
                d.generate("demo", "old old", dict(line=1, path="a.java", signals=[]), "cpu", [], 1)

    def test_cloud_exclusion(self):
        with patch.object(
            d,
            "local",
            return_value=dict(
                models=[dict(name="x-cloud"), dict(name="y", remote_host="any"), dict(name="local")]
            ),
        ):
            self.assertEqual(d.models(), ["local"])
