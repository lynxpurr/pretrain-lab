"""Paired analysis of the e2 language, prompt and lookup interventions."""
import argparse
from collections import defaultdict
import csv
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_cases import read_rows
from short_eval import digest, grade, table, TOKENIZER
from short_paired_cases import crossed, E1, E2, SEEDS


@lru_cache(maxsize=16)
def samples(n):
    return np.random.default_rng(20261222).integers(n, size=(10000, n))


def paired_counts(left, right, units):
    """Resample complete clusters. Express each replicate's rate difference on the original n."""
    clusters = defaultdict(list)
    for x, y, key in zip(left, right, units, strict=True):
        clusters[key].append(int(x)-int(y))
    if not clusters:
        raise ValueError("No matched observations")
    differences = np.array([v for group in clusters.values() for v in group])
    n = len(clusters)
    totals = np.array([sum(group) for group in clusters.values()])
    sizes = np.array([len(group) for group in clusters.values()])
    dist = totals[samples(n)].sum(axis=1)*differences.size / sizes[samples(n)].sum(axis=1)
    low, high = np.percentile(dist, (2.5, 97.5))
    return dict(units=n, n=differences.size, left=sum(map(int, left)), right=sum(map(int, right)),
                gain=int((differences > 0).sum()), loss=int((differences < 0).sum()),
                delta=int(differences.sum()), low=round(float(low), 3), high=round(float(high), 3))


def checked(folder, arm, split, cases, scorer):
    """Verify joins and every stored mark, including diagnostics, before aggregation."""
    f = folder/f"{arm}-{split}.jsonl"
    meta = json.loads(f.with_suffix(".json").read_text())
    assert meta["model"] == arm and meta["cases"] == digest(folder/"cases"/f"{split}.jsonl")
    assert meta["outputs"] == digest(f) and meta["tokenizer"] == digest(TOKENIZER)
    assert meta["step"] == 3815 and meta["greedy"] and not meta["system"]
    assert meta["stop_ids"] == [0, 2] and meta["precision"] == "fp32"
    assert meta["scorer"] == digest(Path(sys.modules[scorer.__module__].__file__))
    rows = read_rows(f)
    for r, case in zip(rows, cases, strict=True):
        assert all(r[k] == v for k, v in case.items())
        assert all(r[k] == v for k, v in scorer(case, r["answer"], r["stop"]).items())
    assert len({r["case_id"] for r in rows}) == len(rows)
    return meta, {r["case_id"]: r for r in rows}


def state_rows(design, original, added):
    cells = defaultdict(lambda: defaultdict(dict))
    for case in design:
        r = original[case["origin"]] if case["original"] else added[case["case_id"]]
        assert all(case[k] == r[k] for k in ("messages", "target", "source", "expected", "slot"))
        rec = cells[case["lang"], case["variant"]][case["record_id"]]
        rec["domain"] = r["domain"]
        rec[r["task"]] = r["strict"]
        if r["task"] == "unchanged":
            rec["overwritten"] = r["overwritten"]
        elif r["task"] == "lookup":
            rec["ended"] = r["ended"]
            # A necessary condition to rescue strict matching by extending the same prefix.
            rec["extendable"] = not r["ended"] and r["expected"].startswith(r["answer"].strip())
    for records in cells.values():
        for rec in records.values():
            if "lookup" not in rec:
                rec["both"] = rec["changed"] and rec["unchanged"]
    return cells


def exclusions(cases, folder):
    """Exploratory checks for a pilot record and digit strings in longer training turns."""
    pilot = {tuple(m["content"] for m in r["messages"]) for r in read_rows(E1/"cases/pilot.jsonl")}
    hits = set()
    for path in (E1/"overlap-main.csv", folder/"overlap.csv"):
        with path.open() as f:
            for r in csv.DictReader(f):
                if r["triage"] == "BLOCK":
                    raise ValueError("Unresolved overlap")
                if r["triage"] == "value_only" and r["direction"] in ("exact", "forward"):
                    hits.add(r["fragment"])
    return {
        "all": set(),
        "no_bookmark": {r["record_id"] for r in cases if r["domain"] == "书签"},
        "no_pilot": {r["record_id"] for r in cases if tuple(m["content"] for m in r["messages"]) in pilot},
        "no_digit_hit": {r["record_id"] for r in cases if r["expected"] in hits},
    }


def differences(arm, cells, exclude):
    def compare(lang, x, y, metrics, subset="all"):
        a, b = cells[x], cells[y]
        ids = sorted(a.keys() - exclude[subset])
        assert set(ids) <= b.keys() and all(a[i]["domain"] == b[i]["domain"] for i in ids)
        for metric in metrics:
            stats = paired_counts([a[i][metric] for i in ids], [b[i][metric] for i in ids], ids)
            yield dict(arm=arm, lang=lang, subset=subset, lhs="-".join(x), rhs="-".join(y),
                       metric=metric, **stats)

    state = ("unchanged", "changed", "both", "overwritten")
    lookup = ("lookup", "ended", "extendable")
    for lang in ("zh", "en"):
        for x, y in [("H2Q2", "H1Q1"), ("H1Q2", "H1Q1"), ("H2Q2", "H2Q1"),
                     ("H2Q1", "H1Q1"), ("H2Q2", "H1Q2")]:
            for subset in exclude:
                yield from compare(lang, (lang, x), (lang, y), state, subset)
        for x, y in [("k2", "k6"), ("k3", "k6"), ("k4", "k6"), ("k3", "k4")]:
            for subset in exclude:
                yield from compare(lang, (lang, x), (lang, y), lookup, subset)
    for variant in ("H1Q1", "H1Q2", "H2Q1", "H2Q2", "k2", "k3", "k4", "k6"):
        for subset in exclude:
            yield from compare("zh-en", ("zh", variant), ("en", variant),
                               lookup if variant.startswith("k") else state, subset)


def report(folder, dest):
    cases = read_rows(E1/"cases/main.jsonl")
    design = crossed(cases)
    assert design == read_rows(folder/"cases/design.jsonl")
    additions = [r for r in design if not r["original"]]
    assert additions == read_rows(folder/"cases/added.jsonl")
    exclude = exclusions(cases, folder)
    print("Records excluded in each sensitivity check", {key: len(v) for key, v in exclude.items()})
    rows = []
    for seed in SEEDS:
        arm = f"S2_{seed}"
        base, original = checked(E1, arm, "main", cases, grade)
        meta, added = checked(folder, arm, "added", additions, grade)
        assert all(meta[k] == base[k] for k in ("checkpoint", "sha256", "short_limit", "generator"))
        cells = state_rows(design, original, added)
        rows.extend(differences(arm, cells, exclude))
        print(arm, len(added), "added,", len(design)-len(added), "reused")
    dest.mkdir(exist_ok=True)
    table(dest/"paired.csv", rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=E2)
    p.add_argument("--dest", type=Path)
    args = p.parse_args()
    report(args.folder, args.dest or args.folder)
