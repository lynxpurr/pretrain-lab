"""Compare existing d1 and F13 copy outputs with one S0 seed. No model is loaded."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import short_copy_regression as d1
from copy_pilot import ORDERS, group_scores, require, score, validate

F13 = d1.REPORTS / "v3-keep-20261223-f13"
PROTOCOL = ("tokenizer", "cases", "precision", "stop_ids", "system", "greedy", "limit", "batch_limit")


def reference(seed):
    manifest = F13/"SHA256SUMS"
    require(d1.digest(manifest) == "4ded2a855acb1bf4335c2479bc7a3ce7e58f23a09fb05c74618b92bdc98b409c",
            "unexpected F13 version")
    pins = {p:h for h,p in (line.split("  ", 1) for line in manifest.read_text().splitlines())}
    base = f"raw/S0_{seed}"
    for p in ("prepared/cases.jsonl", "comparison/recurrence.csv", "references.json",
              base+".jsonl", base+".json"):
        require(d1.digest(F13/p) == pins["./"+p], "F13 reference drift: "+p)
    cases = d1.load_rows(F13/"prepared/cases.jsonl")
    validate(cases)
    with (F13/"comparison/recurrence.csv").open(newline="") as f:
        watch = {r["case_id"] for r in csv.DictReader(f) if r["drop_seeds"] == "3"}
    require(len(watch) == 7, "incomplete F13 regression list")
    return cases, watch, json.loads((F13/(base+".json")).read_text()), d1.load_rows(F13/(base+".jsonl"))


def load_candidate(path, seed, previous, baseline):
    meta = json.loads(path.with_suffix(".json").read_text())
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == meta["outputs"], "F13 output digest mismatch")
    for key in PROTOCOL:
        require(meta[key] == baseline[key], "wrong F13 "+key)
    require(meta["sha256"] == previous["checkpoint_sha256"] and meta["model"] == previous["candidate"],
            "d1 and F13 must identify the same candidate checkpoint")
    if "seed" in meta:
        require(str(meta["seed"]) == str(seed), "F13 candidate seed mismatch")
    known = json.loads((F13/"references.json").read_text())
    if meta["model"] in known:
        require(known[meta["model"]]["sha256"] == meta["sha256"], "wrong historical checkpoint")
    for name, info in known.items():
        if info["sha256"] == meta["sha256"] and name != "A":
            require(name.endswith("_"+str(seed)), "wrong historical seed")
    return meta, list(map(json.loads, raw.splitlines()))


def paired(rows, before, after):
    result = Counter(n=len(rows))
    for c, a, b in zip(rows, before, after, strict=True):
        for key in ("exact", "name", "number", "ended", "continued"):
            result["s0_"+key] += a[key]
            result["candidate_"+key] += b[key]
            result[key+"_gain"] += int(b[key] > a[key])
            result[key+"_loss"] += int(b[key] < a[key])
        result["exact_to_missing"] += int(a["exact"] and not b["name"])
        result["gain_after_continued"] += int(b["exact"] and a["continued"])
    for prefix, marks in (("s0_",before), ("candidate_",after)):
        groups = group_scores([dict(c, marks=m) for c,m in zip(rows, marks, strict=True)])
        result[prefix+"full_groups"] = sum(g["full"] for g in groups)
        result["groups"] = len(groups)
    return result


def run(keep, pilot, seed):
    previous = d1.run(keep, seed)
    cases, watch, baseline, old = reference(seed)
    meta, new = load_candidate(pilot, seed, previous, baseline)
    d1.validate(cases, new, old)
    before, after, examples = [], [], {}
    for c, a, b in zip(cases, old, new, strict=True):
        require(c["case_id"] == a["case_id"], "unpaired F13 reference")
        before.append(score(c, a["answer"], a["stop"]))
        after.append(score(c, b["answer"], b["stop"]))
        if c["case_id"] in watch:
            examples[c["case_id"]] = after[-1]
    require(examples.keys() == watch, "missing F13 known cases")
    parts = {}
    for order in ("all", *ORDERS):
        ids = [i for i,c in enumerate(cases) if order == "all" or c["order"] == order]
        parts[order] = paired(*([items[i] for i in ids] for items in (cases, before, after)))
    return dict(reference=previous["reference"], candidate=meta["model"],
                checkpoint_sha256=meta["sha256"], ac5="indeterminate",
                d1=dict(outputs=previous["answers_sha256"], pools=previous["pools"],
                        known_cases=previous["known_cases"]),
                f13=dict(outputs=meta["outputs"], by_order=parts, known_cases=examples))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--keep", required=True, type=Path, help="d1 keep JSONL with sibling JSON metadata")
    p.add_argument("--pilot", required=True, type=Path, help="F13 JSONL with sibling JSON metadata")
    p.add_argument("--seed", required=True, type=int, choices=(42,43,44), help="paired S0 seed")
    args = p.parse_args()
    print(json.dumps(run(args.keep, args.pilot, args.seed), sort_keys=True, indent=2))
