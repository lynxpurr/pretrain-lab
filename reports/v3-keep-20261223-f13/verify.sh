#!/usr/bin/env bash
# CPU-only replay from this directory. Requires NumPy and tokenizers.
set -euo pipefail
r=$(cd "$(dirname "$0")" && pwd)
py=${PYTHON:-.venv-pre/bin/python}
if ! command -v "$py" >/dev/null; then py=python3; fi
(cd "$r" && sha256sum --quiet --strict -c SHA256SUMS && sha256sum --quiet --strict -c frozen.sha256)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
"$py" -IB - "$r" <<'PY'
from pathlib import Path
import runpy
import sys
root = Path(sys.argv[1])
sys.path.insert(0, str(root/"snapshot"))
sys.argv = [str(root/"test_copy_pilot.py")]
runpy.run_path(sys.argv[0], run_name="__main__")
PY
"$py" -IB "$r/snapshot/copy_results.py" verify --root "$r"
"$py" -IB "$r/diagnose.py" "$work/posthoc"
diff -r "$r/posthoc" "$work/posthoc"
echo 'F13 archived inputs, both stages and post-hoc checks verified.'
