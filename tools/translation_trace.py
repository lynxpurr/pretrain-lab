"""Verify the F19 source join independently against raw role messages and stored labels."""
from collections import Counter, defaultdict
import csv
import json
import os
from pathlib import Path
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality_design import read_csv, require
from translation_replay import ROOT, RAW, RAW_HASH, BOUNDS, BOUNDS_HASH, check, old, verify
from translation_frame import dump
from retention_supply import TOKENIZER, chat_pairs, identity
from sft_turns import END, HEADS, LF, IGNORE, parse_chat


def reconstruct(tok, messages, width=1024):
    # Independent assembly. Construct next-token targets in a signed buffer.
    ids = []
    targets = np.full(width, IGNORE, dtype=np.int16)
    for msg in messages:
        role = msg.get("role", "user")
        body = tok.encode((msg.get("content") or "").strip(),add_special_tokens=False).ids
        ids.extend(HEADS[role])
        if role == "assistant" and body:
            for i,t in enumerate(body+[END], len(ids)-1):
                if i < width-1:
                    targets[i] = t
        ids.extend(body)
        ids.extend((END,LF))
    return ids[:width],targets[:len(ids)],len(ids)


def locate(origin, wanted):
    counts, selected = Counter(), {}
    with (origin/"source.csv").open(newline="") as f, BOUNDS.open(newline="") as g:
        for i,(source,bound) in enumerate(zip(csv.DictReader(f),csv.DictReader(g),strict=True)):
            counts[source["category"]] += 1
            if i in wanted:
                selected[i] = (source,tuple(int(bound[k]) for k in ("block","start","stop")))
    require(i+1 == 595348 and set(selected)==wanted,"source index coverage")
    meta = json.loads(Path("data/sft-mix-v2e/meta.json").read_text())
    require(dict(counts) == meta["v2_changes"]["train_conv_by_cat"], "category coverage")
    return selected


def raw_rows(origin, selected):
    needed, raw = defaultdict(set), {}
    for link, _ in selected.values():
        needed[link["source"]].add(int(link["line"]))
    for name, numbers in needed.items():
        path = RAW if name=="raw" else origin/"extras"/(name+".jsonl")
        with path.open() as stream:
            for n,line in enumerate(stream,1):
                if n in numbers:
                    raw[name,n]=json.loads(line)
        require(all((name,n) in raw for n in numbers), "missing original record")
    return raw


def trace(frame, origin):
    check(RAW, RAW_HASH)
    check(BOUNDS, BOUNDS_HASH)
    verify(origin/"extras", old("data/sft-extra-v2/SHA256SUMS"))
    (x,y),_ = chat_pairs()
    tok = Tokenizer.from_file(str(TOKENIZER))
    with (frame/"rows.jsonl").open() as f:
        rows = list(map(json.loads,f))
    require(len({(r["index"], r["turn"]) for r in rows}) == len(rows), "duplicate turn")
    selected = locate(origin,{r["index"] for r in rows})
    raw = raw_rows(origin,selected)
    output = []
    for r in rows:
        link, (block,start,end) = selected[r["index"]]
        record = raw[link["source"],int(link["line"])]
        messages = record["conversations"]
        ids, targets, size = reconstruct(tok, messages)
        tokens = x[block,start:end]
        labels = y[block,start:end]
        require(np.array_equal(tokens,ids) and np.array_equal(labels,targets), "original input or label drift")
        turns, used = parse_chat(tokens,labels)
        i = r["turn"]
        q, answer = turns[i:i+2]
        require(used==len(tokens) and q.role=="user" and q.finished and answer.role=="assistant"
                and answer.finished and answer.labels==r["labels"] and
                identity(tokens[q.start:answer.end+1].tobytes())==r["pair"], "wrong adjacent pair")
        user = messages[i]
        require((user.get("content") or "").strip()==r["question"] and
                (messages[i+1].get("content") or "").strip()==r["answer"], "raw text drift")
        previous = [dict(role=m.get("role","user"), content=(m.get("content") or "").strip())
                    for m in messages[:i] if (m.get("content") or "").strip()]
        require(previous == r["earlier"], "prior dialogue changed")
        future = [m for m in messages[i+2:] if (m.get("content") or "").strip()]
        other = sum(bool(v) for k,v in record.items() if k!="conversations")
        extra = sum(bool(v) for m in messages[:i+1] for k,v in m.items() if k not in ("role","content"))
        output.append(dict(index=r["index"], turn=i, **link, full_width=size,
                           clipped=int(size>1024), following=len(future),
                           next_user=sum(m.get("role","user")=="user" for m in future),
                           auxiliary=other+extra, pair_clipped=0))
    print("Verified", len(output),"turns,",len(selected),"conversations,",len(raw),"input records")
    return output


if __name__=="__main__":
    os.umask(0o077)
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    dump(folder/"trace.jsonl",trace(folder/"frame",folder/"origin"))
