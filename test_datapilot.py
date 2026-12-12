"""Small regression fixtures, including cases where the agent should stop."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import datapilot as dp


class TestSales(unittest.TestCase):
    rows = dp.read_csv(dp.DEMO)

    def ask(self, question):
        return dp.analyze(self.rows, question)

    def test_decline(self):
        self.assertIn("-18.0%", self.ask("Compare totals"))

    def test_follow_up(self):
        answer = self.ask("Why did sales drop?")
        self.assertIn("inspect region = North", answer)
        self.assertIn("90.0% of gross losses", answer)

    def test_no_extra_investigation(self):
        self.assertNotIn("Follow-up", self.ask("Compare sales"))

    def test_product_ranking(self):
        self.assertIn("460.00", self.ask("Rank products"))

    def test_region_ranking(self):
        self.assertIn("420.00", self.ask("Rank regions"))

    def test_unusual(self):
        self.assertIn("history: 2026-05", self.ask("Find outliers"))

    def test_zero_spread(self):
        self.assertIn("zero", dp.unusual(dict.fromkeys(range(5), 1)))

    def test_short_series(self):
        with self.assertRaises(ValueError):
            dp.unusual({1: 2})

    def test_low_confidence(self):
        with self.assertRaises(ValueError):
            self.ask("Tell a joke")

    def test_forecast(self):
        with self.assertRaises(ValueError):
            self.ask("Forecast growth")

    def test_bad_period(self):
        with self.assertRaises(ValueError):
            dp.analyze(self.rows, "compare totals", "2026-08", "2026-07")

    def test_coverage(self):
        text = "month,sales,area\n2025-01,2,A\n2025-02,1,B"
        self.assertIn("coverage", dp.analyze(dp.read_csv(text), "explain decline"))

    def test_zero_baseline(self):
        rows = dp.read_csv("month,sales\n2025-01,0\n2025-02,1")
        self.assertNotIn("%", dp.analyze(rows, "compare totals"))

    def test_cents(self):
        rows = dp.read_csv("month,sales\n2025-01,0.10\n2025-01,0.20\n2025-02,0.30")
        self.assertIn("No net change", dp.analyze(rows, "why change"))

    def test_bad_amounts(self):
        for bad in ("", "NaN", "2.001", "1e3"):
            with self.assertRaises(ValueError):
                dp.read_csv(f"month,sales\n2025-01,4\n2025-02,{bad}")

    def test_tie(self):
        text = "month,sales,g\n2025-01,1,A\n2025-01,1,B\n2025-02,2,A\n2025-02,2,B"
        self.assertIn("No unique", dp.analyze(dp.read_csv(text), "explain rise"))

    def test_corrupt_split(self):
        with patch("datapilot.breakdown", return_value=({"A": 1}, True)):
            with self.assertRaises(ArithmeticError):
                self.ask("why did sales drop")

    def test_csv_quotes(self):
        rows = dp.read_csv('month,sales,g\n2025-01,1,"A,B"\n2025-02,2,C')
        self.assertEqual(rows[0]["g"], "A,B")

    def test_escape_and_protect_report(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            dp.export(self.rows, "<b>", "<script>", report)
            self.assertIn("&lt;script&gt;", report.read_text(encoding="utf8"))
            with self.assertRaises(FileExistsError):
                dp.export(self.rows, "", "", report)

    def test_switch_focus(self):
        swapped = [dict(row, product=row["region"], region=row["product"]) for row in self.rows]
        self.assertIn("inspect product = North", dp.analyze(swapped, "why drop"))


if __name__ == "__main__":
    unittest.main()
