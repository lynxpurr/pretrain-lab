"""Read-only F13 replay. Resample whole contexts, including all eight variants."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_pilot import (BASELINES, CANDIDATES, FAMILIES, ORDERS, ROOT, controls, gate,
                        group_scores, load_rows, require, score, validate, write_csv, write_json)

FAMILY_IDS = tuple(f[0] for f in FAMILIES)
METRICS = ("full", "name_pairs", "number_pairs", "exact", "ended", "name", "substring",
           "number", "continued", "header", "only_number", "tail", "missing")
CONFIG = dict(step=3815, precision="fp32", greedy=True, system=False,
              stop_ids=[0, 2], limit=64, batch_limit=24)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_frozen(root):
    pins = {}
    for line in (root/"frozen.sha256").read_text().splitlines():
        h, name = line.split("  ", 1)
        require(name not in pins and digest(root/name) == h, "input drift: " + name)
        pins[name] = h
    require({"prepared/cases.jsonl", "prepared/positions.csv", "prepared/controls.csv",
             "prepared/audit.json", "protocol-frozen.txt", "references.json",
             "snapshot/copy_pilot.py", "snapshot/copy_results.py"} <= pins.keys(),
            "incomplete frozen inputs")
    cases = load_rows(root/"prepared/cases.jsonl")
    validate(cases)
    with (root/"prepared/controls.csv").open(newline="") as f:
        require(list(csv.DictReader(f)) == [{k:str(v) for k,v in row.items()}
                                           for row in controls(cases)], "controls changed")
    return cases


def join(cases, positions, answers):
    out = []
    for c, g, a in zip(cases, positions, answers, strict=True):
        require(c["case_id"] == g["case_id"] == a["case_id"], "wrong case order")
        require(a["prompt_tokens"] == int(g["prompt_tokens"]), "prompt length")
        n = a["answer_tokens"]
        require(type(n) is int and 0 <= n <= 64 and (n == 64) == (a["stop"] == "length"),
                "stop and token budget disagree")
        m = score(c, a["answer"], a["stop"])
        require(m == a["marks"], "stored marks disagree")
        out.append(dict(c, marks=m))
    return out


def load_arm(root, arm, cases):
    ref = read(root/"references.json")[arm]
    meta = read(root/"raw"/(arm+".json"))
    raw = root/"raw"/(arm+".jsonl")
    expected = dict(**CONFIG, **ref, model=arm, outputs=digest(raw), inputs=digest(root/"frozen.sha256"),
                    cases=digest(root/"prepared/cases.jsonl"))
    if arm in CANDIDATES:
        expected["review"] = digest(root/"candidate-review.json")
    require(all(meta[k] == value for k, value in expected.items()), "metadata mismatch: " + arm)
    with (root/"prepared/positions.csv").open(newline="") as f:
        return join(cases, csv.DictReader(f), load_rows(raw))


def summarize(groups):
    rows = []
    for arm, part in groups.items():
        for order in ("all", *ORDERS):
            g = [r for r in part if order == "all" or r["order"] == order]
            covered = {r["family"] for r in g if r["full"]}
            rows.append(dict(arm=arm, order=order, rows=4*len(g), groups=len(g),
                             families=len(covered),
                             **{k:sum(r[k] for r in g) for k in part[0] if k not in ("family", "order")}))
    return rows


def values(groups, order, metric):
    return np.array([sum(g[metric] for g in groups if g["family"] == f
                         and (order == "all" or order == g["order"])) for f in FAMILY_IDS])


def interval(delta, draws):
    # Always subtract within a family, then draw that family as one cluster.
    low, high = np.percentile(delta[draws].sum(axis=1), [2.5, 97.5])
    omitted = delta.sum() - delta
    return dict(delta=int(delta.sum()), low=float(low), high=float(high),
                omit_min=int(min(omitted)), omit_max=int(max(omitted)))


def contrasts(groups):
    draws = np.random.default_rng(20261223).integers(len(FAMILY_IDS), size=(10000, len(FAMILY_IDS)))
    pairs = [(arm, ORDERS[1], arm, ORDERS[0]) for arm in groups]
    if set(CANDIDATES) <= groups.keys():
        pairs.extend((s2, o, s0, o) for s2, s0 in zip(CANDIDATES, BASELINES[1:], strict=True)
                     for o in ("all", *ORDERS))
    results = []
    for arm, order, base, other in pairs:
        for metric in METRICS:
            x, y = values(groups[arm], order, metric), values(groups[base], other, metric)
            results.append(dict(left=arm, left_order=order, right=base, right_order=other,
                                metric=metric, lhs=int(x.sum()), rhs=int(y.sum()), **interval(x-y, draws)))
    return results


def regressions(arms):
    indexed = {}
    paired = []
    for s2, s0 in zip(CANDIDATES, BASELINES[1:], strict=True):
        rows = []
        for left, right in zip(arms[s2], arms[s0], strict=True):
            require(left["case_id"] == right["case_id"], "unpaired records")
            x, y = left["marks"], right["marks"]
            loss = y["name"] and not x["name"]
            risk = y["exact"] and not x["name"]
            item = dict(family=left["family"], order=left["order"], case_id=left["case_id"])
            events = indexed.setdefault(left["case_id"], item)
            events[s2+"_drop"] = int(risk)
            events[s2+"_name_loss"] = int(loss)
            rows.append(dict(family=left["family"], order=left["order"],
                             gained=int(x["exact"] and not y["exact"]),
                             lost=int(y["exact"] and not x["exact"]),
                             exact_to_missing=int(risk), inexact_to_missing=int(loss and not y["exact"]),
                             exact_to_missing_ended_number=int(risk and x["missing"]),
                             name_gain=int(x["name"] and not y["name"]), name_loss=int(loss)))
        for order in ("all", *ORDERS):
            part = [r for r in rows if order == "all" or r["order"] == order]
            paired.append(dict(arm=s2, order=order, n=len(part),
                               affected_families=len({r["family"] for r in part if r["exact_to_missing"]}),
                               **{k:sum(r[k] for r in part) for k in part[0] if k not in ("family", "order")}))
    for r in indexed.values():
        r["drop_seeds"] = sum(r[a+"_drop"] for a in CANDIDATES)
        r["name_loss_seeds"] = sum(r[a+"_name_loss"] for a in CANDIDATES)
    return paired, list(indexed.values())


def reviewed(root, cases):
    arms = {arm:load_arm(root, arm, cases) for arm in BASELINES}
    decision = gate({a:group_scores(rows) for a, rows in arms.items()})
    require(decision["decision"] == "eligible_for_review" and
            decision == read(root/"baseline/decision.json"), "baseline stop")
    review = read(root/"candidate-review.json")
    require(review["decision"] == "measure_all_three" and review["reason"].strip() and
            review["frozen"] == digest(root/"frozen.sha256") and
            review["baseline"] == digest(root/"baseline/decision.json") and
            review["outputs"] == {a:digest(root/"raw"/(a+".jsonl")) for a in BASELINES},
            "missing or mismatched separate decision")


def report(root, dest, candidate=False):
    cases = check_frozen(root)
    if candidate:
        reviewed(root, cases)
    names = BASELINES + (CANDIDATES if candidate else ())
    arms = {a:load_arm(root, a, cases) for a in names}
    groups = {a:group_scores(rows) for a, rows in arms.items()}
    result = gate({a:groups[a] for a in BASELINES})
    dest.mkdir()
    write_csv(dest/"summary.csv", summarize(groups))
    write_csv(dest/"groups.csv", [dict(arm=a, **r) for a in names for r in groups[a]])
    write_csv(dest/"contrasts.csv", contrasts(groups))
    if candidate:
        paired, recurrence = regressions(arms)
        write_csv(dest/"paired.csv", paired)
        write_csv(dest/"recurrence.csv", recurrence)
    else:
        write_json(dest/"decision.json", result)
    print("Recomputed", len(cases)*len(names), "responses.", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["baseline", "comparison", "verify"])
    p.add_argument("--root", type=Path, default=ROOT)
    args = p.parse_args()
    if args.action != "verify":
        report(args.root, args.root/args.action, args.action == "comparison")
    else:
        with TemporaryDirectory() as tmp:
            has_review = (args.root/"candidate-review.json").exists()
            expected = set(BASELINES + (CANDIDATES if has_review else ()))
            require({p.name for p in (args.root/"raw").iterdir()} ==
                    {a+ext for a in expected for ext in (".json", ".jsonl")}, "missing or extra arm")
            for name in (["baseline", "comparison"] if has_review else ["baseline"]):
                dest = Path(tmp)/name
                report(args.root, dest, name == "comparison")
                stored = args.root/name
                require({f.name:f.read_bytes() for f in dest.iterdir()} ==
                        {f.name:f.read_bytes() for f in stored.iterdir()}, name+" drift")
                print(name, "all files identical")
