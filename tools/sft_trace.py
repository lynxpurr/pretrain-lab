"""Trace edge blocks back to raw messages and confirm the type of single-value requests."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_sft import conversation_segments
from sft_turns import HEADS, END, LF, IGNORE, VALUE_REQUEST, parse_chat, require, shape
from sft_supervision import BASE, TOKENIZER, WIDTH, mapping, read_csv, write_csv

RAW=Path("data/raw/minimind_dataset/sft_t2t_mini.jsonl")


def shifted(seq,mask):
    """Apply the historical one-token shift without coercing -100 to uint16."""
    require(len(seq)>0 and len(mask)>=len(seq) and max(seq)<32000,"invalid raw prefix")
    targets=np.full(len(seq),IGNORE,dtype=np.int16)
    keep=np.asarray(mask[:len(seq)-1],dtype=bool)
    targets[:-1][keep]=seq[1:][keep]
    return targets


def trace_edges(work,tok):
    x,y=mapping(BASE)
    index=defaultdict(list)
    for edge in read_csv(work/"summary/block_edges.csv"):
        block=int(edge["block"])
        index[x[block].tobytes()].append(block)
    # The key shortlists possible records. Only exact tokens AND shifted labels count.
    width=96
    prefixes={tok.decode(x[ids[0]].tolist(),skip_special_tokens=False)[:width] for ids in index.values()}
    matches=defaultdict(list)
    with RAW.open() as f:
        for line_no,line in enumerate(f,1):
            messages=json.loads(line).get("conversations") or []
            start=""
            for m in messages:
                start+=f"<|im_start|>{m.get('role','user')}\n{(m.get('content') or '').strip()}<|im_end|>\n"
                if len(start)>=width:
                    break
            if start[:width] not in prefixes:
                continue
            ids,mask,_=conversation_segments(tok,messages,dict(HEADS),[END,LF])
            if len(ids)<=WIDTH:
                continue
            seq=np.array(ids[:WIDTH],dtype=np.uint16)
            key=seq.tobytes()
            if key not in index:
                continue
            targets=shifted(seq,mask)
            require(all(np.array_equal(y[b],targets) for b in index[key]),"raw label mismatch")
            matches[key].append((line_no,len(ids),mask[WIDTH-1]))
    require(index.keys()==matches.keys(),"untraced clipped input")
    out=[]
    for key,blocks in index.items():
        candidates=matches[key]
        require(len({m for _,_,m in candidates})==1,"ambiguous last mask")
        turns,_=parse_chat(x[blocks[0]],y[blocks[0]])
        last=turns[-1]
        out.append(dict(block=blocks[0],copies=len(blocks),matched_lines=len(candidates),
                        min_raw_tokens=min(n for _,n,_ in candidates),max_raw_tokens=max(n for _,n,_ in candidates),
                        last=last.role,reason=last.state,old_extra_label=candidates[0][2]))
    require(len(out)==json.loads((BASE/"meta.json").read_text())["skipped_long"],"edge count drift")
    write_csv(work/"summary/trace.csv",out)
    print("Edge blocks",sum(r["copies"] for r in out),"distinct",len(out),
          "matching raw lines",sum(r["matched_lines"] for r in out),
          "extra pre-shift labels",sum(r["copies"]*r["old_extra_label"] for r in out),flush=True)


def trace_values(work,tok):
    x,y=mapping(BASE)
    # Independently select complete labels in 1..16-token runs, then locate the last user.
    active=y!=IGNORE
    active[::4]=False
    first=np.flatnonzero(active.ravel() & ~np.roll(active.ravel(),1))
    end=np.flatnonzero(active.ravel() & ~np.roll(active.ravel(),-1))
    idx=(end-first<=16)&(y.ravel()[end]==END)
    candidates=first[idx]
    require(len(candidates)==74453,"wrong short count")
    last_block=-1
    rare=[]
    counts=Counter()
    m=Counter()
    subset=[]
    for a,z in zip(candidates,end[idx],strict=True):
        block=int(a//WIDTH)
        if block!=last_block:
            turns,_=parse_chat(x[block],y[block])
            users={}
            prior=None
            for t in turns:
                if t.role=="system":
                    prior=None
                if t.role=="user":
                    prior=t
                if t.role=="assistant":
                    users[t.body-1]=prior
            last_block=block
        u=users[a%WIDTH]
        answer=tok.decode(x.ravel()[a+1:z+1].tolist(),skip_special_tokens=False)
        request=tok.decode(x[block,u.body:u.end].tolist(),skip_special_tokens=False) if u else ""
        if z-a==3 and re.fullmatch("[0-9]{6}|[A-Z][a-z]{5}",answer):
            rare.append(dict(block=block,first=int(a%WIDTH),kind=shape(answer),query=request[:120],answer=answer))
        if not VALUE_REQUEST.search(request):
            continue
        operation=bool(re.search(r"\d+\s*(?:[-+×*/加减]|乘以|除以|plus|minus|times|divided by)\s*\d+",request,re.I))
        pattern=shape(answer)
        counts[pattern,operation]+=1
        m[request,answer]+=1
        if not operation or pattern!="digits":
            subset.append(dict(block=block,first=int(a%WIDTH),query=request[:160],answer=answer))
    rows=[dict(shape=k[0],arithmetic_cue=k[1],n=n) for k,n in sorted(counts.items())]
    write_csv(work/"summary/value_cues.csv",rows)
    if rare:
        write_csv(work/"local/rare.csv",rare)
    if subset:
        write_csv(work/"local/nonmath.csv",subset)
    print("Value cue on short turns",sum(counts.values()),"distinct prompts and answers",len(m),
          "shape x arithmetic cue",dict(counts),"rare forms",len(rare),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    args=p.parse_args()
    tok=Tokenizer.from_file(str(TOKENIZER))
    trace_values(args.work,tok)
    trace_edges(args.work,tok)
