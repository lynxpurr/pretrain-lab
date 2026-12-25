#!/usr/bin/env bash
# The current repository, Python 3.11+ and the historical archives suffice.
set -euo pipefail
r=$(cd "$(dirname "$0")" && pwd)
cd "$r/../.."
py=${PYTHON:-python3}
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS)
sha256sum --strict --quiet -c "$r/inputs.sha256"
"$py" -IB tools/retention_audit.py verify
"$py" -IB - "$r" <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
r = Path(sys.argv[1])
with TemporaryDirectory() as tmp:
    dest = Path(tmp)/"check"
    subprocess.run([sys.executable, "-IB", r/"sensitivity.py", dest], check=True)
    tables = lambda directory: {p.name:p.read_bytes() for p in directory.iterdir()}
    if tables(dest) != tables(r/"posthoc"):
        raise ValueError("F16 sensitivity mismatch")
PY
