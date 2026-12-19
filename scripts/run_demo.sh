#!/usr/bin/env bash
# Uses only Python's standard library. See docs/quickstart.md for Ollama setup.
set -euo pipefail
cd "$(dirname "$0")/.."
py=${PYTHON:-.venv-pre/bin/python}
if [[ ! -x "$py" && -z "${PYTHON:-}" ]]; then py=python3; fi
exec "$py" -I tools/app_stdlib.py --check-model \
  --port "${PORT:-7860}" --bind "${BIND:-127.0.0.1}" "$@"
