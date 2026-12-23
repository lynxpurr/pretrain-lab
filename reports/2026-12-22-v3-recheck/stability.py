"""Overlap of successful groups across seeds. Each group gets one row."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

arms = {}
for seed in (42,43,44):
    if seed==42:
        dev = Path("reports/v3-short-20261221-p1/S2-dev.jsonl")
        order = Path("out/v3-replication/20261221-r1/snapshot/seed42/S2-order.jsonl")
    else:
        dev = Path(f"reports/v3-replication-20261221-r1/S2_{seed}-dev.jsonl")
        order = dev.with_name(f"S2_{seed}-order.jsonl")
    groups = defaultdict(dict)
    for path in (dev,order):
        for line in path.read_text().splitlines():
            r=json.loads(line)
            if r["task"] in ("changed","unchanged"):
                correct = r["answer"].strip()==r["expected"] and r["stop"] in ("im_end","eos")
                assert correct == r["strict"]
                key = r.get("mode","base"),r["task"]
                g=groups[r["group_id"]]
                assert key not in g
                g[key] = correct
    assert len(groups)==96 and all(len(g)==6 for g in groups.values())
    arms[seed]=groups
assert arms[42].keys()==arms[43].keys()==arms[44].keys()
rows=[]
for gid in sorted(arms[42]):
    row = dict(group=gid,lang=gid[:2])
    for label, modes in [("pair",["base"]),("six",["base","V","O"])]:
        for seed,groups in arms.items():
            row[f"{label}_{seed}"]=int(all(v for (m,t),v in groups[gid].items() if m in modes))
        row[label+"_seeds"]=sum(row[f"{label}_{s}"] for s in arms)
    rows.append(row)
import sys
with Path(sys.argv[1]).open("x",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
for label in ("pair","six"):
    for lang in ("all","zh","en"):
        group = [r for r in rows if lang=="all" or r["lang"]==lang]
        print(label,lang,dict(sorted(Counter(r[label+"_seeds"] for r in group).items())),
              [sum(r[f"{label}_{s}"] for r in group) for s in arms])
