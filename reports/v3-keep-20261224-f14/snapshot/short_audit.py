"""Read-only contamination checks against legacy, synthetic and actual packed SFT turns."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_eval_leak import norm
from short_cases import read_rows


def legacy():
    for name in ("tests", "tests-holdout-v3"):
        for r in json.loads(Path("data/eval",name+".json").read_text()):
            yield name,"user",r["prompt"]
            for ans in r["expect_any"]:
                yield name,"legacy_key",ans
    for r in read_rows("reports/v3-sampler-20261221-s42/cases.jsonl"):
        for m in r["messages"]:
            yield "screen",m["role"],m["content"]
        yield "screen","target",str(r["expected"])
    with Path("reports/2026-12-19-review-509dd45/extra-probes.csv").open() as f:
        for r in csv.DictReader(f):
            for m in json.loads(r["messages"]):
                yield "review19",m["role"],m["content"]
            yield "review19","target",r["expected"]
    base=Path("reports/2026-12-21-zhenlm-review")
    with (base/"probes.csv").open() as f:
        for r in csv.DictReader(f):
            for q in re.findall("<\\|im_start\\|>user\n(.*?)<\\|im_end\\|>",r["prompt"],re.S):
                yield "probes","user",q
            yield "probes","target",r["gold"]
    for name in ["order","json_probe","example","history"]:
        for r in read_rows(base/(name+".jsonl")):
            for m in r.get("conversation",[dict(role="user",content=r.get("prompt"))]):
                yield name,m["role"],m["content"]
            yield name,"target",str(r["expected"])


def packed(root):
    tok=Tokenizer.from_file("data/tokenizer-32k/tokenizer.json")
    for split in ("train","val"):
        data=np.memmap(root/(split+".bin"),dtype=np.uint16,mode="r")
        p=np.flatnonzero(data==1)
        ends=np.flatnonzero(data==2)
        end=np.minimum(ends[np.minimum(ends.searchsorted(p),len(ends)-1)],(p//1024+1)*1024)
        for role,k in (("user",23062),("assistant",949)):
            mask=data[p+1]==k
            a,b=p[mask]+(3 if role=="user" else 4),end[mask]
            for i in range(0,len(a),2048):
                batch=[data[j:e].tolist() for j,e in zip(a[i:i+2048],b[i:i+2048])]
                for text in tok.decode_batch(batch,skip_special_tokens=False):
                    yield split,role,text


class Audit:
    def __init__(self, cases):
        self.reverse=defaultdict(set)
        self.anchor=defaultdict(set)
        self.index=defaultdict(set)
        self.seen=Counter()
        self.hits=Counter()
        for row in cases:
            # Assistant confirmations in the history are fixed boilerplate, not targets.
            fields=[("question",m["content"]) for m in row["messages"] if m["role"]=="user"]
            for key in ("expected","reference","source"):
                if isinstance(row.get(key),str):
                    fields.append(("value" if key=="expected" else key,row[key]))
            for field,text in fields:
                needle=norm(text)
                if not needle:
                    raise ValueError("empty field")
                self.index[needle].add((field,row["case_id"]))
        # Index a necessary two-character fragment from each needle. No length bypass.
        for q in self.index:
            match=re.search("[a-z0-9][0-9]",q)
            self.anchor[match[0] if match else q[:2]].add(q)
            for start in range(len(q)):
                for stop in range(start+1,len(q)+1):
                    self.reverse[q[start:stop]].add(q)
        self.singletons=set(k for k in self.anchor if len(k)==1)
        self.pattern=re.compile("(?=("+"|".join(map(re.escape,sorted(self.anchor,key=len,reverse=True)))+"))")

    def check(self,origin,role,text):
        q=norm(text)
        self.seen[origin,role]+=1
        if not q:
            self.seen[origin,"empty_"+role]+=1
            return
        for needle in self.reverse.get(q,()):
            direction="exact" if q==needle else "reverse"
            self.hits[origin,role,direction,needle,q]+=1
        candidates={c for c in self.singletons if c in q}
        for match in self.pattern.finditer(q):
            candidates.update(self.anchor[match[1]])
        for needle in candidates:
            if needle!=q and needle in q:
                self.hits[origin,role,"forward",needle,needle]+=1

    def write(self,path):
        violations=0
        counts=Counter()
        with path.open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow(["set","role","direction","type","fragment","count","case_ids","triage"])
            for (origin,role,direction,needle,part),count in sorted(self.hits.items()):
                entries=self.index[needle]
                kinds=sorted({e[0] for e in entries})
                if kinds==["value"]:
                    category="value_only"
                elif direction=="reverse":
                    category="short_fragment" if len(part)<=4 else "inspect_fragment"
                else:
                    category="BLOCK"
                    violations+=count
                counts[category]+=count
                w.writerow([origin,role,direction,"/".join(kinds),part,count,
                            " ".join(sorted(e[1] for e in entries)),category])
        print("turns",dict(self.seen),"pairs",dict(counts),flush=True)
        if violations:
            raise ValueError("full prompt or reference overlap requires review")


def control():
    tiny=Audit([dict(case_id="x",messages=[dict(role="user",content="星岸，A37？")],expected="A37")])
    for text in ("星岸A37","星岸","x 星岸 A37","星","a37"):
        tiny.check("test","user",text)
    assert {k[2] for k in tiny.hits if k[3]=="星岸a37"}=={"exact","forward","reverse"}
    assert any(k[4]=="星" for k in tiny.hits)
    print("Positive overlap controls passed")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--splits",nargs="+",default=["pilot","dev","guards"])
    p.add_argument("--output",default="overlap.csv")
    p.add_argument("--root",type=Path,default=Path("data/sft-mix-v2e"))
    args=p.parse_args()
    control()
    rows=[r for name in args.splits for r in read_rows(args.folder/"cases"/(name+".jsonl"))]
    if len({tuple(norm(m["content"]) for m in r["messages"]) for r in rows})!=len(rows):
        raise ValueError("duplicate full normalized conversation")
    audit=Audit(rows)
    for q,fields in audit.index.items():
        if len({c.rsplit("-",1)[0] for kind,c in fields if kind=="question"})>1:
            if not all(k=="question" and c.startswith(("en_easy-", "zh_easy-")) and
                       c.endswith(("-changed","-unchanged")) for k,c in fields):
                raise ValueError(f"duplicate across groups: {fields}")
            print("shared final question, distinct score histories",sorted(fields))
    for source in (legacy(),packed(args.root)):
        for record in source:
            audit.check(*record)
    audit.write(args.folder/args.output)


if __name__=="__main__":
    main()
