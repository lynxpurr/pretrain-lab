"""Post-hoc F13 checks from the original answers. Strict scores remain frozen."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
ARMS = ["A", "S0_42", "S0_43", "S0_44", "S2_42", "S2_43", "S2_44"]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def table(name):
    with (ROOT/name).open(newline="") as f:
        return list(csv.DictReader(f))


def lines(name):
    with (ROOT/name).open() as f:
        return list(map(json.loads, f))


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def write(path, rows):
    with path.open("x", newline="") as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def fragment(case, answer):
    """Require the correct numeral as a separate word in a strict subsequence of adjacent words."""
    def words(s):
        return re.findall("[a-z0-9]+", s.lower())
    a, b = words(case["source"]), words(answer)
    n = len(b)
    return n < len(a) and case["number"] in b and any(a[i:i+n] == b for i in range(len(a)-n+1))


def marks(c, r):
    s, q = r["answer"].strip(), c["source"]
    ended = r["stop"] in ("im_end", "eos")
    return dict(exact=ended and s == q, ended=ended, name=c["name"] in re.findall("[a-zA-Z0-9]+", s),
                number=c["number"] in re.findall("[0-9]+", s), continued=s != q and s.startswith(q))


def main(dest):
    example = {"number":"25", "source":"After 25 laps, Amy rested."}
    require(fragment(example, "after 25 laps.") and not fragment(example, "25 Amy") and
            not fragment(example, "125 laps") and not fragment(example, example["source"]), "controls")
    registered = json.loads((ROOT/"candidate-review.json").read_text())
    require(registered["baseline_check"] == sha("gate-audit.log"), "gate audit drift")
    require(registered["report"] == {p.name:sha(p) for p in (ROOT/"baseline").iterdir()},
            "baseline changed after review")
    cases = {c["case_id"]:c for c in lines("prepared/cases.jsonl")}
    require(len(cases) == 128, "source count")
    raw = {a:{r["case_id"]:r for r in lines("raw/"+a+".jsonl")} for a in ARMS}
    stats, pairs, detail, lost = [], [], [], defaultdict(list)
    for arm in ARMS:
        groups, families = defaultdict(list), defaultdict(list)
        totals = Counter()
        for key, c in cases.items():
            a = raw[arm][key]
            row = marks(c,a)
            require(all(a["marks"][k] == v for k,v in row.items()), "wrong mark " + key)
            groups[c["family"], c["order"]].append(row["exact"])
            families[c["family"]].append(row["exact"])
            totals.update(row)
        reference, = [r for r in table("comparison/summary.csv") if r["arm"] == arm and r["order"] == "all"]
        totals["full"] = sum(all(v) for v in groups.values())
        require(all(int(reference[k]) == v for k,v in totals.items()), "aggregate drift")
        stats.append(dict(arm=arm, **totals, all_eight=sum(all(v) for v in families.values()),
                          prefix_including_continued=totals["continued"]+totals["exact"]))
    for seed in ("42", "43", "44"):
        base, added = raw["S0_"+seed], raw["S2_"+seed]
        counts = Counter()
        for key, c in cases.items():
            a, b = marks(c, base[key]), marks(c, added[key])
            gain = b["exact"] and not a["exact"]
            drop = a["exact"] and not b["exact"]
            risk = a["exact"] and not b["name"]
            answer = added[key]["answer"].strip()
            phrase = fragment(c, answer)
            counts.update(dict(gained=gain, gain_after_continued=gain and a["continued"],
                               gain_after_cut=gain and not a["ended"],
                               gain_after_cut_continued=gain and not a["ended"] and a["continued"],
                               lost=drop, exact_to_missing=risk,
                               ended_number=risk and b["ended"] and b["number"],
                               contiguous=risk and phrase, numeral_alone=risk and answer == c["number"],
                               continued_loss=drop and b["continued"]))
            if risk:
                lost[key].append(seed)
                detail.append(dict(seed=seed, family=c["family"], case_id=key, source=c["source"],
                                   output=answer, stop=added[key]["stop"], fragment=int(phrase)))
        item, = [r for r in table("comparison/paired.csv") if r["arm"] == "S2_"+seed and r["order"] == "all"]
        require(all(counts[k] == int(item[k]) for k in ("gained","lost","exact_to_missing")), "pair drift")
        pairs.append(dict(seed=seed, **counts))
    recurrence = table("comparison/recurrence.csv")
    require(all(int(r["drop_seeds"]) == len(lost.get(r["case_id"], [])) for r in recurrence), "repeat drift")
    repeated = []
    for metric in ("drop_seeds", "name_loss_seeds"):
        for n in (1, 2, 3):
            rows = [r for r in recurrence if int(r[metric]) >= n]
            repeated.append(dict(metric=metric, at_least=n, cases=len(rows),
                                 families=len({r["family"] for r in rows}),
                                 name_first=sum(r["order"] == "name_first" for r in rows),
                                 number_first=sum(r["order"] == "number_first" for r in rows)))
    dest.mkdir()
    for name, rows in (("independent",stats), ("turnover",pairs), ("drops",detail), ("repeat",repeated)):
        write(dest/(name+".csv"), rows)
        print(name, len(rows))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
