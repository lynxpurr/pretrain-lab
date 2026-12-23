#!/usr/bin/env bash
# Owner check for v1.1.0 staging. See --help for offline and download checks.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv-pre/bin/python
if [[ ! -x "$PY" ]]; then PY=python3; fi
exec "$PY" -I tools/verify_release.py "$@"
