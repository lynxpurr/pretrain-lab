#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here" && sha256sum --strict --quiet -c SHA256SUMS)
python3 -IB "$here/test_review.py"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
python3 -IB "$here/recompute.py" "$work/tables"
diff -r "$here/tables" "$work/tables"
echo 'F12 archived d1 inputs, regression checks and all five tables verified.'
