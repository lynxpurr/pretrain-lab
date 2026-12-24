"""Build the F14 same-line instruction pilot from the frozen F13 sources."""
from collections import Counter
from pathlib import Path
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_audit import TOKENIZER, S2, old_cases, sha, slot, verify
from copy_pilot import (FAMILIES, ORDERS, build as previous, load_rows, require,
                        save_rows, validate, write_csv, write_json)
from short_audit import Audit, control, legacy, norm, packed

ROOT = Path("out/v3-keep/20261224-f14")
F13 = Path("reports/v3-keep-20261223-f13")
PIN = "4ded2a855acb1bf4335c2479bc7a3ce7e58f23a09fb05c74618b92bdc98b409c"
PREFIX = "Two parts are separated by a vertical bar. "
REQUESTS = {
    "full": "Copy the entire line including the bar.",
    "name": "Copy only the part containing the name.",
    "number": "Copy only the part containing the number.",
}
VERBS = {family:verb for family, _, _, verb, _ in FAMILIES}


def split_source(row):
    """Define boundaries from the original grammar, independent of model outputs."""
    sentence = row["source"]
    main = row["name"] + " " + VERBS[row["family"]]
    require(sentence.endswith(".") and "|" not in sentence, "unexpected punctuation")
    if row["order"] == "name_first":
        left, right = main, sentence[:-1].removeprefix(main+" ")
        numeric = right
        restored = left+" "+right+"."
    else:
        require(row["order"] == "number_first", "unknown order")
        left, sep, right = sentence[:-1].partition(", ")
        require(sep and right == main, "ambiguous fronted clause")
        numeric = left
        restored = left+", "+right+"."
    require(restored == sentence and sentence.count(main) == sentence.count(numeric) == 1,
            "non-unique boundary")
    require(re.findall("[0-9]+", numeric) == [row["number"]] and not re.search("[0-9]", main)
            and row["name"] not in numeric and main.count(row["name"]) == 1,
            "wrong slot assignment")
    return dict(full=left+" | "+right, name=main, number=numeric)


def build(sources):
    validate(sources)
    for row in sources:
        targets = split_source(row)
        for request, header in REQUESTS.items():
            content = PREFIX+header+"\n"+targets["full"]
            yield dict(case_id=row["case_id"]+"-"+request, source_id=row["case_id"],
                       family=row["family"], order=row["order"], name_index=row["name_index"],
                       number_index=row["number_index"], name=row["name"], number=row["number"],
                       task="switch", request=request, targets=targets,
                       messages=[dict(role="user", content=content)])


def check(rows):
    require(rows == list(build(list(previous()))), "case order, labels or inputs changed")
    require(len(rows) == len({r["case_id"] for r in rows}) ==
            len({norm(r["messages"][0]["content"]) for r in rows}) == 384, "duplicate cases")


def geometry(rows, tok):
    check(rows)
    out, shared, signatures = [], {}, {}
    for r in rows:
        target = r["targets"]
        text = "<|im_start|>user\n"+r["messages"][0]["content"]+"<|im_end|>\n<|im_start|>assistant\n"
        enc = tok.encode(text, add_special_tokens=False)
        first = enc.char_to_token(text.index("\n"+target["full"])+1)
        ids = enc.ids
        require(tok.decode(ids, skip_special_tokens=False) == text and len(ids)+64 <= 1024,
                "non-reversible prompt")
        triple = shared.setdefault(r["source_id"], {})
        triple[r["request"]] = ids
        require(all(len(t) == len(ids) and t[first:] == ids[first:] for t in triple.values()),
                "different prompt lengths or same-line tokens")
        masked = ids.copy()
        fields = {}
        for key, size in (("name", 2), ("number", 1)):
            a, b = slot(enc, text, r[key], size)
            masked[a:b] = [key]*size
            fields[key+"_start"] = a
        k = (r["family"], r["order"], r["request"])
        require(signatures.setdefault(k, masked) == masked, "tokens outside slots changed")
        lengths = {}
        for key, s in target.items():
            token_ids = tok.encode(s, add_special_tokens=False).ids
            require(0 < len(token_ids) < 64 and tok.decode(token_ids) == s, "invalid target")
            lengths[key+"_width"] = len(token_ids)
        gap = abs(lengths["name_width"]-lengths["number_width"])
        out.append(dict(case_id=r["case_id"], prompt_tokens=len(ids), line_start=first, **fields,
                        **lengths, gap=gap))
    for t in shared.values():
        require(sum(a != b for a,b in zip(t["name"], t["number"], strict=True)) == 1,
                "phrase commands must differ by one token")
    require(Counter(r["gap"] for r in out[::3]) == {0:20, 1:36, 2:44, 3:28}, "gap distribution")
    return out


def audit(rows, files, private):
    control()
    queries, types = [], {}
    for r in rows:
        request = r["request"]
        queries.append(dict(case_id=r["case_id"], messages=r["messages"],
                            expected=r["targets"][request]))
        for field, value in (("prompt", r["messages"][0]["content"]),
                             (request, r["targets"][request])):
            require(types.setdefault(norm(value), field) == field, "target collision")
    auditor = Audit(queries)
    for stream in (legacy(), old_cases(files), packed(S2)):
        for origin, role, text in stream:
            auditor.check(origin, role, text)
    auditor.write(private/"overlap.csv")
    counts = Counter()
    for (origin, role, direction, needle, fragment), n in auditor.hits.items():
        kind = types[needle]
        require(direction == "reverse" or kind in ("name", "number"), "unexpected complete overlap")
        counts[origin, role, direction, kind, len(fragment)] += n
    for key, n in {("train","user"):1136967, ("train","assistant"):1178503,
                   ("val","user"):6311, ("val","assistant"):6309}.items():
        require(auditor.seen[key] == n, "incomplete message scan")
    return dict(seen={f"{k}/{v}":n for (k,v),n in sorted(auditor.seen.items())},
                intentional_f13_reuse=128, full_collisions=0, private_digest=sha(private/"overlap.csv"),
                hits=[dict(dataset=k, role=r, direction=d, kind=t, length=l, count=n)
                      for (k,r,d,t,l), n in sorted(counts.items())])


def prepare():
    require(sha(F13/"SHA256SUMS") == PIN, "wrong F13 archive")
    verify(F13/"SHA256SUMS", F13)
    old = F13/"prepared"
    pins = verify(old/"sources.sha256")
    prior = [f for f in pins if f.parent.name == "cases" and f.suffix == ".jsonl"]
    # Both the local and archived d1 keep file may appear in the previous manifest.
    by_digest = {pins[f]:f for f in prior}
    require(len(by_digest) == 13, "missing development sets")
    sources = load_rows(old/"cases.jsonl")
    rows = list(build(sources))
    pos = geometry(rows, Tokenizer.from_file(str(TOKENIZER)))
    for r, c in zip(rows[::3], sources, strict=True):
        require(norm(r["targets"]["full"]) == norm(c["source"]), "unintended source edit")
    dest = ROOT/"prepared"
    dest.mkdir()
    private = dest/"local"
    private.mkdir(mode=0o700)
    save_rows(dest/"cases.jsonl", rows)
    write_csv(dest/"positions.csv", pos)
    print("F13 sources", len(sources), "F14 prompts", len(rows), "old case files", len(by_digest), flush=True)
    result = audit(rows, list(by_digest.values()), private)
    write_json(dest/"audit.json", result)
    print("F14 input and overlap checks passed")


if __name__ == "__main__":
    prepare()
