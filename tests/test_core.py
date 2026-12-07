import copy
import json
from pathlib import Path
import unittest
from filingdiff.core import compare
from filingdiff.report import render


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
