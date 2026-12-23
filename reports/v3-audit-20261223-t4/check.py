"""Recompute the T4 support counts from the public tables using only Python."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = ("base", "added")


def table(name):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def count(cells, dims, pooled, mixed):
    totals = defaultdict(Counter)
    for raw in cells:
        row = dict(raw)
        if pooled and row["history"] == "first":
            row["history"] = "single"
        if mixed and row["lang"] == "mixed":
            row["lang"] = "zh"
        k = tuple(row[d] for d in dims)
        for s in SOURCES:
            totals[k][s] += int(row[s + "_rows"])
    matches = [c for c in totals.values() if min(c.values()) > 0]
    return (len(matches), *(sum(c[s] for c in matches) for s in SOURCES),
            sum(min(c.values()) for c in matches))


def main():
    cells = table("summary/cells.csv")
    requests = table("summary/request_support.csv")
    funnel = {r["stage"]: r for r in table("summary/funnel.csv")}
    populations = table("summary/population.csv")
    literal = table("literal.csv")
    d4 = table("summary/d4.csv")
    totals = json.loads((ROOT / "totals.json").read_text())
    for s in SOURCES:
        t = totals[s]
        closed = sum(int(r["rows"]) for r in populations if r["source"] == s)
        require(closed + t.get("empty", 0) + t.get("cut", 0) == t["headers"], s + " headers")
        require(sum(int(r["labels"]) for r in populations if r["source"] == s) +
                t.get("cut_labels", 0) == t["labels"], s + " labels")
        require(sum(int(r[s + "_rows"]) for r in requests) == closed, s + " requests")
        pure = Counter()
        for r in cells:
            pure[r["shape"], r["chars"], r["tokens"]] += int(r[s + "_rows"])
        require(pure == Counter({(r["shape"], r["chars"], r["tokens"]): int(r[s]) for r in literal}),
                s + " literal count")
        require(all(0 <= int(r[s + "_latest"]) <= int(r[s + "_visible"]) <= int(r[s])
                    for r in literal), s + " literal visibility")
        prose = sum(int(r["rows"]) for r in table("summary/prose.csv") if r["source"] == s)
        require(sum(pure.values()) + prose == t["short"], s + " short answers")
        require(sum(int(r["requests"]) for r in d4 if r["source"] == s) == 896, s + " d4")
    for r in cells + requests:
        a, b = (int(r[s + "_rows"]) for s in SOURCES)
        expected = "shared" if a and b else "base_only" if a else "added_only" if b else "neither"
        require(r["support"] == expected and min(a, b) == int(r["max_pairs_rows"]), expected)
    for name, r in funnel.items():
        if name == "exact_position":
            # The public cells omit exact positions. A refinement of an empty set is empty.
            require(int(funnel["main"]["shared_cells"]) == 0, "need private positions")
            result = (0, 0, 0, 0)
        else:
            result = count(requests if name == "request_only" else cells,
                           r["dimensions"].split("+"), name.startswith("merge_first"),
                           name == "merge_first_mixed")
        require(result == tuple(int(r[k]) for k in
                ("shared_cells", "base_rows", "added_rows", "max_pairs_rows")), name)
    review = table("review.csv")
    labels = table("labels.csv")
    require(Counter(r["reason"] for r in labels) ==
            Counter({r["reason"]: int(r["unique"]) for r in review}), "review labels")
    require(len(labels) == int(funnel["request_only"]["base_exact"]) and
            sum(int(r["rows"]) for r in review) == int(funnel["request_only"]["base_rows"]),
            "review denominator")
    matched = int(funnel["main"]["max_pairs_rows"])
    require(matched == 0, "this archive expects a stop decision")
    return dict(support_cells=dict(Counter(r["support"] for r in cells)),
                max_pairs_by_length=int(funnel["length"]["max_pairs_rows"]),
                max_pairs_with_visible_value=sum(min(int(r[s + "_visible"]) for s in SOURCES)
                                                 for r in literal),
                max_pairs_primary=matched,
                d4_conditions_by_source={s: sum(int(r["matched_rows"]) > 0 for r in d4 if r["source"] == s)
                                         for s in SOURCES},
                reviewed=len(labels), unresolved=sum(r["reason"] == "unclear" for r in labels),
                t5="stop_no_common_support", ac5="indeterminate")


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
