"""F19 private frame, disjoint control samples and prior-history checks."""
from bisect import bisect_right
from collections import Counter, defaultdict
from heapq import nsmallest
import json
import os
from pathlib import Path
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality_design import ROOT as F18, read_csv, write_csv, rank, require
from quality_delta import cues
from quality_frame import original
from retention_supply import chat_pairs, identity, normalized, TR, ZH, EN, TOKENIZER
from sft_turns import parse_chat
from translation_replay import ROOT, BOUNDS, BOUNDS_HASH, check

SEED = 20261226
CAPS = {"missing":40,"to_zh":12,"to_en":12}
VIEWS = ("pair","write","label")
INDEX = Path("reports/v3-audit-20261224-f18")


def group(q):
    if "missing_hint" in cues(q):
        return "missing"
    parts = re.split(r"[:：\n]",q,maxsplit=1)
    if len(parts) != 2 or len(parts[0]) > 55 or not TR.search(parts[0]):
        return None
    intro, payload = parts
    en, zh = bool(EN.search(intro)), bool(ZH.search(intro))
    if en and not zh and len(re.findall("[一-鿿]",payload)) >= 3:
        return "to_en"
    if zh and not en and len(re.findall("[A-Za-z]+",payload)) >= 3:
        return "to_zh"
    return None


def exclusions():
    check(INDEX/"SHA256SUMS","07c78cf594b4ed59487db3f12586ac39b93c24ae6f3978d20cfc8d4223d23268")
    blocked = set()
    for folder in ("frame","delta"):
        manifest = F18/(folder+".sha256")
        pins = dict((n,h) for h,n in (l.split("  ",1) for l in (INDEX/"private-files.sha256").read_text().splitlines()))
        check(manifest,pins[manifest.name])
        path = F18/folder/"ballot.jsonl"
        check(path,next(line.split("  ")[0] for line in manifest.read_text().splitlines()
                        if line.endswith("  ballot.jsonl")))
        with path.open() as f:
            blocked.update(normalized(json.loads(line)["question"]) for line in f)
    return blocked


def frame():
    blocked = exclusions()
    (x,y),_ = chat_pairs()
    check(BOUNDS,BOUNDS_HASH)
    starts, stops = [], []
    for r in read_csv(BOUNDS):
        offset = int(r["block"])*1024
        starts.append(offset+int(r["start"]))
        stops.append(offset+int(r["stop"]))
    tok = Tokenizer.from_file(str(TOKENIZER))
    tokens = x.ravel()
    def decode(i,j):
        return tok.decode(tokens[i:j].tolist(),skip_special_tokens=False)
    results = []
    for start,a,b in original(x,y):
        q = decode(start+3,a-6)
        pool = group(q)
        if not pool:
            continue
        seq = bisect_right(starts,start)-1
        s,e = starts[seq],stops[seq]
        require(s <= start < a < b < e,"pair outside logical conversation")
        turns,used = parse_chat(tokens[s:e],y.ravel()[s:e])
        pos, = [i for i,t in enumerate(turns) if s+t.start==start]
        require(used==e-s and turns[pos].role=="user" and turns[pos+1].role=="assistant" and
                turns[pos+1].finished and turns[pos+1].body+s==a and turns[pos+1].end+s==b,
                "inconsistent shift")
        earlier = [dict(role=t.role,content=decode(s+t.body,s+t.end)) for t in turns[:pos] if t.body<t.end]
        context = "dialogue" if any(t["role"]!="system" for t in earlier) else (
            "system" if earlier else "first")
        eligible = context=="first" and normalized(q) not in blocked
        results.append(dict(index=seq,turn=pos,pool=pool,context=context,blocked=int(normalized(q) in blocked),
                            eligible=int(eligible),labels=b-a+1,pair=identity(tokens[start:b+1].tobytes()),
                            question=q,answer=decode(a,b),earlier=earlier))
    miss = [r for r in results if r["pool"]=="missing"]
    require(len(miss)==2523 and len({normalized(r["question"]) for r in miss})==728,"F18 denominator")
    require(Counter(r["context"] for r in miss)==dict(first=2520,dialogue=3), "earlier messages drift")
    return results


def sample(records):
    units = defaultdict(list)
    for r in records:
        if r["eligible"]:
            units[r["pool"],r["pair"]].append(r)
    mapping, sizes = {}, []
    for pool, cap in CAPS.items():
        pairs = {k:items for (p,k),items in units.items() if p==pool}
        require(pairs,"empty control group")
        for items in pairs.values():
            require(len({(r["question"],r["answer"],r["labels"]) for r in items})==1,"hash collision")
        for view in VIEWS:
            def candidates():
                for key, items in pairs.items():
                    for copy,rec in enumerate(items[:1] if view=="pair" else items):
                        for slot in range(rec["labels"] if view=="label" else 1):
                            yield rank(pool,key,f"{copy}/{slot}",SEED),key
            count = sum(1 if view=="pair" else len(rs) if view=="write" else
                        sum(r["labels"] for r in rs) for rs in pairs.values())
            draws = nsmallest(cap,candidates())
            sizes.append(dict(pool=pool,view=view,population=count,n=len(draws),
                              distinct=len({key for _,key in draws})))
            for _, key in draws:
                mapping.setdefault((pool,key),Counter())[view] += 1
    ballot, link = [], []
    for i,(pool,k) in enumerate(sorted(mapping,key=lambda z:rank(*z,"shuffle",SEED)),1):
        row = units[pool,k][0]
        ballot.append(dict(id=i,question=row["question"],answer=row["answer"]))
        link.append(dict(id=i,pool=pool,key=k,**{v:mapping[pool,k][v] for v in VIEWS}))
    return sizes, ballot, link


def dump(path,items):
    with path.open("x") as f:
        for row in items:
            print(json.dumps(row,ensure_ascii=False),file=f)


def main(dest):
    os.umask(0o077)
    records = frame()
    sizes,ballot,link = sample(records)
    dest.mkdir(mode=0o700)
    dump(dest/"rows.jsonl",records)
    dump(dest/"ballot.jsonl",ballot)
    write_csv(dest/"link.csv",link)
    write_csv(dest/"sizes.csv",sizes)
    print("Verified 2523 writes, 728 normalized requests, 3 with earlier dialogue.")
    print("Review size",len(ballot),"including controls. Populations",sizes)


if __name__=="__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"frame")
