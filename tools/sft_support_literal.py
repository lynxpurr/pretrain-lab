"""T4 sensitivity check: is the complete target already present in the logical user turns?"""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sft_exposure import runs
from sft_supervision import BASE, S2, TOKENIZER, WIDTH, mapping, read_csv, write_csv
from sft_turns import VALUE, parse_chat, require, shape


def visible(value,users):
    """Match complete ASCII alphanumeric runs only. Keep case and leading zeroes."""
    return any(value==m.group() for user in users for m in VALUE.finditer(user))


def original(index,tok):
    starts=[int(r["block"])*WIDTH+int(r["start"]) for r in read_csv(index)]
    x,y=mapping(BASE)
    first,last,_,done=runs(x,y)
    for i in np.flatnonzero(done & (last-first<=16)):
        a,b=first[i],last[i]
        text=tok.decode(x.ravel()[a+1:b+1].tolist(),skip_special_tokens=False)
        if not VALUE.fullmatch(text):
            continue
        j=bisect_right(starts,a)-1
        block=a//WIDTH
        require(j>=0 and starts[j]//WIDTH==block,"unidentified conversation")
        lo=starts[j]%WIDTH
        hi=starts[j+1]%WIDTH if j+1<len(starts) and starts[j+1]//WIDTH==block else WIDTH
        turns,_=parse_chat(x[block,lo:hi],y[block,lo:hi])
        users=[]
        for turn in turns:
            if turn.role=="user":
                users.append(tok.decode(x[block,lo+turn.body:lo+turn.end].tolist(),skip_special_tokens=False))
            if turn.role=="assistant" and turn.body-1+lo==a%WIDTH:
                require(turn.finished and turn.end+lo-1==b%WIDTH,"shift mismatch")
                break
        else:
            raise ValueError("missing answer")
        yield text,int(b-a),users


def inserted(tok):
    with (S2/"units.jsonl").open() as f:
        for line in f:
            unit=json.loads(line)
            for conv in unit["conversations"]:
                users=[]
                for task,q,_,text in conv:
                    users.append(q)
                    n=len(tok.encode(text,add_special_tokens=False).ids)
                    require(n+1==unit["labels"][task],"width disagreement")
                    yield text,n,users


def count(index,dest):
    tok=Tokenizer.from_file(str(TOKENIZER))
    sizes=defaultdict(Counter)
    for src,stream in (("base",original(index,tok)),("added",inserted(tok))):
        for answer,n,users in stream:
            c=sizes[shape(answer),len(answer),n]
            c[src]+=1
            if visible(answer,users):
                c[src+"_visible"]+=1
            if visible(answer,users[-1:]):
                c[src+"_latest"]+=1
    require(sum(v["base"] for v in sizes.values())==3144,"S0 pure count changed")
    require(sum(v["added"] for v in sizes.values())==299484,"added count changed")
    rows=[]
    for (kind,chars,tokens),c in sorted(sizes.items()):
        rows.append(dict(shape=kind,chars=chars,tokens=tokens,**{key:c[key] for key in
                         ("base","base_visible","base_latest","added","added_visible","added_latest")}))
    write_csv(dest,rows)
    print("Pure rows, visible in any user turn, visible in latest user turn")
    for src in ("base","added"):
        print(src,*[sum(v[src+suffix] for v in sizes.values()) for suffix in ("","_visible","_latest")])
    print("Matched by value shape and width, present on both sides:",
          sum(min(v["base_visible"],v["added_visible"]) for v in sizes.values()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("index",type=Path)
    p.add_argument("dest",type=Path)
    args=p.parse_args()
    count(args.index,args.dest)
