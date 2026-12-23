#!/usr/bin/env bash
# CPU replay from the report archives. Requires Python 3.12 and NumPy.
set -euo pipefail
r=reports/v3-review-20261222-d3
py=${PYTHON:-.venv-pre/bin/python}
scratch=$(mktemp -d)
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS)
sha256sum --strict --quiet -c "$r/inputs.sha256"
(cd "$r/review" && sha256sum --strict --quiet -c decisions.sha256)
cmp "$r/review/pilot.csv" "$r/review/pilot-v2.csv"
"$py" -IB "$r/snapshot/short_response_review.py" "$scratch"
cmp "$r/review/anonymous.csv" "$scratch/anonymous.csv"
"$py" -IB "$r/snapshot/short_response_report.py" "$r/review" "$scratch" > "$scratch/report.log"
for file in report.log labels.csv ledger.csv items.csv groups.csv paired.csv confusion.csv; do
  cmp "$r/$file" "$scratch/$file"
done
echo "All D3 tables and the anonymous sheet match the archive."
