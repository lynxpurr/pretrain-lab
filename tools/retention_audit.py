"""F16 offline retention audit for archived guards, k1/k2 and d1 development answers."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from retention_checks import checks, identity, screen
from retention_sources import (ARMS, SEEDS, REPORTS, check_history, digest, inventory,
                               require, table, unique)

ARCHIVE = REPORTS/"v3-keep-20261224-f16"
METRICS = {
    "translate": ("ended","literal","source_echo","clean","directed","negative_joint","proxy",
                  "reference","confirmed"),
    "long": ("ended","literals","wide","role","clean","factual","proxy","confirmed"),
}


def write_csv(path, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def review_labels(folder, rows, dest):
    sheet = screen(rows)
    with TemporaryDirectory() as tmp:
        anonymous = Path(tmp)/"anonymous.csv"
        write_csv(anonymous, sheet)
        for line in (folder/"review.sha256").read_text().splitlines():
            h, name = line.split("  ",1)
            require(digest(anonymous if name == anonymous.name else folder/name) == h,
                    "frozen review drift: "+name)
    labels = unique(table(folder/"decisions.csv"),["uid"])
    require(labels.keys() == {(r["uid"],) for r in sheet}, "incomplete review")
    for r in sheet:
        label = labels[r["uid"],]
        require(label["task"] == r["task"] and label["reason"].strip() and label["judgment"].strip(),
                "invalid review")
    counts = Counter((r["task"],r["judgment"]) for r in labels.values())
    write_csv(dest/"review.csv",[dict(task=k, judgment=j, unique=n) for (k,j),n in sorted(counts.items())])
    return labels


def annotate(r, labels):
    m = checks(r)
    prior, uid = r["prior"], identity(r)
    old = prior != "not_reviewed"
    new = not old and (uid,) in labels
    require(not m["wide"] or old or new, "unreviewed wide candidate")
    require(not m["proxy"] or m["wide"], "proxy outside candidate range")
    verdict = prior if old else labels[uid,]["judgment"] if new else "not_reviewed"
    rule = r.get("item_pass",r.get("marks",{}).get("rule_pass"))
    require(not rule or old or new, "unreviewed original rule hit")
    return dict(arm=r["arm"], task=r["task"], pool=r["pool"], lang=r["lang"], unit=r["unit"],
                case_id=r["case_id"], status=r["status"], limit=r["limit"], level=r.get("level",""),
                conflict=int(r["pool"] == "k1" and r.get("time_target") in ("明天","tomorrow")),
                original_rule="" if rule is None else rule, original_screen=r["prior_screen"],
                review="historical" if old else "additional" if new else "not_reviewed",
                uid=uid if new else "", verdict=verdict, reviewed=int(old or new),
                confirmed=int(verdict=="pass"), **m)


def slices(records):
    parts = defaultdict(list)
    for r in records:
        levels = ["all"]
        if r["pool"] == "k1":
            if r["task"] == "translate":
                levels.append("conflict" if r["conflict"] else "clean_time")
            else:
                levels.append("L"+str(r["level"]))
        if r["pool"].startswith("d1_k1_"):
            levels.append("corrected" if r["status"] == "corrected" else "unchanged")
        for subset in levels:
            parts[r["task"],r["pool"],r["lang"],subset,r["arm"]].append(r)
    return parts


def totals(part):
    units = {r["unit"] for r in part}
    passed = {r["unit"] for r in part if r["confirmed"]}
    counts = {k:sum(r[k] for r in part) for k,v in part[0].items()
              if type(v) is int and k not in ("limit","level","original_rule")}
    return dict(n=len(part), units=len(units), success_units=len(passed),
                historical=sum(r["review"] == "historical" for r in part),
                additional=sum(r["review"] == "additional" for r in part),
                rule_hits=sum(r["original_rule"] for r in part) if part[0]["original_rule"] != "" else "",
                **counts)


def pair(candidate, original, metric):
    left = unique(candidate,["case_id"])
    right = unique(original,["case_id"])
    require(left.keys() == right.keys() and all(left[k]["unit"] == right[k]["unit"] for k in left),
            "unpaired sample")
    gains = [left[k]["unit"] for k in left if left[k][metric] > right[k][metric]]
    losses = [left[k]["unit"] for k in left if left[k][metric] < right[k][metric]]
    return dict(metric=metric, n=len(left), s0=sum(r[metric] for r in original),
                s2=sum(r[metric] for r in candidate), gains=len(gains), losses=len(losses),
                delta=len(gains)-len(losses), gain_units=len(set(gains)), loss_units=len(set(losses)))


def eligible(task, pool, subset):
    if pool in ("k2_256", "d1_guards_en"):
        return False
    if pool == "k1" and task == "translate":
        return subset == "clean_time"
    if pool == "d1_k1_en":
        return subset == "corrected"
    return subset == "all"


def decide(parts):
    result = []
    for task,pool,lang,subset in sorted({k[:4] for k in parts}):
        if not eligible(task,pool,subset):
            continue
        row = dict(task=task,pool=pool,lang=lang,subset=subset)
        for seed in SEEDS:
            part = parts[task,pool,lang,subset,"S0_"+str(seed)]
            require(part and not any(r["conflict"] or r["status"] in ("reused","extended")
                                     for r in part), "invalid gate cohort")
            row["n"] = len(part)
            row["units"] = len({r["unit"] for r in part})
            row["success_units_"+str(seed)] = len({r["unit"] for r in part if r["confirmed"]})
        row["decision"] = ("review_design" if all(row["success_units_"+str(s)] >= 2 for s in SEEDS)
                           else "indeterminate")
        result.append(row)
    return result


def summary(records, dest):
    parts = slices(records)
    changes = []
    for kind in METRICS:
        output = []
        for (task,pool,lang,subset,arm),part in sorted(parts.items()):
            if task != kind:
                continue
            fields = dict(pool=pool, lang=lang, subset=subset)
            output.append(dict(**fields, arm=arm, **totals(part)))
            if arm.startswith("S2_"):
                peer = parts[task,pool,lang,subset,arm.replace("S2_", "S0_")]
                for metric in METRICS[kind]:
                    changes.append(dict(task=task, **fields, seed=arm[-2:], **pair(part,peer,metric)))
        write_csv(dest/(kind+".csv"),output)
        write_csv(dest/(kind+"_ledger.csv"),[r for r in records if r["task"] == kind])
    write_csv(dest/"paired.csv",changes)
    gate = decide(parts)
    write_csv(dest/"feasibility.csv",gate)
    decision = dict(eligible=[r for r in gate if r["decision"]=="review_design"],
                    cohorts=len(gate), ac5="indeterminate", new_inference=False)
    with (dest/"decision.json").open("x") as f:
        print(json.dumps(decision,indent=2,sort_keys=True), file=f)
    return decision


def populations(records):
    out = []
    for task in METRICS:
        for arm in ARMS:
            all_rows = [r for r in records if r["arm"] == arm and r["task"]==task]
            part = [r for r in all_rows if r["status"] not in ("extended","reused")]
            out.append(dict(task=task, arm=arm, archived=len(all_rows), distinct_prompts=len(part),
                            reused=sum(r["status"]=="reused" for r in all_rows),
                            extended=sum(r["status"]=="extended" for r in all_rows),
                            conflict=sum(r["conflict"] for r in part), ended=sum(r["ended"] for r in part),
                            wide=sum(r["wide"] for r in part), reviewed=sum(r["reviewed"] for r in part),
                            proxy=sum(r["proxy"] for r in part),
                            proxy_confirmed=sum(r["proxy"] and r["confirmed"] for r in part),
                            confirmed=sum(r["confirmed"] for r in part)))
    return out


def report(folder, dest):
    records = inventory()
    dest.mkdir()
    write_csv(dest/"historical.csv",check_history(records))
    labels = review_labels(folder,records,dest)
    data = [annotate(r,labels) for r in records]
    write_csv(dest/"population.csv",populations(data))
    result = summary(data,dest)
    print(len(records), "archived records,", len(labels), "review decisions,", result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("screen","report","verify"))
    p.add_argument("--root",type=Path,default=ARCHIVE)
    args=p.parse_args()
    if args.stage == "screen":
        write_csv(args.root/"anonymous.csv",screen(inventory()))
    elif args.stage == "report":
        report(args.root,args.root/"tables")
    else:
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)/"tables"
            report(args.root,dest)
            ref = args.root/"tables"
            require({f.name:f.read_bytes() for f in dest.iterdir()} ==
                    {f.name:f.read_bytes() for f in ref.iterdir()}, "F16 archive differs")
            print("Rebuilt anonymous review and all",len(list(dest.iterdir())),"tables")


if __name__ == "__main__":
    main()
