# Telecom Billing Data Quality Pipeline

A learning portfolio starter for validating synthetic telecom billing records and
reconciling accepted GBP charges. The goal is to demonstrate Python, data quality,
testing and revenue assurance concepts without exposing any employer or customer data.

## Run locally

Requires Python 3.11 or newer; no third-party packages.

```bash
python3 quality.py data/sample_billing.csv --output output
python3 -m unittest discover -s tests -v
```

## Design

Synthetic CSV → schema check → row validation and duplicate detection →
accepted and rejected JSON → reconciliation summary.

The demo returns 7 input records, 3 accepted, 4 rejected and £89.49 in accepted charges.

This is a learning prototype: the first valid billing ID is accepted; subsequent
valid duplicates are quarantined. Amounts must be non-negative and have at most
two decimal places. Credit notes, currency conversion, access control,
large-volume processing and production-grade audit and reconciliation are not
implemented. The total covers accepted records only.

## Extend the project yourself

- Phase 1: Add business rules and tests, including empty files and invalid input.
- Phase 2: Add CSV output, structured logging, a source total and reconciliation checks.
- Phase 3: Load accepted data into SQLite and write SQL quality reports.
- Phase 4: Add a larger generated dataset, PySpark and Bronze/Silver/Gold layers.
- Phase 5: Assess an optional ML anomaly detection feature on synthetic charges.

Commit each small change, run tests, and record the results in your own words.
Publish a short LinkedIn post explaining what you personally implemented and
what you learned. Keep real customer records, credentials, and proprietary code out
of this repository.

## Suggested GitHub workflow

Create a new, empty repository on your GitHub account named
`telecom-billing-data-quality`. From the unzipped project directory:

```bash
git init
git add .
git commit -m "Initial data quality pipeline"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/telecom-billing-data-quality.git
git push -u origin main
```

Replace YOUR_USERNAME with your GitHub username. The included GitHub Actions
workflow is configured to run unit tests on pushes and pull requests. It has not
been run on GitHub yet; verify it there after publishing.
