#!/usr/bin/env bash
set -euo pipefail
r=reports/v3-instruction-20261222-d2
w=out/v3-instruction/20261222-d2
(cd "$r"; sha256sum --strict --quiet -c SHA256SUMS)
sha256sum --strict --quiet -c "$r/inputs.sha256"
sha256sum --strict --quiet -c out/v3-instruction/20261222-d1/inputs.sha256
cmp "$r/protocol-frozen.txt" "$w/protocol.md"
cmp "$r/pilot.jsonl" "$w/cases/pilot.jsonl"
for f in "$r"/raw/*; do cmp "$f" "$w/$(basename "$f")"; done
dest=$(mktemp -d)
.venv-pre/bin/python -IB tools/short_field_pilot.py verify --dest "$dest"
cmp "$r/fields.csv" "$dest/fields.csv"
cmp "$r/grades.csv" "$dest/grades.csv"
echo "All d2 checks passed."
