"""Post-hoc cells within the prespecified time and negation analysis, using the raw archive."""
import csv
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
with (root/"cases/keep.jsonl").open() as f:
    cases = list(map(json.loads,f))
rows = []
for path in sorted((root/"raw").glob("*-keep.jsonl")):
    with path.open() as f:
        data = list(map(json.loads,f))
    for variant in ("copy","translate","translate_zh"):
        for negative in (False,True):
            for timed in (False,True):
                part = []
                for c,r in zip(cases,data,strict=True):
                    assert c["case_id"] == r["case_id"]
                    if (c.get("pool"),c["variant"],c.get("negative"),c.get("timed"))==("new",variant,negative,timed):
                        part.append(r["marks"])
                assert len(part)==8
                marks = ("name","number","echo","zh","short_loss","only_number","tail","ended")
                rows.append(dict(arm=path.name.split("-")[0], instruction=variant, negative=int(negative),
                                 timed=int(timed), n=len(part), **{k:sum(r[k] for r in part) for k in marks}))
with Path(sys.argv[1]).open("x", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys(),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
