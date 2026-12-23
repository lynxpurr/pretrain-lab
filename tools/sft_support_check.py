"""Recover local, de-duplicated queries behind the T4 request-only screen. Never export text."""
import argparse
from bisect import bisect_right
from collections import Counter
import csv
from pathlib import Path
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sft_exposure import runs
from sft_supervision import BASE, END, HEADS, TOKENIZER, WIDTH, mapping, read_csv, write_csv
from sft_support import Row, key, COLUMNS
from sft_support_rows import identity, language
from sft_turns import require

DIMS=("task","lang","history","band","arity")


def review(work, summary, dest):
    cells={tuple(r[k] for k in DIMS) for r in read_csv(summary/"request_support.csv") if r["support"]=="shared"}
    tok=Tokenizer.from_file(str(TOKENIZER))
    x,y=mapping(BASE)
    first,last,q,complete=runs(x,y)
    slots=np.flatnonzero(complete)
    starts=[int(e["block"])*WIDTH+int(e["start"]) for e in read_csv(work/"intervals.csv")]
    require(len(starts)==595348 and starts==sorted(starts),"wrong interval order")
    results={}
    counts=Counter()
    pos_counts=Counter()
    xx=x.ravel()
    with (work/"features/rows.csv").open() as f:
        reader=csv.reader(f)
        require(tuple(next(reader))==COLUMNS,"wrong feature columns")
        for i in slots:
            r=Row(*next(reader))
            require(r.source=="base" and first[i]%WIDTH+1==int(r.pos) and
                    last[i]-first[i]==int(r.tokens),"unaligned feature")
            if key(r,DIMS) not in cells:
                continue
            begin=starts[bisect_right(starts,first[i])-1]
            require(begin<=q[i]<first[i] and xx[q[i]]==1,"user outside conversation")
            require(identity(xx[begin:last[i]+2].tobytes())==r.exact,"wrong answer join")
            require(identity(xx[begin:first[i]+1].tobytes())==r.prompt,"wrong prompt join")
            user=xx[q[i]+len(HEADS["user"]):first[i]]
            text=tok.decode(user[:np.flatnonzero(user==END)[0]].tolist(),skip_special_tokens=False)
            require(language(text)==r.lang,"language drift")
            counts[r.exact]+=1
            pos_counts[r.exact,r.band]+=1
            results.setdefault(r.exact,dict(task=r.task,lang=r.lang,history=r.history,
                                            block=first[i]//WIDTH,position=r.pos,request=text))
    out=[]
    for n,(identifier,d) in enumerate(sorted(results.items()),1):
        out.append(dict(id=n,**d,copies=counts[identifier],
                        bands="|".join(f"{band}:{pos_counts[identifier,band]}"
                                       for k,band in sorted(pos_counts) if k==identifier)))
    require(sum(counts.values())==sum(int(r["base_rows"]) for r in read_csv(summary/"request_support.csv")
                                     if r["support"]=="shared"),"selection mismatch")
    print("Rejoined",len(slots),"complete S0 turns. Candidates:",sum(counts.values()),"distinct:",len(out))
    if out:
        write_csv(dest,out)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    p.add_argument("summary",type=Path)
    p.add_argument("dest",type=Path)
    a=p.parse_args()
    review(a.work,a.summary,a.dest)
