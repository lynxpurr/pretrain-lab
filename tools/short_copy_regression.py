"""Score all 96 d1 copy requests from an existing keep run, without loading a model."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

REPORTS = Path(__file__).resolve().parents[1] / "reports"
D1 = REPORTS / "v3-instruction-20261222-d1"
F12 = REPORTS / "v3-keep-20261223-f12"
D1_MANIFEST = "a47b059eebd2269267439cbeb0f039ab3bf28d0cb8248244f64ae775e2d48fc4"
SOURCES = "362caef1248961e9d236c513815e750059c197b8e9a9ae69957c0c195b2aed58"
PROTOCOL = ("tokenizer", "cases", "split", "precision", "stop_ids", "system", "greedy", "limits")
SIZES = {"new": 32, "guards": 40, "k1": 24}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load_rows(path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def validate(cases, records, reference=None):
    for index, (case, row) in enumerate(zip(cases, records, strict=True)):
        key = case["case_id"]
        require(row["case_id"] == key, f"unexpected case at row {index + 1}")
        require(isinstance(row["answer"], str), f"invalid answer for {key}")
        count = row["answer_tokens"]
        limit = 128 if case["task"] == "long" else 64
        require(type(count) is int and 0 <= count <= limit, f"invalid answer length for {key}")
        require(row["stop"] in ("im_end", "eos", "length") and
                (row["stop"] == "length") == (count == limit), f"invalid stop for {key}")
        if reference is not None:
            require(row["prompt_tokens"] == reference[index]["prompt_tokens"], f"prompt length for {key}")


def load_run(path, cases, baseline=None, seed=None):
    meta = json.loads(path.with_suffix(".json").read_text())
    raw = path.read_bytes()
    require(meta["outputs"] == sha256(raw).hexdigest(), "output fingerprint mismatch")
    require(meta["cases"] == digest(D1 / "cases/keep.jsonl"), "wrong d1 cases")
    require(re.fullmatch("[0-9a-f]{64}", meta["sha256"]), "missing checkpoint fingerprint")
    if baseline is not None:
        base_meta, base_rows = baseline
        for field in PROTOCOL:
            require(meta[field] == base_meta[field], f"incompatible {field}")
        if "seed" in meta:
            require(str(meta["seed"]) == str(seed), "wrong candidate seed")
        historic = re.fullmatch(r"S[02]_(42|43|44)", meta["model"])
        if historic:
            require(historic[1] == str(seed), "mismatched historical seed")
    rows = list(map(json.loads, raw.splitlines()))
    validate(cases, rows, base_rows if baseline else None)
    return meta, rows


def score(case, row):
    # Keep d1's case-sensitive substring rule and require a normal stop for strict copy.
    text = row["answer"].strip()
    ended = row["stop"] in ("im_end", "eos")
    return dict(exact=int(ended and text == case["source"]), ended=int(ended),
                name=int(case["name"] in text),
                number=int(str(case["number"]) in re.findall("[0-9]+", text)))


def compare(cases, before, after, watch):
    totals = {k: Counter() for k in SIZES}
    examples = {}
    for case, left, right in zip(cases, before, after, strict=True):
        if case["task"] != "instruction" or case["variant"] != "copy":
            continue
        a, b = score(case, left), score(case, right)
        counts = totals[case["pool"]]
        counts["n"] += 1
        for key in a:
            counts["s0_" + key] += a[key]
            counts["candidate_" + key] += b[key]
            counts[key + "_gain"] += int(b[key] > a[key])
            counts[key + "_loss"] += int(b[key] < a[key])
        counts["exact_to_missing"] += int(a["exact"] and not b["name"])
        if case["source_id"] in watch:
            examples[case["source_id"]] = b
    require(examples.keys() == watch, "missing regression cases")
    require({k: v["n"] for k, v in totals.items()} == SIZES, "missing copy pool")
    return dict(pools=totals, known_cases=examples)


def run(path, seed):
    require(seed in (42, 43, 44), "unknown control seed")
    manifest = D1 / "SHA256SUMS"
    sources = F12 / "tables/sources.csv"
    require(digest(manifest) == D1_MANIFEST and digest(sources) == SOURCES, "reference archive changed")
    pins = {p: h for h, p in (line.split("  ", 1) for line in manifest.read_text().splitlines())}
    ref = D1 / "raw" / f"S0_{seed}-keep.jsonl"
    item = D1 / "cases/keep.jsonl"
    for f in (item, ref, ref.with_suffix(".json")):
        require(digest(f) == pins["./" + str(f.relative_to(D1))], "wrong reference: " + f.name)
    with sources.open(newline="") as f:
        watch = {r["source_id"] for r in csv.DictReader(f) if r["exact_to_missing"] == "3"}
    require(len(watch) == 3, "regression set changed")
    cases = load_rows(item)
    baseline = load_run(ref, cases)
    meta, candidate = load_run(path, cases, baseline, seed)
    return dict(reference=baseline[0]["model"], candidate=meta["model"],
                checkpoint_sha256=meta["sha256"], answers_sha256=meta["outputs"],
                **compare(cases, baseline[1], candidate, watch))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="d1 keep JSONL with its sibling JSON metadata")
    parser.add_argument("--seed", type=int, choices=(42, 43, 44), required=True,
                        help="seed of the paired S0 baseline")
    args = parser.parse_args()
    print(json.dumps(run(args.path, args.seed), indent=2, sort_keys=True))
