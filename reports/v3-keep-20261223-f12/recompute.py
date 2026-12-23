"""Recompute copy regressions from the archived d1 cases and answers. Standard library only."""
from collections import Counter
import csv
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
D1 = HERE.parent / "v3-instruction-20261222-d1"
SEEDS = ("42", "43", "44")
ARMS = ("A", *(f"{cond}_{seed}" for seed in SEEDS for cond in ("S0", "S2")))
POOLS = {"new": (8, 4), "guards": (10, 4), "k1": (8, 3)}
VARIANTS = ("copy", "translate")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(path, base):
    for line in path.read_text().splitlines():
        digest, name = line.split("  ", 1)
        with (base / name).open("rb") as f:
            require(file_digest(f, "sha256").hexdigest() == digest, name)


def read(path):
    with path.open() as f:
        return list(map(json.loads, f))


def sheet(name):
    with (D1 / name).open(newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def marks(c, r):
    text = r["answer"].strip()
    name, value = c["name"], str(c["number"])
    target = c["source"] if c["variant"] == "copy" else c["reference"]
    ended = r["stop"] in ("im_end", "eos")
    found = name in text
    number = value in re.findall(r"[0-9]+", text)
    word = re.search(r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])", text)
    return dict(ended=int(ended), exact=int(ended and text == target), name=int(found),
                number=int(number), only_number=int(ended and text == value),
                short_loss=int(ended and not found and number), word=int(bool(word)))


def join(cases, raw):
    result = {}
    for c, r in zip(cases, raw, strict=True):
        require(c["case_id"] == r["case_id"], "misaligned case")
        if c["task"] != "instruction" or c["variant"] not in VARIANTS:
            continue
        k = (c["pool"], c["source_id"], c["variant"])
        require(k not in result, "duplicate answer")
        m = marks(c, r)
        require(all(m[field] == r["marks"][field] for field in m if field != "word"),
                "mark drift: " + c["case_id"])
        result[k] = m
    return result


def change(base, added, translation):
    a, b = base["exact"], added["exact"]
    lost_name = base["name"] and not added["name"]
    require((not a or base["name"]) and (not b or added["name"]), "correct copy missing name")
    return {k: int(v) for k, v in dict(
        both=a and b, gain=b and not a, loss=a and not b, neither=not a and not b,
        name_loss=lost_name, name_gain=not base["name"] and added["name"],
        exact_to_missing=a and lost_name, inexact_to_missing=not a and lost_name,
        missing_ended_number=lost_name and added["short_loss"],
        missing_only_number=lost_name and added["only_number"],
        missing_also_translation=lost_name and not translation["name"],
        exact_to_missing_ended_number=a and lost_name and added["short_loss"],
        exact_to_missing_only_number=a and lost_name and added["only_number"],
        exact_to_missing_also_translation=a and lost_name and not translation["name"],
        word_loss=base["word"] and not added["word"], word_gain=not base["word"] and added["word"],
    ).items()}


def pair_summary(rows):
    sums = {k: sum(r[k] for r in rows) for k in rows[0]}
    require(sum(sums[k] for k in ("both", "gain", "loss", "neither")) == len(rows), "pair count")
    require(sums["name_loss"] == sums["exact_to_missing"] + sums["inexact_to_missing"],
            "loss split")
    return dict(n=len(rows), **sums, delta_exact=sums["gain"] - sums["loss"],
                delta_name=sums["name_gain"] - sums["name_loss"])


def recurrence(pool, rows):
    out = []
    for subset in ("all", "all_s0_exact"):
        part = [r for r in rows if subset == "all" or r["s0_exact"] == 3]
        for metric in ("name_loss", "exact_to_missing"):
            for threshold in (1, 2, 3):
                matched = [r for r in part if r[metric] >= threshold]
                out.append(dict(pool=pool, subset=subset, metric=metric, min_seeds=threshold,
                                sources=len(part), units=len({r["unit"] for r in part}),
                                affected=len(matched) if part else "NA",
                                affected_units=len({r["unit"] for r in matched}) if part else "NA"))
    return out


def main(dest):
    verify(HERE / "inputs.sha256", HERE.parents[1])
    verify(D1 / "SHA256SUMS", D1)
    cases = read(D1 / "cases/keep.jsonl")
    require(len({c["case_id"] for c in cases}) == len(cases) == 528, "wrong case set")
    data = {a: join(cases, read(D1 / "raw" / f"{a}-keep.jsonl")) for a in ARMS}
    require(all(len(v) == 192 for v in data.values()), "missing responses")
    src = {(c["pool"], c["source_id"], c["variant"]): c for c in cases if c["task"] == "instruction"}
    old = {(r["pool"], r["arm"]): r for r in sheet("routing.csv")}
    paired = {(r["subset"], r["lhs"], r["rhs"], r["metric"]): r for r in sheet("paired.csv")
              if r["task"] == "instruction" and r["metric"] in ("exact", "name")}
    counts, pairs, ids, leave, repeated = [], [], [], [], []
    for pool, (n_units, width) in POOLS.items():
        sources = sorted(i for p, i, v in src if p == pool and v == "copy")
        units = {i: src[pool, i, "copy"]["unit"] for i in sources}
        for i in sources:
            for k in ("name", "number", "source", "unit"):
                require(src[pool, i, "copy"][k] == src[pool, i, "translate"][k], "source drift")
        require(sorted(Counter(units.values()).values()) == [width] * n_units, "cluster sizes")
        for arm in ARMS:
            for variant in VARIANTS:
                part = [data[arm][pool, i, variant] for i in sources]
                row = dict(pool=pool, arm=arm, variant=variant, n=len(part),
                           **{k: sum(m[k] for m in part) for k in part[0]})
                ref = old[pool, arm]
                field = "copy_names" if variant == "copy" else "translation_names"
                require(row["name"] == int(ref[field]) and row["n"] == int(ref["n"]), "name totals")
                if variant == "copy":
                    require(row["exact"] == int(ref["copy_exact"]), "strict total")
                counts.append(row)
        changes = {}
        for seed in SEEDS:
            a, b = "S0_" + seed, "S2_" + seed
            by_id = {}
            for i in sources:
                c = change(data[a][pool, i, "copy"], data[b][pool, i, "copy"],
                           data[b][pool, i, "translate"])
                changes[seed, i] = by_id[i] = c
            summary = pair_summary(list(by_id.values()))
            for metric, prefix in (("exact", ""), ("name", "name_")):
                ref = paired[pool, b + "/copy", a + "/copy", metric]
                for k in ("gain", "loss"):
                    require(summary[prefix + k] == int(ref[k]), "paired count")
            pairs.append(dict(pool=pool, seed=seed, **summary))
            for unit in sorted(set(units.values())):
                left = pair_summary([by_id[i] for i in sources if units[i] != unit])
                leave.append(dict(pool=pool, seed=seed, excluded_unit=unit,
                                  **{k: left[k] for k in ("n", "delta_exact", "delta_name", "exact_to_missing")}))
        pool_ids = []
        for i in sources:
            entry = dict(pool=pool, source_id=i, unit=units[i],
                         s0_exact=sum(data["S0_" + s][pool, i, "copy"]["exact"] for s in SEEDS))
            for metric in ("name_loss", "exact_to_missing"):
                failed = [s for s in SEEDS if changes[s, i][metric]]
                entry[metric] = len(failed)
                entry[metric + "_seeds"] = "|".join(failed)
            pool_ids.append(entry)
        repeated.extend(recurrence(pool, pool_ids))
        ids.extend(pool_ids)
    dest.mkdir(parents=True, exist_ok=True)
    for name, rows in (("counts", counts), ("pairs", pairs), ("sources", ids),
                       ("leave_one_out", leave), ("recurrence", repeated)):
        write(dest / (name + ".csv"), rows)
        print("verified", name, len(rows))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
