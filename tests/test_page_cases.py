import json
import unittest
from unittest.mock import patch

from enterprise import catalog, runner, scenarios
from enterprise.page_cases import freeze
from enterprise.probe import replay


class DeepPages(unittest.TestCase):
    def setUp(self):
        self.path = "/sites?zip=12345&page=501&per_page=10"
        self.value = dict(data=list(range(5000, 5010)),
                          meta=dict(pagination=dict(totalEntries=6000, currentPage=501, perPage=10)))
        self.body = json.dumps(self.value).encode()
        self.case = freeze(self.path, self.body, "pages", 6000, 501, 10)
        self.api = {"/sites": {"get": {"responses": {"200": {}}}}}

    def test_case_and_separation(self):
        catalog.contract(self.api, [self.case])
        sent = runner.probe_case(self.case)
        self.assertEqual(sent, dict(path=self.path, compact=True))
        response = dict(status=200, mime="application/json", **replay.compact(self.value))
        self.assertTrue(scenarios.matches(self.case, response))
        self.assertFalse(scenarios.matches(self.case, dict(response, status=404)))
        self.assertFalse(scenarios.matches(self.case, dict(response, page=None)))
        self.assertFalse(scenarios.matches(self.case, dict(response, mime="text/plain")))

    def test_order_and_types(self):
        original = replay.compact(self.value)
        self.assertEqual(original, replay.compact(dict(reversed(list(self.value.items())))))
        for rows in [self.value["data"][::-1], list(map(str, self.value["data"])), []]:
            self.assertNotEqual(original["valueSha256"], replay.compact(dict(self.value, data=rows))["valueSha256"])

    def test_contract(self):
        for edit in [dict(value={}), dict(valueSha256="1"), dict(valueSha256=123),
                     dict(expectPage={"rows": 4}), dict(expectPage=dict(total=1, rows=2, page=1))]:
            with self.assertRaises(ValueError):
                catalog.contract(self.api, [{**self.case, **edit}])

    def test_reject_false_baseline(self):
        for path, total, page in [(self.path, 5001, 501), (self.path, 6000, 1),
                                  ("https://example.com"+self.path, 6000, 501),
                                  (self.path+"&page=501", 6000, 501)]:
            with self.assertRaises(ValueError):
                freeze(path, self.body, "pages", total, page, 10)
        with self.assertRaises(ValueError):
            freeze(self.path, b" "*262145, "pages", 6000, 501, 10)

    def test_boundary(self):
        for page, size in [(601, 10), (1, 0)]:
            body = json.dumps(dict(meta=dict(pagination=dict(totalEntries=6000, currentPage=page,
                                                             perPage=size)))).encode()
            path = f"/sites?page={page}&per_page={size}"
            case = freeze(path, body, "boundary", 6000, page, size)
            self.assertFalse(case["load"])

    def test_full_payload(self):
        value = dict(data=[{"id": n, "description": "x"*160} for n in range(1000)],
                     meta=dict(pagination=dict(currentPage=6, totalEntries=6000, perPage=1000)))
        body = json.dumps(value).encode()
        case = freeze("/sites?page=6&per_page=1000", body, "large", 6000, 6, 1000)
        with patch.object(replay, "config", {"port": 8888}, create=True), patch.object(
                replay.http.client, "HTTPConnection") as connect:
            response = connect.return_value.getresponse.return_value
            response.status = 200
            response.getheader.return_value = "application/json; charset=utf-8"
            response.read.return_value = body
            result = replay.request(runner.probe_case(case))
            self.assertTrue(scenarios.matches(case, result))
            self.assertEqual(result["bytes"], len(body))
            self.assertNotIn("value", result)
            response.read.return_value = b"a"*262145
            self.assertEqual(replay.request(runner.probe_case(case))["status"], 0)

    def test_partial_page_and_payload_lanes(self):
        from collections import Counter
        from enterprise.validation import balanced

        rows = []
        for family, total, page, size in [
            ("deep", 6000, 501, 10), ("partial", 6003, 601, 10),
            ("payload", 6000, 6, 1000), ("boundary", 6000, 601, 10),
        ]:
            start = (page - 1) * size
            value = dict(data=list(range(start, min(start + size, total))),
                         meta=dict(pagination=dict(currentPage=page, totalEntries=total, perPage=size)))
            rows.append(freeze(f"/sites?page={page}&per_page={size}", json.dumps(value).encode(),
                               family, total, page, size))
        self.assertEqual(rows[1]["expectPage"]["rows"], 3)
        self.assertEqual(Counter(c["family"] for c in balanced(rows, 120, 821)),
                         {"deep": 40, "partial": 40, "payload": 40})

    def test_load_result_must_match_not_just_checks(self):
        good = dict(status=200, ms=2, mime="application/json", **replay.compact(self.value))
        observed = dict(checks=[good])
        stats = dict(samples=[dict(good, valueSha256="0"*64)], elapsed=1, after=dict(calls={}))
        result = scenarios.validate(dict(load=[self.case], checks=[self.case]), observed, stats, 1, 0, 0)
        self.assertEqual(result["loadErrors"], 1)
        self.assertFalse(result["passed"])
