"""Reconcile development cases, optional substring hits and the d1 packed audit."""
import csv
import json
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0,str(Path('tools').resolve()))
from short_instruction_cases import ROOT, K2, E2, GUARDS, HEADERS, read_rows
from short_audit import norm


def prompt(row):
    return tuple((m["role"],norm(m["content"])) for m in row["messages"])


old = set()
for path in [*GUARDS.parent.glob("*.jsonl"), K2/"cases/k1.jsonl", K2/"cases/contrast.jsonl",
             E2/"cases/design.jsonl",*Path("out/v3-cross/20261222-e1/cases").glob("*.jsonl")]:
    old.update(prompt(r) for r in read_rows(path))
for split in ("keep","matched"):
    cases = read_rows(ROOT/f"cases/{split}.jsonl")
    matches = Counter()
    for r in cases:
        hit = prompt(r) in old
        matches[bool(r["reuse"]),hit]+=1
        if hit != r["reuse"]:
            raise ValueError((r["case_id"],"Unexpected reuse"))
    print(split,len(cases),"exact prior prompts",sum(matches[True,k] for k in [True,False]),
          "new",matches[False,False],"no unexpected repeats")
audit = Counter()
frag = set()
with (ROOT/"overlap.csv").open() as f:
    for r in csv.DictReader(f):
        assert r["triage"] != "BLOCK"
        audit[r["triage"],r["direction"]]+=int(r["count"])
        if r["triage"] == "inspect_fragment":
            frag.add(r["fragment"])
        if r["direction"]=="forward":
            assert r["triage"]=="value_only" and r["fragment"].isdigit()
print(audit)
print("Distinct reviewed fragments",len(frag),"max length",max(map(len,frag)),
      "non-numeric",sorted(x for x in frag if not x.isdigit()))
print("All three-way joins of record, language and lookup target are verified in the generator.")
for arm in ("S2_42","S2_43","S2_44"):
    if not (ROOT/f"{arm}-matched.jsonl").exists():
        continue
    bykey={}
    for c, r in zip(read_rows(ROOT/"cases/matched.jsonl"),read_rows(ROOT/f"{arm}-matched.jsonl"),strict=True):
        assert c["case_id"]==r["case_id"]
        bykey[c["origin"],c["variant"]]=(r["prompt_tokens"],c["token_info"])
    for a,b in [("direct_short","question_short"),("direct_long","question_long"),("gap","k4")]:
        sizes = [m == bykey[o,b] for (o,v),m in bykey.items() if v==a]
        assert all(sizes) and len(sizes)==(72 if a=="gap" else 528)
        print(arm,a,b,len(sizes),"matched")
