"""Post-hoc name retention across the original and graded translation sets."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_cases import read_rows
from short_cross_report import paired_counts
from short_eval import table
from short_keep import norm
from short_paired_cases import K2, SEEDS


def read(dataset, seed, arm, folder):
    if dataset == "k1":
        path = folder/f"{arm}_{seed}-k1.jsonl"
    elif seed == 42:
        path = Path("reports/v3-short-20261221-p1")/f"{arm}-guards.jsonl"
    else:
        path = Path("reports/v3-replication-20261221-r1")/f"{arm}_{seed}-guards.jsonl"
    return [r for r in read_rows(path) if r["task"] == "translate"]


def report(folder, dest):
    summary, misses = [], []
    failures = defaultdict(list)
    for dataset in ("guards", "k1"):
        for seed in SEEDS:
            s0, s2 = (read(dataset, seed, arm, folder) for arm in ("S0", "S2"))
            for a, b in zip(s0, s2, strict=True):
                assert all(a[k] == b[k] for k in ("case_id","source","reference","messages","name","number"))
                if b["name"] not in b["answer"]:
                    failures[dataset, b["case_id"]].append(seed)
                    misses.append(dict(dataset=dataset, seed=seed, case_id=b["case_id"],
                                       lang=b["lang"], name=b["name"], negative=int(b["negative"]),
                                       number_kept=int(str(b["number"]) in re.findall("[0-9]+", b["answer"])),
                                       stop=b["stop"], s0_echo=int(norm(a["answer"]) == norm(a["source"])),
                                       source=b["source"], s0=a["answer"], s2=b["answer"]))
            for lang in ("zh","en"):
                def names(rows):
                    return [r["name"] in r["answer"] for r in rows if r["lang"] == lang]
                units = [r["case_id"].split("-")[2] for r in s0 if r["lang"] == lang]
                assert len(units) == (40 if dataset == "guards" else 24)
                summary.append(dict(dataset=dataset, seed=seed, target=lang,
                                    **paired_counts(names(s2), names(s0), units)))
    for row in misses:
        row["seeds_missing"] = len(failures[row["dataset"], row["case_id"]])
    table(dest/"names.csv", summary)
    table(dest/"name_errors.csv", misses)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=K2)
    p.add_argument("--dest", type=Path, required=True)
    args = p.parse_args()
    args.dest.mkdir(exist_ok=True)
    report(args.folder, args.dest)
