"""Rebuild F14 tables without loading checkpoints or training data."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_pilot import BASELINES, ORDERS, load_rows, require, write_csv, write_json
from copy_audit import sha, verify
from switch_cases import F13, PIN, REQUESTS, ROOT, check
from switch_score import controls, gate, grade, swapped, triples

SETTINGS = dict(step=3815, precision="fp32", greedy=True, system=False, stop_ids=[0,2],
                limit=64, batch_limit=24)
LABELS = ("full", "name", "number", "bare_name", "bare_number", "echo", "full_plus", "other", "cut")
JOINT = ("full", "name", "number", "both", "full_name", "full_number", "triple", "all_ended",
         "both_ended", "all_prefix", "old_full", "old_full_both")


def read(path):
    return json.loads(path.read_text())


def table(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def inputs(root):
    pins = verify(root/"frozen.sha256", root)
    require(all(root/p in pins for p in ("protocol-frozen.txt","prepared/cases.jsonl",
            "prepared/positions.csv","prepared/audit.json","prepared/controls.csv","snapshot/switch_score.py",
            "snapshot/switch_cases.py","snapshot/switch_report.py","snapshot/switch_run.py")), "missing pin")
    require(sha(F13/"SHA256SUMS") == PIN, "wrong source manifest")
    verify(F13/"SHA256SUMS", F13)
    rows = load_rows(root/"prepared/cases.jsonl")
    check(rows)
    expected = [{k:str(v) for k,v in r.items()} for r in controls(rows)]
    require(expected == table(root/"prepared/controls.csv"), "counterexample drift")
    return rows


def join(cases, positions, responses):
    scored = []
    for r, g, a in zip(cases, positions, responses, strict=True):
        require(r["case_id"] == a["case_id"] == g["case_id"], "wrong case order")
        require(a["prompt_tokens"] == int(g["prompt_tokens"]), "wrong prompt length")
        n = a["answer_tokens"]
        require(type(n) is int and 0 <= n <= 64 and (n == 64) == (a["stop"] == "length"), "bad stop")
        marks = grade(r, a["answer"], a["stop"])
        require(marks == a["marks"], "grade mismatch")
        scored.append(dict(r, marks=marks, gap=int(g["gap"])))
    return scored


def load_arm(root, arm, cases):
    path = root/"raw"/(arm+".jsonl")
    meta = read(path.with_suffix(".json"))
    ref = read(F13/"references.json")[arm]
    expected = dict(**SETTINGS, **ref, model=arm, inputs=sha(root/"frozen.sha256"),
                    outputs=sha(path), cases=sha(root/"prepared/cases.jsonl"))
    require(all(meta[k] == v for k,v in expected.items()), "metadata mismatch "+arm)
    return join(cases, table(root/"prepared/positions.csv"), load_rows(path))


def enrich(scored, arm):
    items = triples(scored)
    old = load_rows(F13/"prepared/cases.jsonl")
    responses = load_rows(F13/"raw"/(arm+".jsonl"))
    for t, c, a, r in zip(items, old, responses, scored[::3], strict=True):
        require(t["source_id"] == c["case_id"] == a["case_id"] == r["source_id"], "old join mismatch")
        flag = int(a["answer"].strip() == c["source"] and a["stop"] in ("im_end","eos"))
        require(flag == a["marks"]["exact"], "old score mismatch")
        t.update(gap=r["gap"], old_full=flag, old_full_both=flag*t["both"])
    return items


def layers(rows, excluded):
    yield "all", rows
    for order in ORDERS:
        yield order, [r for r in rows if r["order"] == order]
    for gap, name in ((0,"equal"), (1,"near")):
        yield name, [r for r in rows if r["gap"] <= gap]
    if excluded:
        yield "without_overlap_families", [r for r in rows if r["family"] not in excluded]


def summarize(arm, scored, items, excluded=()):
    totals, confusion = [], []
    for name, part in layers(items, excluded):
        totals.append(dict(arm=arm, subset=name, n=len(part), families=len({r["family"] for r in part}),
                           **{k:sum(r[k] for r in part) for k in JOINT}))
    for name, part in layers(scored, excluded):
        for task in REQUESTS:
            marks = [r["marks"] for r in part if r["request"] == task]
            labels = Counter(m["label"] for m in marks)
            require(sum(labels.values()) == sum(labels[k] for k in LABELS), "unknown output")
            require(labels[task] == sum(m["exact"] for m in marks), "strict drift")
            confusion.append(dict(arm=arm, subset=name, request=task, n=len(marks),
                                  **{k:labels[k] for k in LABELS},
                                  **{k:sum(m[k] for m in marks) for k in
                                     ("exact","ended","name_present","number_present","prefix","extra","full_prefix")}))
    return totals, confusion


def contrasts(arm, items):
    families = sorted({r["family"] for r in items})
    require(len(families) == 16, "family drift")
    draws = np.random.default_rng(20261224).integers(16, size=(10000,16))
    out = []
    for left, right, order in (("number","name",False),("full","old_full",False),
                               ("full","full",True),("name","name",True),("number","number",True),
                               ("triple","triple",True),("both","both",True)):
        def count(metric, side):
            return np.array([sum(t[metric] for t in items if t["family"] == f and
                                (not order or t["order"] == side)) for f in families])
        x, y = count(left,ORDERS[1]), count(right,ORDERS[0])
        delta = x-y
        low, high = np.percentile(delta[draws].sum(axis=1), [2.5,97.5])
        out.append(dict(arm=arm, left=left, right=right, comparison="number_first_vs_name_first" if order
                        else "paired_targets", n=64 if order else 128, lhs=int(x.sum()), rhs=int(y.sum()),
                        gain=sum(t[left] > t[right] for t in items) if not order else "",
                        loss=sum(t[left] < t[right] for t in items) if not order else "",
                        delta=int(delta.sum()), low=float(low), high=float(high)))
    return out


def report(root, dest):
    cases = inputs(root)
    excluded = read(root/"prepared/fragment-review.json")["affected_families"]
    require({p.name for p in (root/"raw").iterdir()} ==
            {a+s for a in BASELINES for s in (".json",".jsonl")}, "unexpected raw files")
    by_arm, totals, confusions, order_rows, details, differences = {}, [], [], [], [], []
    for arm in BASELINES:
        scored = load_arm(root, arm, cases)
        items = enrich(scored, arm)
        by_arm[arm] = items
        t, c = summarize(arm, scored, items, excluded)
        totals.extend(t)
        confusions.extend(c)
        differences.extend(contrasts(arm, items))
        order_rows.extend(dict(arm=arm, **r) for r in swapped(items))
        details.extend(dict(arm=arm, **r) for r in items)
        print(arm, t[0])
    decision = gate(by_arm)
    dest.mkdir()
    for name, rows in (("summary",totals), ("confusion",confusions), ("changes",differences),
                       ("triple",details), ("swap",order_rows)):
        write_csv(dest/(name+".csv"), rows)
    write_json(dest/"decision.json", decision)
    print("Decision", decision)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("report","verify"))
    p.add_argument("--root", type=Path, default=ROOT)
    args = p.parse_args()
    stored = args.root/"baseline"
    if args.action == "report":
        report(args.root, stored)
    else:
        with TemporaryDirectory() as temp:
            dest = Path(temp)/"baseline"
            report(args.root, dest)
            require({f.name:f.read_bytes() for f in dest.iterdir()} ==
                    {f.name:f.read_bytes() for f in stored.iterdir()}, "table drift")
            print("F14 all tables and the stop decision verified.")
