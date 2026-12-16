import tempfile
import unittest
from pathlib import Path

from quality import run, validate

ROOT = Path(__file__).resolve().parents[1]


class QualityTests(unittest.TestCase):
    def test_sample_reconciliation(self):
        accepted, rejected, summary = validate(ROOT / "data/sample_billing.csv")
        self.assertEqual(summary, {
            "input_rows": 7, "accepted_rows": 3, "rejected_rows": 4,
            "accepted_total_gbp": "89.49"
        })
        self.assertEqual(len({row["billing_id"] for row in accepted}), 3)
        self.assertEqual(rejected[0]["errors"], ["duplicate billing_id"])

    def test_missing_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "bad.csv"
            source.write_text("billing_id\nB1\n")
            with self.assertRaisesRegex(ValueError, "Missing columns"):
                validate(source)

    def test_non_finite_and_sub_penny_amounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "bad.csv"
            source.write_text("billing_id,customer_id,billing_date,amount_gbp\n"
                              "B1,C1,2026-01-01,NaN\n"
                              "B2,C2,2026-01-01,1.001\n")
            _, rejected, summary = validate(source)
            self.assertEqual(summary["rejected_rows"], 2)
            self.assertTrue(all("invalid amount_gbp" in r["errors"] for r in rejected))

    def test_full_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "output"
            run(ROOT / "data/sample_billing.csv", output)
            self.assertEqual({p.name for p in output.iterdir()},
                             {"accepted.json", "rejected.json", "summary.json"})


if __name__ == "__main__":
    unittest.main()
