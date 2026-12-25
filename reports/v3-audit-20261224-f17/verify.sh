#!/usr/bin/env bash
# Without --local this validates only archived digests, controls and count consistency.
set -euo pipefail
r=$(cd "$(dirname "$0")" && pwd)
cd "$r/../.."
py=${PYTHON:-.venv-pre/bin/python}
if ! command -v "$py" >/dev/null; then py=python3; fi
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS)
sha256sum --strict --quiet -c "$r/inputs.sha256"
"$py" -IB tests/test_retention_supply.py
"$py" -IB - "$r" <<'PY'
from pathlib import Path
import csv
import sys
r = Path(sys.argv[1])
def read(name):
    with (r/name).open(newline="") as f:
        return list(csv.DictReader(f))
def require(ok):
    if not ok:
        raise ValueError("F17 denominator mismatch")
pop = read("population.csv")
require([p["source"] for p in pop] == ["base","added"])
for row in pop:
    require(int(row["complete"]) == int(row["pairs"])+int(row["other_predecessor"]))
    require(int(row["headers"]) == int(row["complete"])+int(row["empty"])+int(row["cut"]))
features = read("features.csv")
for p in pop:
    counts = {x["feature"]:int(x["rows"]) for x in features if x["source"]==p["source"]}
    require(counts["translation"] == sum(counts["translate_"+k] for k in ("en","zh","ambiguous")))
    require(counts["notice"] >= counts["notice_write"] >= counts["notice_date_capacity"]
            >= counts["notice_with_deadline"] >= counts["notice_with_preparation"])
    require(all(int(x["unique_pairs"])<=int(x["rows"])<=int(p["pairs"])
                for x in features if x["source"]==p["source"]))
base = {x["feature"]:x for x in features if x["source"]=="base"}
for row in read("independent.csv"):
    if row["feature"] in base:
        require(all(row[k]==base[row["feature"]][k] for k in ("rows","unique_pairs")))
print("F17 archived denominators and cross-checks verified.")
PY
case "${1:-}" in
  "") exit 0 ;;
  --local) ;;
  *) echo "usage: bash $0 [--local]" >&2; exit 2 ;;
esac
sha256sum --strict --quiet -c "$r/local-inputs.sha256"
"$py" -IB - "$r" <<'PY'
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
r = Path(sys.argv[1])
with TemporaryDirectory() as tmp:
    d = Path(tmp)
    subprocess.run([sys.executable, "-IB", "tools/retention_supply.py", d/"tables"], check=True)
    subprocess.run([sys.executable, "-IB", r/"crosscheck.py", d/"tables/independent.csv"], check=True)
    for name in ("population.csv", "features.csv", "independent.csv"):
        if (r/name).read_bytes() != (d/"tables"/name).read_bytes():
            raise ValueError("F17 mismatch: "+name)
print("F17 local replay matched all three tables.")
PY
