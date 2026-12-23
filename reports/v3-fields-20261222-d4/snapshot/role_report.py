"""CPU replay of the four d4 baselines. Never impute an answer from a candidate score."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from role_cases import BASELINES, ROOT, TOKENIZER, check, controls, read_rows, sha, write_csv
from role_controls import DATES, FIELDS, ROLES, group_by_table, opposite, require, score

VERDICTS=("strict","cut","other_role","other_field","both_wrong","echo","extract",
          "value_with_unit","labeled","unclassified")


def bucket(rows, *keys):
    result=defaultdict(list)
    for r in rows:
        result[tuple(r[k] for k in keys)].append(r)
    return result


def scored(rows,results,positions):
    out=[]
    for r,a,g in zip(rows,results,positions,strict=True):
        require(a["case_id"]==r["case_id"]==g["case_id"],"answer ID mismatch")
        require(a["prompt_tokens"]==g["tokens"],"prompt length mismatch")
        require(0<=a["answer_tokens"]<=64 and (a["stop"]=="length")== (a["answer_tokens"]==64),
                "invalid answer length")
        marks=score(r,a["answer"],a["stop"])
        require(marks==a["marks"],"archived grade differs")
        losses=a["nll"]
        labels=set() if r["task"].startswith("literal_") else {"target","other"}
        if r["field"] in DATES:
            labels.add("date")
        require(set(losses)==labels and all(math.isfinite(v) and v>=0 for v in losses.values()),
                "missing or invalid loss")
        out.append({**r,**marks,"nll":losses,"answer":a["answer"]})
    return out


def inspect(rest):
    """Return one row per pair with the two queries in opposite directions."""
    r,s=rest
    require(r["group"]==s["group"] and r["value"]!=s["value"], "unpaired prompts")
    if r["field"]==s["field"]:
        axis="other"
        require(r["role"]!=s["role"],"duplicate role")
    else:
        axis="date"
        require({r["field"],s["field"]}==set(DATES) and r["role"]==s["role"],"not a date pair")
    margins=[x["nll"][axis]-x["nll"]["target"] for x in rest]
    return dict(ended=int(all(x["ended"] for x in rest)),strict=int(all(x["strict"] for x in rest)),
                clear=int(all(x["clear"] for x in rest)),preferred=int(min(margins)>0),
                same_preference=int(min(margins)<0<max(margins)),inverse_preference=int(max(margins)<0),
                preference_ties=int(0 in margins),preferred_items=sum(d>0 for d in margins),
                mean_margin=sum(margins)/2)


def pair_stats(rows):
    measured=[r for r in rows if not r["task"].startswith("literal_")]
    pairs=[]
    for (_,field),part in bucket(measured,"group","field").items():
        r,s=part
        first=ROLES[r["reverse"]]
        fixed=r["selected"] if r["selected"] and r["selected"]==s["selected"] else ""
        pairs.append(dict(task=r["task"],lang=r["lang"],unit=r["unit"],field=field,
                          **inspect(part),first=int(fixed==first),last=int(fixed==opposite(first)),
                          fixed_A=int(fixed=="A"),fixed_B=int(fixed=="B"),
                          reversed=int(all(x["verdict"]=="other_role" for x in part))))
    dates=[r for r in measured if r["field"] in DATES]
    for (_,role),part in bucket(dates,"group","role").items():
        r=part[0]
        pairs.append(dict(task="event",lang=r["lang"],unit=r["unit"],field="day_vs_deadline",
                          **inspect(part),reversed=int(all(x["swapped_date"] for x in part))))
    for (task,lang,field),part in bucket(pairs,"task","lang","field").items():
        units=bucket(part,"unit")
        result=dict(task=task,lang=lang,field=field,n=len(part),units=len(units))
        for key in ("ended","strict","clear","preferred","same_preference","inverse_preference",
                    "preference_ties","preferred_items",
                    "first","last","fixed_A","fixed_B","reversed"):
            result[key]=sum(p[key] for p in part) if key in part[0] else ""
        require(sum(result[k] for k in ("preferred","same_preference","inverse_preference","preference_ties"))
                ==len(part),"preference partition mismatch")
        for key in ("strict","preferred"):
            result["all_"+key]=sum(all(p[key] for p in group) for group in units.values())
        result["mean_margin"]=round(sum(p["mean_margin"] for p in part)/len(part),6)
        yield result


def coverage(rows):
    """Report completion ceilings separately by table, activity and underlying record."""
    for (task,lang),part in bucket(rows,"task","lang").items():
        if task.startswith("literal_"):
            continue
        for level,keys in [("table",("group",)),("record",("unit",)),("activity",("group","role"))]:
            if level=="activity" and task!="event":
                continue
            groups=list(bucket(part,*keys).values())
            require(len({len(g) for g in groups})==1,"unequal group sizes")
            values={k:sum(all(r[k] for r in g) for g in groups) for k in ("ended","strict","clear")}
            require(values["strict"]<=values["clear"]<=values["ended"],"invalid group counts")
            yield dict(task=task,lang=lang,level=level,units=len(bucket(part,"unit")),n=len(groups),
                       items_per_group=len(groups[0]),**values)


def literal_bounds(rows):
    """Post-hoc necessary conditions only. Never promote a substring to a passed answer."""
    for (task,lang),part in bucket(rows,"task","lang").items():
        groups=bucket(part,"group")
        hits,solo,prefix=Counter(),Counter(),0
        for r in part:
            text=r["answer"].strip()
            if not r["ended"]:
                prefix+=int(r["value"].startswith(text))
                continue
            vals={v for record in r.get("bindings",{}).values() for v in record.values()}
            vals.add(r["value"])
            found={v for v in vals if re.search(r"(?<![A-Za-z0-9])"+re.escape(v)+r"(?![A-Za-z0-9])",text)}
            group=(r["group"],)
            hits[group]+=int(r["value"] in found)
            solo[group]+=int(found=={r["value"]})
        yield dict(task=task,lang=lang,n=len(part),ended=sum(r["ended"] for r in part),
                   target_present=sum(hits.values()),no_competing_value=sum(solo.values()),
                   tables=len(groups),all_present=sum(hits[k]==len(g) for k,g in groups.items()),
                   all_solo=sum(solo[k]==len(g) for k,g in groups.items()),cut_possible_prefix=prefix)


def transitions(rows):
    """Change just one bit of the factorial design, holding requested key and field fixed."""
    for (task,lang,field),part in bucket(rows,"task","lang","field").items():
        if task.startswith("literal_"):
            continue
        index={(r["unit"],r["role"],str(r["reverse"])+r["swaps"]):r for r in part}
        require(len(index)==len(part),"repeated condition")
        factors=("order",*DATES) if task=="event" else ("order","value")
        for j,axis in enumerate(factors):
            counts=Counter()
            changes=axis==field
            for (unit,role,bits),x in index.items():
                if bits[j]=="1":
                    continue
                y=index[unit,role,bits[:j]+"1"+bits[j+1:]]
                require((x["value"]!=y["value"])==changes,"bad intervention")
                counts["n"]+=1
                counts["both_ended"]+=int(x["ended"] and y["ended"])
                counts["both_strict"]+=int(x["strict"] and y["strict"])
                old,new=x["selected"],y["selected"]
                if old and new:
                    counts["both_candidates"]+=1
                    counts["changed_output"]+=int(x["bindings"][old][field]!=y["bindings"][new][field])
            yield dict(task=task,lang=lang,field=field,axis=axis,target_changes=int(changes),
                       **{k:counts[k] for k in ("n","both_ended","both_strict","both_candidates","changed_output")})


def summary(rows):
    for (task,lang,field),part in bucket(rows,"task","lang","field").items():
        for pos in ("all",0,1):
            cell=[r for r in part if pos=="all" or r["position"]==pos]
            if not cell:
                continue
            counts=Counter(r["verdict"] for r in cell)
            require(set(counts)<=set(VERDICTS),"unknown verdict")
            yield dict(task=task,lang=lang,field=field,position=pos,n=len(cell),
                       **{k:counts[k] for k in VERDICTS},
                       **{k:sum(r[k] for r in cell) for k in ("ended","clear","swapped_date")})


def decision(groups):
    result={}
    for task in ("names","codes","event"):
        for lang in ("zh","en"):
            cells={g["arm"]:g for g in groups if (g["task"],g["lang"],g["level"])==(task,lang,"table")}
            require(set(cells)==set(BASELINES),"missing baseline")
            if task=="event":
                triples=[g for g in groups if (g["task"],g["lang"],g["level"])==(task,lang,"activity")]
                require({g["arm"] for g in triples}==set(BASELINES),"missing activity baseline")
                gate={g["arm"]:g["strict"] for g in triples}
            else:
                gate={a:g["strict"] for a,g in cells.items()}
            nonzero=all(gate[a]>0 for a in BASELINES[1:])
            result[task+"-"+lang]=dict(strict=gate,all_S0_nonzero=nonzero,
                                       next_step="check robustness" if nonzero else "stop expansion")
    return result


def verify(folder,dest):
    path=folder/"cases/pilot.jsonl"
    cases=read_rows(path)
    positions=check(cases,Tokenizer.from_file(str(TOKENIZER)))
    for name,expected in (("positions",positions),("controls",controls(cases))):
        with (folder/f"cases/{name}.csv").open() as f:
            require(list(csv.DictReader(f))==[{k:str(v) for k,v in x.items()} for x in expected],name+" mismatch")
    pins={name:checksum for checksum,name in
          (line.split("  ",1) for line in (folder/"inputs.sha256").read_text().splitlines())}
    require(pins[str(TOKENIZER)]==sha(TOKENIZER) and pins[str(ROOT/"cases/pilot.jsonl")]==sha(path),
            "tokenizer or input drift")
    tables={k:[] for k in ("items","pairs","groups","transitions","bounds")}
    for arm in BASELINES:
        output=folder/f"{arm}.jsonl"
        info=json.loads(output.with_suffix(".json").read_text())
        ref=Path(f"reports/v3-instruction-20261222-d2/raw/{arm}-pilot.json")
        require(pins[str(ref)]==sha(ref),"old metadata changed")
        require(info["checkpoint"]==json.loads(ref.read_text())["checkpoint"],"wrong baseline")
        require(info["arm"]==arm and info["sha256"]==pins[info["checkpoint"]] and
                pins[str(TOKENIZER)]==info["tokenizer"] and info["step"]==3815,"model mismatch")
        require(info["inputs"]==sha(folder/"inputs.sha256") and info["cases"]==sha(path)
                and info["outputs"]==sha(output),"hash mismatch")
        require(info["greedy"] and info["precision"]=="fp32" and not info["system"]
                and info["stop_ids"]==[0,2] and info["limit"]==64,"wrong decoding")
        rows=scored(cases,read_rows(output),positions)
        group_by_table(rows)
        for key,func in (("items",summary),("pairs",pair_stats),("groups",coverage),
                         ("transitions",transitions),("bounds",literal_bounds)):
            tables[key].extend(dict(arm=arm,**r) for r in func(rows))
        print(arm,len(rows),"answers regraded")
    verdict=decision(tables["groups"])
    dest.mkdir(exist_ok=True)
    for key,rows in tables.items():
        write_csv(dest/f"{key}.csv",rows)
    with (dest/"decision.json").open("x") as f:
        json.dump(verdict,f,indent=2)
        f.write("\n")
    print(json.dumps(verdict))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=ROOT)
    p.add_argument("--dest",type=Path)
    args=p.parse_args()
    verify(args.folder,args.dest or args.folder)
