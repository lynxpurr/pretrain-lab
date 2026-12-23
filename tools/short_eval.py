"""Native greedy evaluation and paired, hierarchical resampling for the short-answer study."""
from collections import Counter, defaultdict
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np
import torch
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from short_cases import validate, read_rows, save_rows, TASKS
from eval import load_model
from v3_eval import unique_fields

TOKENIZER = Path("data/tokenizer-32k/tokenizer.json")
REFERENCE = {"A":Path("out/sft-v2e-30b/last.pt"),
             "S0":Path("out/v3-sampler/20261221-s42/C/last.pt")}


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def grade(row, answer, stop):
    text = answer.strip()
    gold = row["expected"]
    ended = stop in {"im_end","eos"}
    if isinstance(gold,dict):
        try:
            obj = json.loads(text,object_pairs_hook=unique_fields)
        except (ValueError,RecursionError):
            obj = None
        shape = isinstance(obj,dict) and obj.keys()==gold.keys() and all(type(v)==str for v in obj.values())
        match = shape and obj==gold
        return dict(strict=ended and match,shape=shape,ended=ended,opening=text.startswith("{"),
                    diagnostic="exact" if ended and match else "review",overwritten=False)
    pattern = "".join("[0-9]" if c.isdigit() else "[A-Z]" for c in gold)
    shape = bool(re.fullmatch(pattern,text))
    opening = bool(text and re.fullmatch(pattern[:5],text[0]))
    strict = ended and text==gold
    # Do not infer semantics from a number embedded in a rationale.
    target = re.escape(row["target"])
    final = re.fullmatch(r"(?:答案|结果|Answer|Final answer)\s*[:：=]\s*([A-Za-z0-9]+)[.。]?",text)
    slots = re.fullmatch(r"[\w]+\s*[:：=]\s*[A-Za-z0-9]+(?:[,，、;；]\s*[\w]+\s*[:：=]\s*[A-Za-z0-9]+)*[.。]?",text)
    if not ended:
        diagnostic = "length"
    elif strict:
        diagnostic = "exact"
    elif shape:
        diagnostic = "wrong_value"
    elif final and final[1]==gold:
        diagnostic = "explicit_answer"
    elif slots and target:
        pairs = re.findall(r"([\w]+)\s*[:：=]\s*([A-Za-z0-9]+)",text)
        known = row["source"]
        if "history" in known:
            known = {**known["history"], **known["change"]}
        diagnostic = ("target_slot" if len(pairs)==len(dict(pairs)) and
                      dict(pairs).get(row["target"])==gold and
                      all(known.get(k)==v for k,v in pairs) else "review")
    elif gold in text:
        diagnostic = "review"
    else:
        diagnostic = "other"
    overwritten = (row["task"]=="unchanged" and ended and
                   text==next(iter(row["source"]["change"].values())))
    return dict(strict=strict,shape=shape,ended=ended,opening=opening,
                diagnostic=diagnostic,overwritten=overwritten)


def scores(rows):
    validate(rows)
    groups=defaultdict(dict)
    for r in rows:
        groups[r["group_id"]][r["task"]]=r
        assert 0 < len(r["messages"]) <= 3
    n=len(groups)
    return dict(n=len(rows), pairs=n,
                pair_success=sum(g["changed"]["strict"] and g["unchanged"]["strict"] for g in groups.values()),
                **{k:sum(r[k] for r in rows) for k in ("strict","opening","shape","ended","overwritten")},
                **{k:sum(g[k]["strict"] for g in groups.values()) for k in TASKS})


def controls(cases):
    for rule in ("echo","last_number","oracle"):
        rows=[]
        for r in cases:
            text=r["messages"][-1]["content"]
            if rule=="last_number":
                text=(re.findall(r"[0-9]+",text) or [""])[-1]
            elif rule=="oracle":
                text=r["expected"]
            rows.append({**r,**grade(r,text,"im_end")})
        result=scores(rows)
        assert result["pair_success"]==(len(cases)//4 if rule=="oracle" else 0)
        if rule!="last_number":
            assert result["strict"]==(len(cases) if rule=="oracle" else 0)
        print(rule,result)


@torch.inference_mode()
def infer(model, tok, rows, device):
    # Equal-length input batches. No padding, prompt modifications or constraints.
    batches=defaultdict(list)
    for i,r in enumerate(rows):
        prompt="".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in r["messages"])
        ids=tok.encode(prompt+"<|im_start|>assistant\n",add_special_tokens=False).ids
        limit=128 if r["task"]=="long" else 64
        if len(ids)+limit>model.cfg.block_size:
            raise ValueError(r["case_id"])
        batches[(limit,len(ids))].append((i,ids))
    results=[None]*len(rows)
    for (limit,length),items in sorted(batches.items()):
        for start in range(0,len(items),24):
            batch=items[start:start+24]
            x=torch.tensor([item[1] for item in batch],device=device)
            finished=torch.zeros(len(batch),dtype=torch.bool,device=device)
            for _ in range(limit):
                token=model(x)[0][:,-1].argmax(dim=1)
                x=torch.cat([x,token[:,None]],dim=1)
                finished |= (token==0)|(token==2)
                if finished.all().item():
                    break
            for (idx,_),seq in zip(batch,x[:,length:].tolist()):
                end=next((i for i,t in enumerate(seq) if t in (0,2)),len(seq))
                stop="length" if end==len(seq) else ("eos" if seq[end]==0 else "im_end")
                text=tok.decode(seq[:end],skip_special_tokens=False)
                r=rows[idx]
                rec=dict(**r,answer=text,stop=stop,prompt_tokens=length,answer_tokens=end)
                if r["task"] in TASKS:
                    rec.update(grade(r,text,stop))
                results[idx]=rec
    return results


def table(path, rows):
    with path.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def summarize(rows,folder,name):
    result=scores(rows)
    groups=defaultdict(list)
    for r in rows:
        groups[r["family_id"]].append(r)
    table(folder/f"{name}.csv",[dict(family=f,**scores(part)) for f,part in
                               [("all",rows),*sorted(groups.items())]])
    print(name,result,flush=True)
    return result


def paired(left,right):
    assert len(left)==len(right)
    data=defaultdict(lambda:defaultdict(dict))
    for a,b in zip(left,right):
        assert a["case_id"]==b["case_id"] and a["messages"]==b["messages"] and a["expected"]==b["expected"]
        data[a["family_id"]][a["group_id"]][a["task"]]=(int(a["strict"]),int(b["strict"]))
    def vectors(g):
        x,y=g["changed"],g["unchanged"]
        return [x[0]*y[0]-x[1]*y[1],sum(v[0]-v[1] for v in g.values()),y[0]-y[1]]
    d=np.array([[vectors(g) for g in family.values()] for family in data.values()])
    f,n,_=d.shape
    rng=np.random.default_rng(20261221)
    fi=rng.integers(f,size=(10000,f,1))
    gi=rng.integers(n,size=(10000,f,n))
    boot=d[fi,gi].sum(axis=(1,2))
    return [dict(metric=k,delta=int(d[:,:,j].sum()),low=float(np.percentile(boot[:,j],2.5)),
                 high=float(np.percentile(boot[:,j],97.5))) for j,k in enumerate(("pair_success","strict","unchanged"))]


def run(args):
    folder=args.folder
    for name in args.arms:
        path=REFERENCE.get(name) or args.ckpt
        if not path:
            raise ValueError("Missing candidate weights")
        model,cfg,step=load_model(path,"cpu")
        assert step==3815 and cfg.block_size==1024 and cfg.vocab_size==32000
        tok=Tokenizer.from_file(str(TOKENIZER))
        model.eval().to("cuda")
        meta=dict(model=name,checkpoint=str(path),sha256=digest(path),tokenizer=digest(TOKENIZER),
                  step=step,torch=str(torch.__version__),device=torch.cuda.get_device_name(0),
                  scorer=digest(__file__),generator=digest(Path(__file__).with_name("short_cases.py")),
                  precision="fp32",batch="equal-length <=24",greedy=True,system=False,
                  stop_ids=[0,2],short_limit=64,long_limit=128)
        for split in args.splits:
            target=folder/f"{name}-{split}.jsonl"
            if target.exists():
                raise FileExistsError(target)
            source=folder/"cases"/f"{split}.jsonl"
            cases=read_rows(source)
            if split!="guards":
                validate(cases)
                controls(cases)
            result=infer(model,tok,cases,"cuda")
            save_rows(target,result)
            metrics={} if split=="guards" else summarize(result,folder,f"{name}-{split}")
            target.with_suffix(".json").write_text(json.dumps(dict(**meta,cases=digest(source),
                                                   outputs=digest(target),metrics=metrics),indent=2)+"\n")
            print(name,split,len(result),Counter(r["stop"] for r in result),flush=True)
        del model


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--arms",nargs="+",default=["A","S0"])
    p.add_argument("--splits",nargs="+",default=["pilot","dev","guards"])
    p.add_argument("--ckpt",type=Path)
    run(p.parse_args())
