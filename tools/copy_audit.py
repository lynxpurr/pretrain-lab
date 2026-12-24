"""Prepare the F13 case set. Scan training data locally and export only counts."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_pilot import (ROOT, HEADER, ORDERS, build, controls, load_rows, require, save_rows,
                        validate, write_csv, write_json)
from short_audit import Audit, control, legacy, norm, packed
from short_cases import TRAIN_DOMAINS, RESERVED

D1 = Path("reports/v3-instruction-20261222-d1")
D4 = Path("reports/v3-fields-20261222-d4")
S2 = Path("out/v3-short/20261221-p1/s2")
TOKENIZER = Path("data/tokenizer-32k/tokenizer.json")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(path, base=Path(".")):
    seen = {}
    for line in path.read_text().splitlines():
        digest, name = line.split("  ", 1)
        p = base / name
        require(p not in seen and sha(p) == digest, f"changed input: {p}")
        seen[p] = digest
    return seen


def slot(enc, text, value, expected):
    require(text.count(value) == 1, "ambiguous value")
    start = text.index(value)
    end = start + len(value)
    a, b = enc.char_to_token(start), enc.char_to_token(end-1)
    require(a is not None and b is not None and b-a+1 == expected, "wrong value width")
    require(text[enc.offsets[a][0]:enc.offsets[b][1]].lstrip(" ") == value, "merged value")
    return a, b+1


def positions(rows, tok):
    validate(rows)
    signatures = {}
    output = []
    for r in rows:
        item = {k:r[k] for k in ("case_id", "family", "order")}
        prompt = "<|im_start|>user\n" + r["messages"][0]["content"] + "<|im_end|>\n<|im_start|>assistant\n"
        for kind, text in (("prompt", prompt), ("target", r["source"])):
            enc = tok.encode(text, add_special_tokens=False)
            ids = enc.ids.copy()
            require(tok.decode(ids, skip_special_tokens=False) == text, "non-reversible encoding")
            item[kind+"_tokens"] = len(ids)
            require(len(ids) <= (960 if kind == "prompt" else 64), "too long")
            for field, width in (("name", 2), ("number", 1)):
                lo, hi = slot(enc, text, r[field], width)
                item[kind+"_"+field] = lo
                ids[lo:hi] = [field]*width
            key = r["family"], r["order"], kind
            require(signatures.setdefault(key, ids) == ids, "non-slot BPE change")
        output.append(item)
    return output


def old_templates():
    rows = [r for r in load_rows(D1/"cases/keep.jsonl") if r["variant"] == "copy"]
    require(len(rows) == 96 and all(r["messages"][0]["content"] == HEADER + "\n" + r["source"]
                                  for r in rows), "prior instruction changed")
    old = Counter()
    for r in rows:
        require(r["source"].startswith(r["name"]+" "), "unexpected old order")
        s = r["source"].replace(r["name"], "{name}").replace(str(r["number"]), "{number}")
        old[r["pool"], r["unit"], s] += 1
    require(len({k[:2] for k in old}) == 26, "old family count")
    return [dict(pool=p, unit=i, template=s, rows=n) for (p,i,s),n in sorted(old.items())]


def frame(r):
    return r["source"].replace(r["name"], "{name}").replace(r["number"], "{number}")


def frame_matcher(frames):
    # Find the whole lexical frame with a variable single-word name and a number.
    # Keep partial words out of the slots and avoid swallowing arbitrary prose.
    patterns = []
    for f in sorted(frames):
        words = re.findall(r"\{name\}|\{number\}|[A-Za-z]+", f)
        pieces = [{"{name}": r"[a-z]{2,20}", "{number}": r"[0-9]+"}.get(w, w) for w in words]
        patterns.append(r"[\W_]+".join(pieces))
    return re.compile(r"(?<![a-z0-9])(?:" + "|".join(patterns) + r")(?![a-z0-9])", re.I)


def old_cases(files):
    for p in files:
        for r in load_rows(p):
            for msg in r["messages"]:
                yield "prior", msg["role"], msg["content"]
            for field in ("expected", "source", "reference"):
                if isinstance(r.get(field), str):
                    yield "prior", field, r[field]


def audit(rows, files, local):
    old = old_templates()
    frames = {frame(r) for r in rows}
    require(len(frames) == 32 and not frames.intersection(x["template"] for x in old), "old frame")
    domains = {n.split("_", 1)[-1] for n in RESERVED + TRAIN_DOMAINS}
    words = set(re.findall("[a-z]+", " ".join(frames).lower()))
    require(not domains.intersection(words), "reserved or training topic")
    names = {r["name"].lower() for r in rows}
    units = (S2/"units.jsonl").read_text()
    require(not names.intersection(re.findall("[a-z]+", units.lower())), "entity used in augmentation")
    require({json.loads(line)["domain"] for line in units.splitlines()} == set(TRAIN_DOMAINS), "training domains")
    require(len(units.splitlines()) == 74871, "unit count")
    prior = {tuple(norm(m["content"]) for m in r["messages"]) for f in files for r in load_rows(f)}
    new = {tuple(norm(m["content"]) for m in r["messages"]) for r in rows}
    require(len(new) == 128 and not new.intersection(prior), "duplicate normalized prompt")
    print("Prior conversations", len(prior), "old copy templates", len(old), "new", len(frames), flush=True)
    matcher = frame_matcher(frames)
    control()
    check = Audit(rows)
    frame_hits = Counter()
    for stream in (legacy(), old_cases(files), packed(S2)):
        for origin, role, text in stream:
            if origin == "prior":
                require(not names.intersection(re.findall("[a-z]+", text.lower())), "old name reused")
            if re.search("[0-9]", text) and matcher.search(text):
                frame_hits[origin,role] += 1
            check.check(origin, role, text)
        print("Scanned", sum(check.seen.values()), "counters", dict(frame_hits), flush=True)
    check.write(local/"overlap.csv")
    require(not frame_hits, "potential masked template collision")
    counts = Counter()
    for (origin, role, direction, needle, fragment), n in check.hits.items():
        require(direction == "reverse", "full collision")
        counts[origin, role, len(fragment)] += n
    # All published overlap rows use only source category, role, length and count.
    return dict(old_copy_families=26, old_copy_templates=len(old), prior_conversations=len(prior),
                training_domains=len(TRAIN_DOMAINS), new_templates=len(frames),
                full_matches=0, masked_matches=0,
                messages={f"{a}/{b}":v for (a,b), v in sorted(check.seen.items())},
                reverse=[dict(origin=o, role=r, length=n, count=c)
                         for (o,r,n),c in sorted(counts.items())])


def prepare(dest):
    rows = list(build())
    test = controls(rows)
    pos = positions(rows, Tokenizer.from_file(str(TOKENIZER)))
    files = verify(D4/"sources.sha256")
    verify(D4/"SHA256SUMS", D4)
    verify(D1/"SHA256SUMS", D1)
    inputs = [p for p in files if p.suffix == ".jsonl" and p.parent.name == "cases"]
    inputs.append(D4/"cases/pilot.jsonl")
    require(len(inputs) == 13, "missing prior suites")
    references = [Path("data/eval/tests.json"), Path("data/eval/tests-holdout-v3.json"),
                  Path("reports/v3-sampler-20261221-s42/cases.jsonl"),
                  Path("reports/2026-12-19-review-509dd45/extra-probes.csv"),
                  *[Path("reports/2026-12-21-zhenlm-review")/p for p in
                    ("probes.csv", "order.jsonl", "json_probe.jsonl", "example.jsonl", "history.jsonl")]]
    dest.mkdir()
    local = dest/"local"
    local.mkdir(mode=0o700)
    with (dest/"sources.sha256").open("x") as f:
        for p in sorted({*files, *inputs, *references, D4/"sources.sha256", D4/"SHA256SUMS",
                         D1/"SHA256SUMS", D1/"cases/keep.jsonl", S2/"SHA256SUMS"}):
            print(sha(p), p, sep="  ", file=f)
    save_rows(dest/"cases.jsonl", rows)
    write_csv(dest/"positions.csv", pos)
    write_csv(dest/"controls.csv", test)
    write_csv(dest/"old_templates.csv", old_templates())
    summary = audit(rows, inputs, local)
    write_json(dest/"audit.json", summary)
    print("F13 audit complete", flush=True)


if __name__ == "__main__":
    prepare(ROOT/"prepared")
