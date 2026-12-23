"""Count archived field requests, stop reasons and existing labels. No new judgments."""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPORTS = Path(__file__).resolve().parents[1]
D1, D2 = [REPORTS/f"v3-instruction-20261222-{suffix}" for suffix in ("d1", "d2")]
ARMS = ("A", "S0_42", "S2_42", "S0_43", "S2_43", "S0_44", "S2_44")
FIELDS = {"d1": {"name", "number"}, "person": {"name", "code"},
          "event": {"day", "deadline", "capacity"}}
GROUPS = {"d1": 96, "person": 48, "event": 24}


def read(path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def write(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def inventory(dest):
    d1, d2 = read(D1/"cases/keep.jsonl"), read(D2/"pilot.jsonl")
    assert len(d1) == 528 and len(d2) == 168
    with (D2/"grades.csv").open(encoding="utf-8") as f:
        grades = {(r["arm"], r["case_id"]): r for r in csv.DictReader(f)}
    assert len(grades) == len(d2)*len(ARMS)
    unique, coverage, counts = {}, [], defaultdict(Counter)
    for arm in ARMS:
        groups = defaultdict(lambda: defaultdict(dict))
        for cases, path in [(d1,D1/f"raw/{arm}-keep.jsonl"), (d2,D2/f"raw/{arm}-pilot.jsonl")]:
            for c, r in zip(cases, read(path), strict=True):
                assert r["case_id"] == c["case_id"]
                if cases is d1:
                    if c["task"] != "instruction" or c["variant"] not in FIELDS["d1"]:
                        continue
                    task, group, field = "d1", c["source_id"], c["variant"]
                    exact, other = r["marks"]["exact"], False
                else:
                    assert c["messages"] == r["messages"]
                    task, field = c["task"], c["field"]
                    group = c["unit"], c["lang"], c["form"]
                    old = grades[arm, c["case_id"]]
                    exact, other = int(old["exact"]), int(old["other"])
                assert r["stop"] in ("length", "eos", "im_end") and not (exact and other)
                ended = r["stop"] != "length"
                assert ended or not (exact or other)
                status = ("cut" if not ended else "exact" if exact else
                          "other" if other else "pending")
                assert field not in groups[task][group]
                groups[task][group][field] = ended
                counts[task][status] += 1
                key = tuple((m["role"], m["content"]) for m in c["messages"]), r["answer"], r["stop"]
                assert unique.setdefault(key, (task,status)) == (task,status)
        for task, expected in FIELDS.items():
            cells = list(groups[task].values())
            assert len(cells) == GROUPS[task] and all(x.keys() == expected for x in cells)
            coverage.append(dict(arm=arm, task=task, rows=len(expected)*len(cells),
                                 ended=sum(sum(x.values()) for x in cells), groups=len(cells),
                                 all_ended=sum(all(x.values()) for x in cells)))
    distinct = Counter(unique.values())
    workload = [dict(task=t, status=s, rows=counts[t][s], unique=distinct[t,s])
                for t in FIELDS for s in ("cut","exact","other","pending")]
    write(dest/"coverage.csv", coverage)
    write(dest/"workload.csv", workload)
    print("Archived rows:",sum(r["rows"] for r in coverage))
    print("Ended:",sum(r["ended"] for r in coverage))
    print("Distinct pending:",sum(r["unique"] for r in workload if r["status"]=="pending"))


if __name__ == "__main__":
    inventory(Path(sys.argv[1]))
