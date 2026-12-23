"""Inspect stored v2e labels and turns. Do not log any user text."""
import json
import random
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

ROOT = Path("data/sft-mix-v2e")
B = 1024
tok = Tokenizer.from_file("data/tokenizer-32k/tokenizer.json")
headers = {role:tok.encode(f"<|im_start|>{role}\n").ids
           for role in ("user","assistant","system","tool")}


def raw():
    stats = Counter()
    first = {}
    with Path("data/raw/minimind_dataset/sft_t2t_mini.jsonl").open() as f:
        for i, line in enumerate(f,1):
            turns = json.loads(line)["conversations"]
            stats["rows"] += 1
            stats["multi_user_rows"] += sum(m["role"]=="user" for m in turns)>1
            for m in turns:
                for k in ("tools","tool_calls","reasoning_content"):
                    if m.get(k):
                        stats[k] += 1
                        first.setdefault(k,i)
    print("raw, counts of nonempty fields",dict(stats),"first 1-based row",first)


def audit(split, held=None):
    x = np.memmap(ROOT/f"{split}.bin",mode="r",dtype=np.uint16)
    y = np.memmap(ROOT/f"{split}.labels.bin",mode="r",dtype=np.int16)
    active = (y!=-100).reshape(-1,B)
    total = int(active.sum())
    if split=="train":
        assert np.all(active[::4,:-1])
        active[::4] = False
    active = active.ravel()
    starts = np.flatnonzero(active & ~np.roll(active,1))
    ends = np.flatnonzero(active & ~np.roll(active,-1))
    n = int(active.sum())
    print("\n",split,"input",len(x),"supervised",total,"replay",total-n,"assistant",n)
    p = np.flatnonzero(x==1)
    role = x[p+1]
    for name,h in headers.items():
        ids = p[role==h[1]]
        valid = ids[ids%B<=B-len(h)-1]
        empty = int((x[valid+len(h)]==2).sum())
        print(name,len(ids),"empty",empty)
    assert len(starts)==len(ends) and np.all(x[starts]==201)
    a = np.searchsorted(p,starts-3)
    assert np.all(p[a]==starts-3) and np.all(role[a]==headers["assistant"][1])
    complete = y[ends]==2
    length = ends-starts
    print("completed",int(complete.sum()),"partial",int((~complete).sum()),
          "body quantiles 5/25/50/75/95",np.quantile(length[complete],[.05,.25,.5,.75,.95]))
    user,tool = headers["user"][1],headers["tool"][1]
    from_tool = role[a-1]==tool
    to_tool = (a+1<len(p)) & (role[np.minimum(a+1,len(p)-1)]==tool)
    normal = (role[a-1]==user)&~to_tool
    buckets = {"complete":complete, "to_tool":to_tool, "from_tool":from_tool,
               "normal":normal, "without_end":~complete}
    for low,high in [(0,4),(4,16),(16,64),(64,128),(128,256),(256,1024)]:
        keep = (length>low)&(length<=high)&complete
        buckets[f"body_{low+1}_{high}"]=keep
    buckets["normal_le16"]=normal&complete&(length<=16)
    if split=="train":
        # The historical generator contains multi-turn examples. Reproduce the
        # source in isolation and check each response against the packed file.
        revision = "3e0cd4245b56088da892777bc8e053c2b5843adf"
        script = subprocess.check_output(["git","show",revision+":tools/gen_sft_v2_extra.py"])
        expected = subprocess.check_output(["git","show",revision+":data/sft-extra-v2/SHA256SUMS"])
        with tempfile.TemporaryDirectory() as temp:
            subprocess.run([sys.executable,"-IB","-"],cwd=temp,input=script,check=True,stdout=subprocess.DEVNULL)
            folder = Path(temp)/"data/sft-extra-v2"
            subprocess.run(["sha256sum","--strict","-c","-"],cwd=folder,input=expected,
                           check=True,stdout=subprocess.DEVNULL)
            cats=json.loads((ROOT/"meta.json").read_text())["v2_changes"]["train_conv_by_cat"]
            extra=[]
            for kind in ["calibration","format","helpful","concise","translate"]:
                rows=[json.loads(line) for line in (folder/(kind+".jsonl")).read_text().splitlines()]
                assert cats[kind]%len(rows)==0
                extra.extend([(kind,r) for r in rows]*(cats[kind]//len(rows)))
        random.Random(42).shuffle(extra)
        counts=Counter()
        extra_n=0
        for kind,rec in extra:
            for m in rec["conversations"]:
                if m["role"]=="assistant":
                    value=tok.encode(m["content"].strip()).ids+[2]
                    assert np.array_equal(y[starts[extra_n]:ends[extra_n]+1],value)
                    counts[kind]+=len(value)
                    extra_n+=1
        print("verified extras",len(extra),"conversations",extra_n,"responses",dict(counts))
        buckets["extras"] = np.arange(len(a))<extra_n
        assert np.all(normal[:extra_n]) and np.all(complete[:extra_n])
        tool_turns = np.flatnonzero(role==tool)
        prior = p[tool_turns-1]
        print("tool preceded by assistant",int((role[tool_turns-1]==949).sum()),
              "of which no assistant body",int((x[prior+4]==2).sum()))
    for key,mask in buckets.items():
        count, labels = mask.sum(), ((length+1)*mask).sum()
        print(f"{key} responses={count} ({count/len(ends):.3%}) labels={labels} ({labels/n:.4%})")
    # Full user->assistant pair, excluding earlier turns; match using exact bytes.
    same_block = prev_dup = repeated_labels = repeated_reads = 0
    seen_user, seen_pair = Counter(), Counter()
    previous,prev_start = None, None
    if split=="train":
        rng = np.random.default_rng(42)
        offsets = np.sort(np.concatenate([rng.integers(0,len(x)-B-1,size=8) for _ in range(3815*8)]))
        pre = np.asarray((np.arange(len(x)//B)%4==0),dtype=np.int64)
        print("input EOS in dialogue blocks",int((x.reshape(-1,B)[pre==0]==0).sum()))
        def prefix(mask):
            sums = np.zeros(len(x)+1,dtype=np.int32)
            np.cumsum(mask,dtype=np.int32,out=sums[1:])
            return sums[offsets+B] - sums[offsets]
        sup = prefix(y!=-100)
        chat = prefix(active)
        print("replayed assistant labels",chat.sum(),"replay labels",(sup-chat).sum(),
              "microbatch quantiles",np.quantile(sup.reshape(-1,8).sum(1),[0,.05,.5,.95,1]))
        print("replay share of equal microbatch means",
              (1-chat.reshape(-1,8).sum(1)/sup.reshape(-1,8).sum(1)).mean())
    for i in np.flatnonzero(normal & complete):
        start,end = int(p[a[i]-1]), int(ends[i]+2)
        if start//B != (end-1)//B:
            continue
        prompt = x[start:p[a[i]]].tobytes()
        pair = x[start:end].tobytes()
        if split=="val" or prompt in held[0]:
            seen_user[prompt]+=1
        if split=="val" or pair in held[1]:
            seen_pair[pair]+=1
        if previous==pair:
            prev_dup += 1
            if prev_start//B==start//B:
                same_block+=1
                repeated_labels+=length[i]+1
            if split=="train":
                repeated_reads+=offsets.searchsorted(prev_start,side="right")-offsets.searchsorted(end-B)
        previous,prev_start=pair,start
    print("successive identical completed regular pairs",prev_dup,
          "same packed block",same_block,"same block labels",repeated_labels,
          "entire pair twice visible in replayed windows",repeated_reads)
    if held:
        print("validation instances whose user turn occurs in train",sum(held[0][k] for k in seen_user),
              "validation instances whose entire pair occurs in train",sum(held[1][k] for k in seen_pair))
    return seen_user,seen_pair


def sources():
    s = json.loads(Path("data/shards-zhenlm-140m-30b-v2/meta.json").read_text())
    for item in json.loads(Path("data/manifests/zhenlm-140m-30b.json").read_text())["sources"]:
        sid = item["id"]
        print(sid,"manifest",item["repo"],"sources",s["sources"][sid]["repo"],
              "by_source",s["by_source"][sid]["repo"],
              "mismatches",[k for k in ("repo","revision","est_tokens","size_bytes")
                            if item[k]!=s["sources"][sid][k]])


if __name__=="__main__":
    sources()
    raw()
    audit("train",audit("val"))
