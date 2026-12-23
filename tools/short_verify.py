"""Read-back checks for S2. Record effective supervision using the original C trajectory."""
from collections import Counter
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from tokenizers import Tokenizer
import torch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_sft import sha256_file
from short_data import BASE, WIDTH, TOKENIZER, mapping, short_stats, protected_values, validate_unit
from short_cases import read_rows, TASKS
from short_audit import legacy, Audit, control
from check_eval_leak import norm
from sft import SFTPairedData


def trajectory(root, masks):
    ck=torch.load("out/v3-sampler/20261221-s42/C/last.pt",mmap=True,map_location="cpu",weights_only=True)
    ref=ck["recipe"]
    assert ck["step"]==ref["total_steps"]==3815 and ck["init_from"]=="out/zhenlm-140m-30b/last.pt"
    assert (ref["sampler"],ref["seed"],ref["batch_size"],ref["grad_accum"])==("shuffle",42,8,8)
    assert ref["tokenizer_sha"]==sha256_file(TOKENIZER)
    for name,digest in ref["data_sha"].items():
        assert sha256_file(BASE/name)==digest
    sampler=SFTPairedData(root,WIDTH,42,"shuffle")
    draws=np.stack([sampler.offsets(8)//WIDTH for _ in range(3815*8)])
    state=sampler.state_dict()
    for key,item in ck["sampler_state"].items():
        if key=="order":
            assert torch.equal(item,state[key])
        else:
            assert item==state[key]
    rng=np.random.default_rng(42)
    expected=np.concatenate([rng.permutation(244142),rng.permutation(244142)[:18]])
    assert np.array_equal(draws.ravel(),expected)
    out={"draws_sha256":hashlib.sha256(draws.astype("<i8").tobytes()).hexdigest()}
    for name,(chat,short) in masks.items():
        labels=np.where(np.arange(len(chat))%4==0,1023,chat)
        totals=labels[draws].sum(1)
        assert totals.min()>0
        active=chat[draws].sum(1)
        small=short[draws].sum(1)
        out[name]=dict(chat_read=int(active.sum()),short_read=int(small.sum()),
                       ratio=float(small.sum()/active.sum()),
                       mean_micro_weight=float(np.mean(small/totals)),
                       chat_weight=float(np.mean(active/totals)),min_supervised=int(totals.min()))
    return out


def readback(folder,dest):
    facts=json.loads((dest/"construction.json").read_text())
    x,y=mapping(BASE)
    X,Y=mapping(dest)
    tok=Tokenizer.from_file(str(TOKENIZER))
    with (dest/"blocks.csv").open() as f:
        index=list(csv.DictReader(f))
    positions=[int(b["source_block"]) for b in index]
    assert len(positions)==len(set(positions))==len(X)
    if facts["smoke"]:
        x=x[positions]
        y=y[positions]
        assert len(X)==1024
    else:
        assert positions==list(range(244142))
        for name in ["val.bin","val.labels.bin"]:
            assert sha256_file(BASE/name)==sha256_file(dest/name)
    assert X.max()<32000 and (Y[:,-1]==-100).all()
    for i in range(0,len(X),2048):
        t=X[i:i+2048]
        l=Y[i:i+2048,:-1]
        assert np.all((l==-100)|(l==t[:,1:]))
    changed=set(np.flatnonzero((X!=x).any(1)))
    assert changed==set(np.flatnonzero((Y!=y).any(1)))=={j for j,b in enumerate(index) if b["appended"]=="1"}
    assert len(changed)==facts["altered"]
    assert all(index[j]["pool_stratum"] and j%4!=0 for j in changed)
    assert np.array_equal(x[::4],X[::4]) and np.array_equal(y[::4],Y[::4])
    actual,chat,small=short_stats(Y)
    orig,old_chat,old_short=short_stats(y)
    assert facts["new"]==actual and facts["base"]==orig
    assert .019<=actual["ratio"]<=.021 and abs(actual["chat"]/orig["chat"]-1)<=.02
    evidence=dict(original=orig,current=actual,identical_blocks=len(X)-len(changed),
                  n_changed=len(changed),replay_blocks=len(X[::4]))
    if not facts["smoke"]:
        evidence["trajectory"]=trajectory(dest,{"S0":(old_chat,old_short),"S2":(chat,small)})
    blocked=protected_values(folder)
    by_source={i:j for j,i in enumerate(positions)}
    targets=Counter()
    original_ids=set()
    seen=set()
    filled=0
    with (dest/"units.jsonl").open() as f:
        for line in f:
            u=json.loads(line)
            validate_unit(u)
            assert u["source_id"] not in original_ids
            original_ids.add(u["source_id"])
            j=by_source[u["block"]]
            changed.remove(j)
            lo,hi=u["start"],u["stop"]
            assert 0<lo<hi<=WIDTH and x[j,lo-2:lo].tolist()==[2,201]
            assert np.all(x[j,lo:]==0) and np.all(y[j,lo-1:]==-100)
            assert np.array_equal(X[j,:lo],x[j,:lo]) and np.array_equal(Y[j,:lo],y[j,:lo])
            assert np.all(X[j,hi:]==0) and np.all(Y[j,hi:]==-100)
            # Verify both the input transcript and each target run independent of the packer.
            i=lo
            for conv in u["conversations"]:
                key=tuple(t[1] for t in conv)
                assert key not in seen
                seen.add(key)
                for role,question,_,gold in conv:
                    assert gold not in blocked
                    start=i
                    for who,value in [("user",question),("assistant",gold)]:
                        header=[1,23062,201] if who=="user" else [1,949,15893,201]
                        assert X[j,i:i+len(header)].tolist()==header
                        i+=len(header)
                        end=i+int(np.flatnonzero(X[j,i:]==2)[0])
                        assert X[j,end+1]==201 and tok.decode(X[j,i:end].tolist(),skip_special_tokens=False)==value
                        if who=="assistant":
                            assert np.all(Y[j,start:i-1]==-100) and np.all(Y[j,end:end+2]==-100)
                            assert 1<=end-i<=16 and np.array_equal(Y[j,i-1:end],X[j,i:end+1])
                            targets[role]+=end-i+1
                        i=end+2
            assert i==hi
            filled+=hi-lo
    assert not changed and targets==facts["extra_labels"]
    assert targets.total()==actual["chat"]-orig["chat"]==actual["short"]-orig["short"]
    assert all(.225<=targets[k]/targets.total()<=.275 for k in TASKS)
    return dict(**evidence,unique_dialogues=len(seen),labels=targets,filled_positions=filled)


def audit_new(folder,dest):
    control()
    cases=[r for s in ("pilot","dev","guards","levels")
           for r in read_rows(folder/"cases"/(s+".jsonl"))]
    seen=set()
    for origin,role,text in legacy():
        if role=="user" and norm(text) and text not in seen:
            seen.add(text)
            cases.append(dict(case_id=f"old-{len(seen)}",messages=[{"role":"user","content":text}]))
    audit=Audit(cases)
    with (dest/"units.jsonl").open() as f:
        for line in f:
            for conv in json.loads(line)["conversations"]:
                for _,q,_,v in conv:
                    audit.check("S2","user",q)
                    audit.check("S2","assistant",v)
    audit.write(folder/"added-overlap.csv")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("data",type=Path)
    p.add_argument("--audit",action="store_true")
    args=p.parse_args()
    if args.audit:
        audit_new(args.folder,args.data)
    else:
        print(json.dumps(readback(args.folder,args.data),indent=2))
