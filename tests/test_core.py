import copy
import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError
from filingdiff.core import compare
from filingdiff.report import render
from filingdiff.sec import fetch


class FetchTests(unittest.TestCase):
    def _json_response(self, payload):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(payload).encode("utf-8")
        return response

    def test_retries_timeout_then_succeeds(self):
        with patch(
            "filingdiff.sec.urlopen",
            side_effect=[URLError("timed out"), self._json_response({"ok": True})],
        ) as urlopen_mock, patch("filingdiff.sec.time.sleep") as sleep_mock:
            result = fetch("https://example.test/facts", "Dev dev@example.com")
        self.assertEqual(result, {"ok": True})
        self.assertEqual(urlopen_mock.call_count, 2)
        sleep_mock.assert_called_once_with(1)

    def test_retries_rate_limit_then_succeeds(self):
        limited = HTTPError("https://example.test", 503, "Service Unavailable", {}, None)
        with patch(
            "filingdiff.sec.urlopen",
            side_effect=[limited, self._json_response({"ok": True})],
        ) as urlopen_mock, patch("filingdiff.sec.time.sleep") as sleep_mock:
            result = fetch("https://example.test/facts", "Dev dev@example.com")
        self.assertEqual(result, {"ok": True})
        self.assertEqual(urlopen_mock.call_count, 2)
        sleep_mock.assert_called_once_with(1)

    def test_other_http_error_is_not_retried(self):
        missing = HTTPError("https://example.test", 404, "Not Found", {}, None)
        with patch("filingdiff.sec.urlopen", side_effect=missing), patch("filingdiff.sec.time.sleep") as sleep_mock:
            with self.assertRaises(HTTPError):
                fetch("https://example.test/facts", "Dev dev@example.com")
        sleep_mock.assert_not_called()


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).parents[1] / "examples/demo-facts.json").read_text())

    def run_compare(self, **kwargs):
        return compare(self.data, "2023-12-31", "2024-12-31", **kwargs)

    def revenue(self):
        return self.data["facts"]["us-gaap"]["RevenueFromContractWithCustomerExcludingAssessedTax"]["units"]["USD"]

    def test_growth_and_negative_base(self):
        result = self.run_compare()["metrics"]
        self.assertEqual(result[0]["change_pct"], 20)
        self.assertIsNone(result[1]["change_pct"])
        self.assertEqual(result[4]["status"], "unavailable")

    def test_cutoff_excludes_future_disclosure(self):
        self.assertEqual(self.run_compare(as_of="2025-01-01")["metrics"][0]["status"], "unavailable")

    def test_later_revision_does_not_replace_original(self):
        revision = {**self.revenue()[0], "val": 900000000, "filed": "2025-03-01", "accn": "0000000001-25-000002"}
        self.revenue().insert(0, revision)
        self.assertEqual(self.run_compare()["metrics"][0]["before"]["val"], 800000000)

    def test_quarter_is_not_annual(self):
        self.revenue()[1]["start"] = "2024-10-01"
        self.assertEqual(self.run_compare()["metrics"][0]["status"], "unavailable")

    def test_filing_before_period_end_is_rejected(self):
        self.revenue()[0]["filed"] = "2023-06-01"
        self.assertEqual(self.run_compare()["metrics"][0]["status"], "unavailable")

    def test_conflicting_context_is_rejected(self):
        self.revenue().append({**self.revenue()[0], "val": 42})
        self.assertEqual(self.run_compare()["metrics"][0]["status"], "unavailable")

    def test_different_tags_not_combined(self):
        other = self.revenue().pop()
        self.data["facts"]["us-gaap"]["Revenues"] = {"units": {"USD": [other]}}
        self.assertEqual(self.run_compare()["metrics"][0]["status"], "unavailable")

    def test_html_escapes_input(self):
        self.data["entityName"] = '<script>alert(1)</script>'
        page = render(self.run_compare())
        self.assertNotIn('<script>', page)
        self.assertIn('SYNTHETIC DEMO', page)

    def test_no_input_mutation(self):
        before = copy.deepcopy(self.data)
        self.run_compare()
        self.assertEqual(before, self.data)

    def test_date_order(self):
        with self.assertRaises(ValueError):
            compare(self.data, "2024-12-31", "2023-12-31")
