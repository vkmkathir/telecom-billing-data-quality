
import os
import json
import tempfile
import unittest
from pathlib import Path

from quality import run, validate, count_rejected_reason


# Identify the project root directory.
ROOT = Path(__file__).resolve().parents[1]


class QualityTests(unittest.TestCase):

    def test_sample_reconciliation(self):

        accepted, rejected, summary = validate(
            ROOT / "data/sample_billing.csv"
        )

        self.assertEqual(summary, {
            "input_rows": 7,
            "accepted_rows": 3,
            "rejected_rows": 4,
            "accepted_total_gbp": "89.49"
        })

        self.assertEqual(
            len({row["billing_id"] for row in accepted}), 3
        )

        self.assertEqual(
            rejected[0]["errors"],
            ["duplicate billing_id"]
        )


    def test_missing_schema(self):

        with tempfile.TemporaryDirectory() as tmp:

            source = Path(tmp) / "bad.csv"

            source.write_text(
                "billing_id\nB1\n",
                encoding="utf-8"
            )

            with self.assertRaisesRegex(
                ValueError, "Missing columns"
            ):
                validate(source)


    def test_non_finite_and_sub_penny_amounts(self):

        with tempfile.TemporaryDirectory() as tmp:

            source = Path(tmp) / "bad.csv"

            source.write_text(
                "billing_id,customer_id,billing_date,amount_gbp\n"
                "B1,C1,2026-01-01,NaN\n"
                "B2,C2,2026-01-01,1.001\n",
                encoding="utf-8"
            )

            _, rejected, summary = validate(source)

            self.assertEqual(summary["rejected_rows"], 2)

            self.assertTrue(
                all(
                    "invalid amount_gbp" in r["errors"]
                    for r in rejected
                )
            )


    def test_full_output(self):

        with tempfile.TemporaryDirectory() as tmp:

            output = Path(tmp) / "output"

            run(ROOT / "data/sample_billing.csv", output)

            self.assertEqual(
                {p.name for p in output.iterdir()},
                {
                    "accepted.json",
                    "rejected.json",
                    "summary.json"
                }
            )


    def test_count_rejected_reason(self):

        # Arrange: Prepare sample rejected billing records.
        rejected_records = [
            {
                "billing_id": "B001",
                "errors": ["duplicate billing_id"]
            },
            {
                "billing_id": "B002",
                "errors": ["invalid amount_gbp"]
            },
            {
                "billing_id": "B003",
                "errors": ["duplicate billing_id"]
            }
        ]

        # Define the expected rejection counts.
        expected = {
            "duplicate billing_id": 2,
            "invalid amount_gbp": 1
        }

        # Store the original working directory.
        original_dir = Path.cwd()

        # Create a temporary directory for testing.
        with tempfile.TemporaryDirectory() as tmp:

            try:

                # Change to the temporary working directory.
                os.chdir(tmp)

                # Create the output directory.
                output_dir = Path(tmp) / "output"
                output_dir.mkdir()

                # Construct the input file path.
                input_file = output_dir / "rejected.json"

                # Write sample rejected records to the JSON file.
                with open(
                    input_file, "w", encoding="utf-8"
                ) as f:
                    json.dump(rejected_records, f, indent=2)

                # Act: Execute the function being tested.
                actual = count_rejected_reason("rejected.json")

                # Assert: Verify the returned dictionary.
                self.assertEqual(actual, expected)

                # Verify that the output file has been created.
                output_file = output_dir / "error_list.json"

                self.assertTrue(output_file.exists())

                # Read the generated output JSON file.
                with open(
                    output_file, "r", encoding="utf-8"
                ) as f:
                    actual_output = json.load(f)

                # Verify the contents of the output file.
                self.assertEqual(actual_output, expected)

            finally:

                # Restore the original working directory.
                os.chdir(original_dir)


if __name__ == "__main__":
    unittest.main()
