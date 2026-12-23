"""Small d2 readout pilot. Does a field request produce the right value and nothing else?"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_cases import read_rows, save_rows
from short_paired_cases import ARMS, K2, audit
from short_instruction_cases import ROOT as D1, notices, norm, token_info
from short_eval import TOKENIZER, digest, table

ROOT = Path("out/v3-instruction/20261222-d2")
NAMES = "Brenda Dorian Finley Gloria Kelsey Marcus Roland Sophia".split()
CODES = "281906 493825 607128 832516 724400 582231 934800 170284".split()


def field_rows():
    for i,(name,code) in enumerate(zip(NAMES,CODES,strict=True)):
        values = {"name":name,"code":code}
        for lang in ("zh","en"):
            forms = {"sentence":f"{name} has the code {code}.",
                     "name_first":f"Name={name}, Code={code}",
                     "code_first":f"Code={code}, Name={name}"}
            for form, body in forms.items():
                for key, word in (("name","姓名"),("code","编号")):
                    query = f"只输出{word}。" if lang=="zh" else f"Output only the {key}."
                    yield make_case("person",i,lang,form,key,values,body+"\n"+query)
    for r in notices():
        if r["variant"] != "free":
            continue
        lang = r["lang"]
        values = {k:str(r[k]) for k in ("day","deadline","capacity")}
        text = r["messages"][0]["content"]
        if lang=="zh":
            body = text.split("不编造信息。")[1].split("写清")[0]
            queries = ("活动在几号？","报名几号截止？","限多少人？")
            suffix = "只写数字。"
        else:
            body = text.split("invent facts. ")[1].split(" Include")[0]
            queries = ("What day of the month is the event?", "What day of the month does registration close?",
                       "How many places are available?")
            suffix = " Output only the number."
        assert all(x in body for x in values.values())
        for key, query in zip(values,queries,strict=True):
            yield make_case("event",int(r["unit"]),lang,"facts",key,values,body+"\n"+query+suffix)


def make_case(task,i,lang,form,key,values,prompt):
    return dict(case_id=f"{task}-{lang}-{i:02d}-{form}-{key}", task=task, unit=i, lang=lang, form=form,
                field=key, values=values, messages=[dict(role="user", content=prompt)])


def score(r, text, stop):
    value = text.strip()
    ended = stop in ("im_end","eos")
    exact = ended and value == r["values"][r["field"]]
    other = ended and not exact and value in r["values"].values()
    return dict(exact=int(exact), ended=int(ended), other=int(other),
                swapped=int(other and r["field"] in ("day","deadline") and
                            value == r["values"]["deadline" if r["field"]=="day" else "day"]))


def check(rows,tok):
    assert len(rows)==len({norm(r["messages"][0]["content"]) for r in rows})==168
    assert not ({norm(r["messages"][0]["content"]) for r in rows} &
                {norm(r["messages"][0]["content"]) for r in read_rows(D1/"cases/keep.jsonl")})
    groups=defaultdict(list)
    for r in rows:
        assert len(set(r["values"].values()))==len(r["values"])
        answer=r["values"][r["field"]]
        assert score(r,answer,"im_end")["exact"]
        assert not score(r,answer,"length")["exact"]
        assert not score(r,r["messages"][0]["content"],"eos")["exact"]
        if r["task"]=="person":
            assert len(answer)==6 and len(tok.encode(answer,add_special_tokens=False).ids)==3
        groups[r["case_id"].rsplit("-",1)[0]].append(r)
    for part in groups.values():
        fixed="code" if part[0]["task"]=="person" else "capacity"
        assert sum(score(c,c["values"][fixed],"im_end")["exact"] for c in part)==1
        if fixed=="code":
            assert len({token_info(tok,c)["tokens"] for c in part})==1
    print("Pilot controls OK",len(rows),"items",len(groups),"groups")


def verify(folder,dest,tok):
    src=folder/"cases/pilot.jsonl"
    cases=read_rows(src)
    assert cases==list(field_rows())
    check(cases,tok)
    counts=[]
    details=[]
    for arm in ARMS:
        ref=json.loads((K2/f"{arm}-k1.json").read_text())
        path=folder/f"{arm}-pilot.jsonl"
        meta=json.loads(path.with_suffix(".json").read_text())
        assert meta["sha256"]==ref["sha256"] and meta["checkpoint"]==ref["checkpoint"]
        assert meta["model"]==arm and meta["step"]==3815 and meta["tokenizer"]==digest(TOKENIZER)
        assert meta["precision"]=="fp32" and meta["greedy"] and meta["stop_ids"]==[0,2] and not meta["system"]
        assert meta["short_limit"]==64 and meta["cases"]==digest(src) and meta["outputs"]==digest(path)
        cells=defaultdict(list)
        for c,r in zip(cases,read_rows(path),strict=True):
            assert all(c[k]==r[k] for k in c)
            assert r["prompt_tokens"]==token_info(tok,c)["tokens"]
            assert r["stop"] in ("im_end","eos","length") and (r["answer_tokens"]==64)==(r["stop"]=="length")
            m=score(c,r["answer"],r["stop"])
            details.append(dict(arm=arm,case_id=c["case_id"],**m))
            cells[c["task"],c["lang"],c["form"]].append((c,m))
        for (task,lang,form),part in cells.items():
            group=defaultdict(dict)
            for c,m in part:
                group[c["unit"]][c["field"]]=m["exact"]
            fields={k:sum(g.get(k,0) for g in group.values()) if k in group[0] else ""
                    for k in ("name","code","day","deadline","capacity")}
            counts.append(dict(arm=arm,task=task,lang=lang,form=form,n=len(group),**fields,
                               complete=sum(all(g.values()) for g in group.values()),
                               items=len(part),**{k:sum(m[k] for c,m in part) for k in ("ended","other","swapped")}))
    dest.mkdir(exist_ok=True)
    table(dest/"fields.csv",counts)
    table(dest/"grades.csv",details)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("op",choices=("build","verify"))
    p.add_argument("--folder",type=Path,default=ROOT)
    p.add_argument("--dest",type=Path)
    args=p.parse_args()
    tok=Tokenizer.from_file(str(TOKENIZER))
    if args.op=="build":
        rows=list(field_rows())
        check(rows,tok)
        text=Path("out/v3-short/20261221-p1/s2/units.jsonl").read_text()
        assert not set(CODES).intersection(re.findall("[0-9]{6,}",text))
        (args.folder/"cases").mkdir(parents=True)
        save_rows(args.folder/"cases/pilot.jsonl",rows)
        audit([dict(**r, reuse=False) for r in rows], args.folder/"overlap.csv")
    else:
        verify(args.folder,args.dest or args.folder,tok)
