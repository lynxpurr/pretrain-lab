"""Build and audit the fixed d4 pilot after its symbolic controls pass."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from role_controls import FIELDS, ROLES, controls, expand, group_by_table, require
from short_cases import read_rows, save_rows

ROOT = Path("out/v3-fields/20261222-d4")
TOKENIZER = Path("data/tokenizer-32k/tokenizer.json")
S2 = Path("out/v3-short/20261221-p1/s2")
NAMES = "Rupert Sergio Sylvia Sophie Walter Yasmin Cedric Selena Xavier Daphne Judith Olivia Astrid Jasper Camila Curtis".split()
CODES = "298914 642638 600608 672048 200184 794864 272822 456768 603490 342119 832288 981422 550075 941166 341312 223430".split()
BASELINES = ("A","S0_42","S0_43","S0_44")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def write_csv(path, rows):
    with path.open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def prompt(row):
    return "<|im_start|>user\n"+row["messages"][0]["content"]+"<|im_end|>\n<|im_start|>assistant\n"


def build():
    for task,vals in [("names",NAMES),("codes",CODES)]:
        for i in range(8):
            yield from expand(task,i,{r:{"value":vals[2*i+j]} for j,r in enumerate(ROLES)})
    for i in range(6):
        # Distinct days per pair. Sample the early and late deadline slots cyclically.
        values = {r:dict(day=str(19+2*i+j),deadline=str(10+(i+4*j)%8),
                         capacity=str(38+3*i+23*j)) for j,r in enumerate(ROLES)}
        yield from expand("event",i,values)


def geometry(tok,row):
    text=prompt(row)
    gold=row["value"]
    require(text.count(gold)==1, "value absent or duplicated")
    enc=tok.encode(text,add_special_tokens=False)
    start=text.index(gold)
    end=start+len(gold)
    j=enc.char_to_token(start)
    k=enc.char_to_token(end-1)
    answer=tok.encode(gold,add_special_tokens=False).ids
    require(j is not None and k is not None and enc.offsets[j][0]==start and enc.offsets[k][1]==end,
            f"boundary mismatch {row['case_id']}")
    require(enc.ids[j:k+1]==answer and tok.decode(answer)==gold, "token boundary changes the answer")
    require(len(answer)==(1 if row["task"]=="event" else 3),"unexpected target length")
    require(len(enc.ids)+64<=1024,"context overflow")
    return dict(tokens=len(enc.ids),first=j,width=len(answer),distance=len(enc.ids)-1-k)


def check(rows,tok):
    require(rows==list(build()), "case drift")
    group_by_table(rows)
    require(len(rows)==896 and len({r["case_id"] for r in rows})==len(rows),"wrong cases")
    lengths=defaultdict(set)
    output=[]
    for r in rows:
        g=geometry(tok,r)
        task="event" if r["task"]=="event" else "copy" if r["task"].startswith("literal_") else "paired"
        key=task,r["lang"],r["field"],r["position"]
        lengths[key].add(tuple(g.values()))
        output.append(dict(case_id=r["case_id"],task=r["task"],lang=r["lang"],field=r["field"],
                           position=r["position"],**g))
    for key,vals in lengths.items():
        require(len(vals)==1,f"unmatched geometry {key}: {vals}")
        task,lang,field,pos=key
        if pos:
            require(next(iter(vals))[0]==next(iter(lengths[task,lang,field,0]))[0],"query lengths differ")
    print("All prompt/answer boundaries matched",len(output),"rows",len(lengths),"strata")
    return output


def prior_prompts(rows):
    from check_eval_leak import norm
    earlier = [*Path("reports/v3-short-20261221-p1/cases").glob("*.jsonl"),
               *Path("out/v3-cross/20261222-e1/cases").glob("*.jsonl"),
               Path("out/v3-cross/20261222-e2/cases/design.jsonl"),
               *Path("out/v3-keep/20261222-k2/cases").glob("*.jsonl"),
               *Path("out/v3-instruction/20261222-d1/cases").glob("*.jsonl"),
               Path("out/v3-instruction/20261222-d2/cases/pilot.jsonl")]
    def key(r):
        return tuple(norm(m["content"]) for m in r["messages"])
    seen={key(r) for p in earlier for r in read_rows(p)}
    new={key(r) for r in rows}
    require(len(new)==len(rows) and not seen.intersection(new),"duplicate prompts")
    require(not {v for r in read_rows(earlier[-1]) for v in r["values"].values()}.intersection(NAMES+CODES),
            "d2 value reused")
    units=(S2/"units.jsonl").read_text()
    require(all(s not in units for s in NAMES+CODES),"S2 value overlap")
    print("Previous normalized prompts",len(seen),"new",len(new),"no unexpected reuse")
    return earlier


def prepare(folder):
    from short_paired_cases import audit
    tok=Tokenizer.from_file(str(TOKENIZER))
    rows=list(build())
    positions=check(rows,tok)
    earlier=prior_prompts(rows)
    dest=folder/"cases"
    dest.mkdir(parents=True)
    save_rows(dest/"pilot.jsonl",rows)
    write_csv(dest/"positions.csv",positions)
    write_csv(dest/"controls.csv",controls(rows))
    with (folder/"sources.sha256").open("x") as f:
        for p in [TOKENIZER,*sorted(earlier),S2/"units.jsonl",S2/"train.bin",S2/"val.bin"]:
            print(sha(p)+"  "+str(p),file=f)
    # The audit scans complete user turns. Isolated common day numbers are not prompts.
    audit([dict(**r,reuse=False) for r in rows],folder/"overlap.csv")
    print("D4 preflight completed",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=["check","build"])
    p.add_argument("--folder",type=Path,default=ROOT)
    args=p.parse_args()
    if args.operation=="build":
        prepare(args.folder)
    else:
        rows=list(build())
        print("Control groups",len(controls(rows)))
        check(rows,Tokenizer.from_file(str(TOKENIZER)))
        prior_prompts(rows)
