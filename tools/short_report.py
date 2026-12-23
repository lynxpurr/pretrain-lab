"""Aggregate only recorded measurements. Additional reference scoring is a sensitivity check."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
import torch
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from short_eval import TOKENIZER, REFERENCE, table, paired, digest, scores, grade
from short_cases import read_rows, TASKS
from eval import load_model


def ref(row):
    if row["task"]=="translate":
        return row["reference"]
    event,day,n,deadline=(row[k] for k in ("event","day","capacity","deadline"))
    if row["lang"]=="zh":
        return f"{event}将于6月{day}日举行。本次活动限{n}人，报名截止日期为6月{deadline}日。请提前确认活动地点，安排好出行时间。"
    return (f"Join us for the {event} on May {day}. There are {n} places available. "
            f"Register by May {deadline}. Check the venue and plan your journey in advance.")


@torch.inference_mode()
def reference_loss(model,tok,prompt,target):
    prefix=tok.encode("<|im_start|>user\n"+prompt+"<|im_end|>\n<|im_start|>assistant\n").ids
    body=tok.encode(target).ids+[2]
    x=torch.tensor([prefix+body[:-1]],device="cuda")
    y=torch.tensor([[-100]*(len(prefix)-1)+body],device="cuda")
    assert x.size(1)<=1024
    return len(body),model(x,y)[1].item()


def grade_refs(root,arm,path):
    tok=Tokenizer.from_file(str(TOKENIZER))
    model,_,step=load_model(path,"cpu")
    assert step==3815 and digest(path)==json.loads((root/f"{arm}-guards.json").read_text())["sha256"]
    model.eval().to("cuda")
    rows=read_rows(root/"cases/guards.jsonl")
    out=[]
    for r in rows:
        target=ref(r)
        prompt=r["messages"][0]["content"]
        if r["task"]=="long":
            alternative=target.replace(str(r["capacity"]),str(r["capacity"]+1))
        else:
            alternative=target.replace(str(r["number"]),str(r["number"]+1))
        assert alternative!=target
        n,loss=reference_loss(model,tok,prompt,target)
        _,neg=reference_loss(model,tok,prompt,alternative)
        out.append(dict(arm=arm,case_id=r["case_id"],task=r["task"],lang=r["lang"],
                        reference=target,foil=alternative,n=n,loss=loss,foil_loss=neg,
                        lower_reference_nll=int(loss<neg)))
    table(root/f"{arm}-reference.csv",out)
    for task in ("long","translate"):
        group=[r for r in out if r["task"]==task]
        print(arm,task,"ppl",math.exp(sum(r["n"]*r["loss"] for r in group)/sum(r["n"] for r in group)),
              "reference preferred",sum(r["lower_reference_nll"] for r in group),len(group))


def compare(root,dest,arms):
    dest.mkdir(exist_ok=False)
    summary,contrasts,errors=[],[],[]
    for split in ("pilot","dev","levels"):
        grouped={}
        base=read_rows(root/"cases"/f"{split}.jsonl")
        for arm in arms:
            path=root/f"{arm}-{split}.jsonl"
            meta=json.loads(path.with_suffix(".json").read_text())
            assert meta["outputs"]==digest(path) and meta["cases"]==digest(root/"cases"/f"{split}.jsonl")
            rows=read_rows(path)
            grouped[arm]=rows
            for r,s in zip(rows,base,strict=True):
                assert all(r[k]==v for k,v in s.items())
                marks=grade(s,r["answer"],r["stop"])
                assert all(r[k]==v for k,v in marks.items())
                if not r["strict"]:
                    errors.append(dict(arm=arm,split=split,id=r["case_id"],target=r["target"],
                                       expected=r["expected"],stop=r["stop"],reason=r["diagnostic"],
                                       wrong_new_value=r["overwritten"],answer=r["answer"]))
            result=scores(rows)
            assert result==meta["metrics"]
            summary.append(dict(arm=arm,split=split,**result))
            for other in grouped:
                if other!=arm:
                    for pair in paired(rows,grouped[other]):
                        contrasts.append(dict(split=split,comparison=arm+"-"+other,**pair))
    table(dest/"summary.csv",summary)
    table(dest/"paired.csv",contrasts)
    table(dest/"errors.csv",errors)
    for arm in arms:
        dev=read_rows(root/f"{arm}-dev.jsonl")
        groups={k:[r for r in dev if r["task"]==k] for k in TASKS}
        join=[]
        for k,rows in groups.items():
            join.append(dict(arm=arm,task=k,n=len(rows),**{i:sum(int(r[i]) for r in rows)
                   for i in ("strict","shape","opening","ended","overwritten")},
                   literal_matches=sum(r["expected"] in r["answer"] for r in rows)))
        table(dest/f"{arm}-tasks.csv",join)
    print("Stored",len(summary),"sets and",len(errors),"error cards")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--arms",nargs="+",default=["A","S0"])
    p.add_argument("--ckpt",type=Path)
    p.add_argument("--dest",type=Path)
    args=p.parse_args()
    if args.dest:
        compare(args.root,args.dest,args.arms)
    else:
        for arm in args.arms:
            grade_refs(args.root,arm,REFERENCE.get(arm,args.ckpt))
