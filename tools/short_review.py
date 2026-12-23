"""Build a model-anonymous, deduplicated review sheet and apply shared decisions."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from short_cases import read_rows
from short_eval import table


def screen(row):
    text=row["answer"].strip()
    if row["stop"]=="length":
        return "cut"
    if not text:
        return "empty"
    nums=re.findall(r"[0-9]+",text)
    if row["task"]=="translate":
        if text.rstrip(" .。").lower()==row["source"].rstrip(" .。").lower():
            return "echo"
        if row["name"] not in text or str(row["number"]) not in nums:
            return "missing_literal"
        rest=text.replace(row["name"],"")
        present = re.search("[一-鿿]",rest) if row["lang"]=="zh" else re.search("[a-zA-Z]",rest)
        if not present:
            return "no_target_language"
    return "inspect"


def review(root,arms,folder,labels=None):
    truth=read_rows(root/"cases/guards.jsonl")
    assert len(truth)==120 and len({r["case_id"] for r in truth})==120
    pool={}
    mapping=[]
    for arm in arms:
        rows=read_rows(root/f"{arm}-guards.jsonl")
        for gold,r in zip(truth,rows,strict=True):
            if any(r[k]!=v for k,v in gold.items()):
                raise ValueError("mismatched guard set")
            reason=screen(r)
            uid=hashlib.sha256(json.dumps([r["case_id"],r["answer"],r["stop"]],
                                           ensure_ascii=False).encode()).hexdigest()[:16]
            mapping.append(dict(model=arm,case_id=r["case_id"],uid=uid,
                                task=r["task"],lang=r["lang"],screen=reason))
            pool[uid]=dict(uid=uid,screen=reason,question=r["messages"][0]["content"],
                           reference=r.get("reference",""),answer=r["answer"],stop=r["stop"])
    if labels is None:
        folder.mkdir(exist_ok=False)
        table(folder/"anonymous.csv",[pool[k] for k in sorted(pool)])
        table(folder/"key.csv",mapping)
    else:
        with labels.open() as f:
            reviews=list(csv.DictReader(f))
        decisions={r["uid"]:r["judgment"] for r in reviews}
        pending={u for u,v in pool.items() if v["screen"]=="inspect"}
        if len(decisions)!=len(reviews) or set(decisions)!=pending:
            raise ValueError("Incomplete or duplicate judgments")
        for r in mapping:
            r["judgment"]=decisions.get(r["uid"],r["screen"])
            r["pass"]=int(r["judgment"]=="pass")
        table(folder/"labels.csv",mapping)
        summary=[]
        for arm in arms:
            for task in ("translate","long"):
                for lang in ("zh","en","both"):
                    group=[r for r in mapping if r["model"]==arm and r["task"]==task and
                           (lang=="both" or r["lang"]==lang)]
                    summary.append(dict(arm=arm,task=task,lang=lang,n=len(group),
                                        passed=sum(r["pass"] for r in group),
                                        ended=sum(r["screen"]!="cut" for r in group)))
        table(folder/"summary.csv",summary)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("folder",type=Path)
    p.add_argument("--arms",nargs="+",default=["A","S0"])
    p.add_argument("--labels",type=Path)
    args=p.parse_args()
    review(args.root,args.arms,args.folder,args.labels)
