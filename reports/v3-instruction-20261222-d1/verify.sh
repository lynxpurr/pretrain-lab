#!/usr/bin/env bash
# Run from the local repository. Temporary files only. No GPU, no training.
set -euo pipefail
r=reports/v3-instruction-20261222-d1
w=out/v3-instruction/20261222-d1
py=.venv-pre/bin/python
(cd "$r"; sha256sum --strict --quiet -c SHA256SUMS)
sha256sum --strict --quiet -c "$r/inputs.sha256"
sha256sum --strict --quiet -c "$r/analysis-inputs.sha256"
cmp "$r/protocol-frozen.txt" "$w/protocol.md"
for f in "$r"/raw/*; do cmp "$f" "$w/$(basename "$f")"; done
scratch=$(mktemp -d)
"$py" -IB "$r/triage.py" > "$scratch/triage.log"
cmp "$r/triage.log" "$scratch/triage.log"
"$py" -IB tools/short_instruction_report.py screen --dest "$scratch"
cmp "$r/anonymous.csv" "$scratch/anonymous.csv"
"$py" -IB tools/short_instruction_report.py report --dest "$scratch" --labels "$r/decisions.csv"
"$py" -IB "$r/summary.py" "$scratch"
for f in reviewed items paired routing notices matched; do
    cmp "$r/$f.csv" "$scratch/$f.csv"
done
"$py" -IB "$r/patterns.py" "$scratch/patterns.csv"
cmp "$r/patterns.csv" "$scratch/patterns.csv"
echo "All d1 checks passed."
