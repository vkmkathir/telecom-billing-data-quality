"""Validate a synthetic telecom billing CSV and reconcile accepted charges."""
import argparse
import csv
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = {"billing_id", "customer_id", "billing_date", "amount_gbp"}

def validate(input_path: Path) -> tuple[list[dict], list[dict], dict]:
    accepted, rejected = [], []
    seen_ids = set()
    total = Decimal("0.00")
    with input_path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        missing = FIELDS - set(reader.fieldnames or [])
        if missing:
            raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
        for row in reader:
            errors = []
            billing_id = (row.get("billing_id") or "").strip()
            customer_id = (row.get("customer_id") or "").strip()
            raw_date = (row.get("billing_date") or "").strip()
            raw_amount = (row.get("amount_gbp") or "").strip()
            if not billing_id:
                errors.append("missing billing_id")
            elif billing_id in seen_ids:
                errors.append("duplicate billing_id")
            if not customer_id:
                errors.append("missing customer_id")
            try:
                if date.fromisoformat(raw_date).isoformat() != raw_date:
                    raise ValueError
            except ValueError:
                errors.append("invalid billing_date")
            try:
                amount = Decimal(raw_amount)
                if not amount.is_finite() or amount < 0 or amount.as_tuple().exponent < -2:
                    raise ValueError
            except (InvalidOperation, ValueError):
                errors.append("invalid amount_gbp")
            if None in row:
                errors.append("unexpected extra columns")
            if errors:
                rejected.append({"line": reader.line_num, "billing_id": billing_id, "errors": errors})
            else:
                accepted.append({"billing_id": billing_id, "customer_id": customer_id,
                                 "billing_date": raw_date, "amount_gbp": format(amount, ".2f")})
                seen_ids.add(billing_id)
                total += amount
    summary = {"input_rows": len(accepted) + len(rejected), "accepted_rows": len(accepted),
               "rejected_rows": len(rejected), "accepted_total_gbp": format(total, ".2f")}
    return accepted, rejected, summary


def run(input_path: Path, output_dir: Path) -> dict:
    accepted, rejected, summary = validate(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, value in (("accepted", accepted), ("rejected", rejected), ("summary", summary)):
        (output_dir / f"{name}.json").write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output"))
    args = parser.parse_args()
    print(json.dumps(run(args.input, args.output), indent=2))
