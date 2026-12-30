"""Host-side integration tests using synthetic probe responses."""
from copy import deepcopy
from unittest import TestCase, skipUnless
from unittest.mock import patch
from importlib.util import find_spec

from enterprise import scenarios


def evaluate(plan, mutate=None):
    def response(case):
        return dict(status=case["status"], mime="application/json", ms=1, value=deepcopy(case["value"]))

    state = dict(audit=plan["effects"], writes=plan["effects"], calls={"read": 1})
    observed = dict(checks=list(map(response, plan["checks"])), observed=state)
    if mutate:
        mutate(observed["checks"][plan["failureguard"]["a"][0]+1]["value"])
    stats = dict(samples=list(map(response, plan["load"])), after=state, elapsed=1)
    return scenarios.validate(plan, observed, stats, 1, 1, 1)


class Integration(TestCase):
    @patch.dict("os.environ", EVOLUTION_FAILUREGUARD="0")
    def test_default(self):
        plan = scenarios.plan()
        self.assertNotIn("failureguard", plan)
        self.assertTrue(evaluate(plan)["passed"])

    @skipUnless(find_spec("failureguard"), "optional FailureGuard package")
    @patch.dict("os.environ", EVOLUTION_FAILUREGUARD="1")
    def test_guard(self):
        for final in (False, True):
            plan = scenarios.plan(final=final)
            valid = evaluate(plan)
            self.assertTrue(valid["passed"])
            self.assertEqual(sum(c["name"].startswith("FG-") for c in valid["checks"]), 4)
            for mutate, label in [
                (lambda v: v["claims"].reverse(), "FG-001"),
                (lambda v: v["claims"].pop(), "FG-002"),
                (lambda v: v.clear(), "unreadable page"),
            ]:
                result = evaluate(plan, mutate)
                self.assertFalse(result["passed"])
                self.assertTrue(any(label in c["name"] and not c["ok"] for c in result["checks"]))
