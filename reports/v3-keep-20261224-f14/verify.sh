#!/usr/bin/env bash
# Recompute the F14 pilot from recorded answers and the pinned F13 sources.
set -euo pipefail
r=$(cd "$(dirname "$0")" && pwd)
cd "$r/../.."
py=${PYTHON:-.venv-pre/bin/python}
if ! command -v "$py" >/dev/null; then py=python3; fi
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS && sha256sum --strict --quiet -c frozen.sha256)
"$py" -IB - "$r" <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import subprocess
import sys
root = Path(sys.argv[1])
with TemporaryDirectory() as tmp:
    dest = Path(tmp)/"diagnostic.csv"
    subprocess.run([sys.executable, "-IB", root/"diagnose.py", dest], check=True)
    if dest.read_bytes() != (root/"diagnostic.csv").read_bytes():
        raise ValueError("diagnostic table drift")
sys.path.insert(0, str(root/"snapshot"))
sys.argv = [str(root/"test_switch_pilot.py")]
runpy.run_path(sys.argv[0], run_name="__main__")
PY
"$py" -IB "$r/snapshot/switch_report.py" verify --root "$r"
