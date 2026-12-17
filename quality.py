"""
Telecom Billing Data Quality and Reconciliation Pipeline.

This programme reads a synthetic telecom billing CSV file,
validates each billing record, separates accepted and rejected
records, and calculates the total accepted billing amount.

Output files:
    accepted.json - Valid billing records
    rejected.json - Invalid records with rejection reasons
    summary.json  - Data quality and reconciliation summary
"""

# Import standard Python libraries.
import argparse
import csv
import json

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


# Define the mandatory columns expected in the input CSV file.
# A set is used to perform efficient column comparisons.
FIELDS = {
    "billing_id",
    "customer_id",
    "billing_date",
    "amount_gbp"
}


def validate(input_path: Path) -> tuple[list[dict], list[dict], dict]:
    """
    Read and validate telecom billing records from a CSV file.

    Args:
        input_path: Path to the input billing CSV file.

    Returns:
        accepted: List of valid billing records.
        rejected: List of invalid records with error details.
        summary: Dictionary containing reconciliation statistics.

    Raises:
        ValueError: If mandatory CSV columns are missing.
    """

    # Initialise lists to store accepted and rejected records.
    accepted = []
    rejected = []

    # Store previously accepted billing IDs.
    # This set is used to identify duplicate billing records.
    seen_ids = set()

    # Initialise the total accepted billing amount.
    # Decimal is used instead of float for financial accuracy.
    total = Decimal("0.00")

    # Open the input CSV file in read mode.
    # UTF-8 supports standard international text characters.
    # newline="" allows the CSV module to handle line endings.
    with input_path.open(newline="", encoding="utf-8") as stream:

        # Read each CSV record as a Python dictionary.
        # Column names become dictionary keys.
        reader = csv.DictReader(stream)

        # Identify mandatory columns missing from the CSV header.
        missing = FIELDS - set(reader.fieldnames or [])

        # Stop processing if any mandatory columns are missing.
        if missing:
            raise ValueError(
                "Missing columns: " + ", ".join(sorted(missing))
            )

        # Process each billing record individually.
        for row in reader:

            # Initialise an error list for the current record.
            # A record may fail more than one validation rule.
            errors = []

            # Extract the required values from the current record.
            # Replace missing values with empty strings.
            # Remove leading and trailing whitespace.
            billing_id = (row.get("billing_id") or "").strip()
            customer_id = (row.get("customer_id") or "").strip()
            raw_date = (row.get("billing_date") or "").strip()
            raw_amount = (row.get("amount_gbp") or "").strip()

            # -----------------------------------------------
            # Validation Rule 1: Billing ID
            # -----------------------------------------------

            # Billing ID must not be empty.
            if not billing_id:
                errors.append("missing billing_id")

            # Billing ID must not duplicate a previously
            # accepted billing record.
            elif billing_id in seen_ids:
                errors.append("duplicate billing_id")

            # -----------------------------------------------
            # Validation Rule 2: Customer ID
            # -----------------------------------------------

            # Customer ID is a mandatory field.
            if not customer_id:
                errors.append("missing customer_id")

            # -----------------------------------------------
            # Validation Rule 3: Billing Date
            # -----------------------------------------------

            try:
                # Convert the input string into a date object.
                # Convert it back into the standard YYYY-MM-DD
                # format and compare it with the original value.
                if date.fromisoformat(raw_date).isoformat() != raw_date:
                    raise ValueError

            except ValueError:
                # Capture invalid dates or incorrect date formats.
                errors.append("invalid billing_date")

            # -----------------------------------------------
            # Validation Rule 4: Billing Amount
            # -----------------------------------------------

            try:
                # Convert the billing amount from string to Decimal.
                amount = Decimal(raw_amount)

                # Reject amounts that:
                # 1. Are not finite numbers (NaN or Infinity).
                # 2. Contain negative values.
                # 3. Contain more than two decimal places.
                if (
                    not amount.is_finite()
                    or amount < 0
                    or amount.as_tuple().exponent < -2
                ):
                    raise ValueError

            except (InvalidOperation, ValueError):
                # Capture invalid numeric or financial values.
                errors.append("invalid amount_gbp")

            # -----------------------------------------------
            # Validation Rule 5: Unexpected Extra Values
            # -----------------------------------------------

            # DictReader uses None as a dictionary key when a
            # record contains more values than the CSV header.
            if None in row:
                errors.append("unexpected extra columns")

            # -----------------------------------------------
            # Classify the current billing record
            # -----------------------------------------------

            if errors:

                # Reject the record if any validation rule fails.
                # Store the CSV line number, billing ID and errors.
                rejected.append({
                    "line": reader.line_num,
                    "billing_id": billing_id,
                    "errors": errors
                })

            else:

                # Accept the record if all validation rules pass.
                # Standardise the billing amount to two decimal places.
                accepted.append({
                    "billing_id": billing_id,
                    "customer_id": customer_id,
                    "billing_date": raw_date,
                    "amount_gbp": format(amount, ".2f")
                })

                # Register the accepted billing ID to prevent
                # subsequent duplicate billing records.
                seen_ids.add(billing_id)

                # Add the valid billing amount to the running total.
                total += amount

    # -------------------------------------------------------
    # Generate the data quality and reconciliation summary
    # -------------------------------------------------------

    summary = {
        "input_rows": len(accepted) + len(rejected),
        "accepted_rows": len(accepted),
        "rejected_rows": len(rejected),
        "accepted_total_gbp": format(total, ".2f")
    }

    # Return all three datasets to the calling function.
    return accepted, rejected, summary


def run(input_path: Path, output_dir: Path) -> dict:
    """
    Execute the billing validation pipeline and generate JSON files.

    Args:
        input_path: Path to the input CSV file.
        output_dir: Directory where output files will be created.

    Returns:
        summary: Dictionary containing reconciliation statistics.
    """

    # Execute the validation function.
    accepted, rejected, summary = validate(input_path)

    # Create the output directory if it does not already exist.
    # parents=True creates any missing parent directories.
    # exist_ok=True prevents an error if the directory exists.
    output_dir.mkdir(parents=True, exist_ok=True)

    # Define the output file names and their corresponding data.
    for name, value in (
        ("accepted", accepted),
        ("rejected", rejected),
        ("summary", summary)
    ):

        # Construct the complete output file path.
        output_path = output_dir / f"{name}.json"

        # Convert Python objects into formatted JSON text.
        # indent=2 improves the readability of the output.
        # Write the JSON content using UTF-8 encoding.
        output_path.write_text(
            json.dumps(value, indent=2) + "\n",
            encoding="utf-8"
        )

    # Return the reconciliation summary.
    return summary

def count_rejected_reason(file_name) -> dict[str,int]:
    error_list = dict()
    with open(f"output/{file_name}",newline="", encoding="utf-8") as jf:
        lines = json.load(jf)
        for line in lines:
            for key,value in line.items():
                if key == "errors":
                    error_list[value[0]] = error_list.get(value[0], 0) + 1

    # Construct the complete output file path.
    output_path = f"output/error_list.json"
    # Convert Python objects into formatted JSON text.
    # indent=2 improves the readability of the output.
    # Write the JSON content using UTF-8 encoding.
    with open(output_path,'w',encoding='utf-8') as wj :
        json.dump(error_list,wj, indent=2)
    return error_list


# -----------------------------------------------------------
# Main programme entry point
# -----------------------------------------------------------

# Execute this section only when the Python file is run directly.
# Do not execute it when the file is imported as a module.
if __name__ == "__main__":

    # Create a command-line argument parser.
    # Use the module docstring as the programme description.
    parser = argparse.ArgumentParser(description=__doc__)

    # Define a mandatory positional argument for the input file.
    # Convert the supplied file path into a Path object.
    parser.add_argument(
        "input",
        type=Path,
        help="Path to the input billing CSV file"
    )

    # Define an optional argument for the output directory.
    # Use the 'output' directory if no value is supplied.
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("output"),
        help="Output directory (default: output)"
    )

    # Read and validate the command-line arguments.
    args = parser.parse_args()

    # Execute the pipeline using the supplied arguments.
    summary = run(args.input, args.output)

    # Display the reconciliation summary in the terminal.
    print(json.dumps(summary, indent=2))
    error_list = count_rejected_reason("rejected.json")
    print(error_list)
