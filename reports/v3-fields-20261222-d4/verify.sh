#!/usr/bin/env bash
# Recreate summary tables without loading any weights. Run from the repository root.
set -euo pipefail
r=reports/v3-fields-20261222-d4
py=${PYTHON:-.venv-pre/bin/python}
dest=$(mktemp -d)
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS)
for f in protocol-frozen.txt audit.log controls-test.log sources.sha256 cases/pilot.jsonl cases/positions.csv cases/controls.csv; do
    name="${f/protocol-frozen.txt/protocol.md}"
    want=$(awk -v path="out/v3-fields/20261222-d4/$name" '$2==path {print $1}' "$r/inputs.sha256")
    printf '%s  %s\n' "$want" "$r/$f" | sha256sum --strict --quiet -c -
done
"$py" -IB "$r/snapshot/role_report.py" --folder "$r" --dest "$dest" > "$dest/report.log"
"$py" -IB "$r/check_shortcuts.py" > "$dest/extra-controls.log"
cmp "$r/extra-controls.log" "$dest/extra-controls.log"
"$py" -IB "$r/preference_patterns.py" "$dest/patterns.csv" > "$dest/patterns.log"
cmp "$r/patterns.log" "$dest/patterns.log"
cmp "$r/patterns.csv" "$dest/patterns.csv"
for f in items.csv pairs.csv groups.csv transitions.csv bounds.csv decision.json report.log; do
    cmp "$dest/$f" "$r/$f"
done
echo "D4 source cases, grades, comparisons and stopping decisions match."
