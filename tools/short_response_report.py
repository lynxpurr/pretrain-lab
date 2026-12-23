"""Replay a sealed D3 field review, retaining original denominators and clustered pairings."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_response_review import (ARMS, FIELDS, LABELS, anonymous, check_sheet, join, read_csv,
                                   read_records, require, sha, write_csv)

SCORES = ("strict", "clear", "conservative")
ITEMS = (*SCORES, *(m for m in LABELS if m != "strict"))


def sealed(sheets):
    names = ("anonymous.csv","pilot.csv","pilot-v2.csv","d1.csv","events.csv","decisions.csv")
    expected = (sheets/"decisions.sha256").read_text().splitlines()
    require(expected == [sha(sheets/name)+"  "+name for name in names],"review seal mismatch")
    parts = [read_csv(sheets/name) for name in names[2:5]]
    require([len(p) for p in parts] == [16,228,163],"unexpected batch sizes")
    combined = read_csv(sheets/"decisions.csv")
    require(sum(parts,[])==combined,"decisions changed after review")
    return combined


@lru_cache(maxsize=12)
def samples(n):
    return np.random.default_rng(20261222).integers(n,size=(10000,n))


def paired(a,b,metrics):
    require(a and a.keys()==b.keys(),"unmatched conditions")
    totals=defaultdict(lambda:np.zeros(len(metrics),dtype=np.int64))
    sizes=Counter()
    for key in sorted(a):
        x,y=a[key],b[key]
        require(x["unit"]==y["unit"],"unit mismatch")
        sizes[x["unit"]]+=1
        totals[x["unit"]]+=np.array([x[k]-y[k] for k in metrics])
    require(len(set(sizes.values()))==1,"unbalanced d3 clusters")
    mat=np.stack(list(totals.values()))
    draws=mat[samples(len(mat))].sum(axis=1)
    limits=np.percentile(draws,(2.5,97.5),axis=0)
    for i,metric in enumerate(metrics):
        left=sum(r[metric] for r in a.values())
        right=sum(r[metric] for r in b.values())
        gain=sum(a[k][metric] > b[k][metric] for k in a)
        loss=sum(a[k][metric] < b[k][metric] for k in a)
        require(gain-loss==left-right==int(mat[:,i].sum()),"inconsistent paired counts")
        if not left and not right:
            status="all_zero"
        elif metric in SCORES and (not any(r["ended"] for r in b.values()) or
                                   not any(r["ended"] for r in a.values())):
            status="no_coverage"
        elif metric in SCORES and not right:
            status="zero_baseline"
        else:
            status="descriptive"
        yield dict(metric=metric,n=len(a),units=len(mat),s2=left,s0=right,gain=gain,loss=loss,
                   delta=left-right,low=round(float(limits[0,i]),3),
                   high=round(float(limits[1,i]),3),status=status)


def group_score(rows):
    require({r["field"] for r in rows}==set(FIELDS[rows[0]["task"]]) and
            len(rows)==len(FIELDS[rows[0]["task"]]),"malformed group")
    require(len({r["unit"] for r in rows})==1,"multiple units per group")
    scores={m:int(all(r[m] for r in rows)) for m in SCORES}
    ended=int(all(r["stop"]!="length" for r in rows))
    require(scores["strict"]<=scores["conservative"]<=scores["clear"]<=ended,"invalid upper bound")
    return dict(unit=rows[0]["unit"],ended=ended,**scores)


def ledger(labels):
    """Partition the original rows once. Do not sum overlapping form/locale slices."""
    by_source=defaultdict(list)
    for r in labels:
        by_source[r["task"],r["source"],r["field"]].append(r)
    for (task,source,field),rows in sorted(by_source.items()):
        counts=Counter(r["diagnosis"] for r in rows)
        yield dict(task=task,source=source,field=field,rows=len(rows),
                   ended=len(rows)-counts["cut"], **{d:counts[d] for d in LABELS},
                   clear=sum(r["clear"] for r in rows),conservative=sum(r["conservative"] for r in rows),
                   also_selects=sum("also_selects" in r["flags"].split("|") for r in rows))


def breakdown(labels):
    """Each d1 pool gets its own table. Joint d2 totals keep repeated units together."""
    cells=defaultdict(lambda:defaultdict(list))
    for r in labels:
        task,source,lang,form=r["task"],r["source"],r["lang"],r["form"]
        scopes=[(lang,form)]
        if task!="d1":
            scopes.append(("both","all"))
        if task=="person":
            scopes.append((lang,"all"))
        for l,f in scopes:
            cells[task,source,l,f][r["arm"]].append(r)
    items,errors,groups,effects=[],[],[],[]
    for (task,source,lang,form),arms in sorted(cells.items()):
        require(set(arms)==set(ARMS),"missing model")
        common=dict(task=task,source=source,lang=lang,form=form)
        pairs=defaultdict(dict)
        for arm in ARMS:
            fields=defaultdict(dict)
            grouped=defaultdict(list)
            for r in arms[arm]:
                scores={k:int(k==r["diagnosis"]) for k in LABELS}
                scores.update({m:r[m] for m in SCORES})
                scores["ended"]=1-scores["cut"]
                scores["unit"]=r["unit"]
                f=r["field"]
                require(r["case_id"] not in fields[f],"duplicate question")
                fields[f][r["case_id"]]=scores
                grouped[r["group"]].append(r)
            for f,values in sorted(fields.items()):
                key=dict(**common,arm=arm,field=f)
                summary={k:sum(row[k] for row in values.values()) for k in (*ITEMS,"ended")}
                require(sum(summary[k] for k in LABELS)==len(values),"category mismatch")
                require(summary["clear"]>=summary["conservative"]>=summary["strict"],"wrong total")
                items.append(dict(**key,n=len(values),units=len({v["unit"] for v in values.values()}),**summary))
                chosen=Counter()
                for r in arms[arm]:
                    if r["field"]!=f:
                        continue
                    if r["clear"]:
                        predicted=f
                    elif r["diagnosis"]=="other_field":
                        predicted=next(t[3:] for t in r["flags"].split("|") if t.startswith("as_"))
                    else:
                        predicted=r["diagnosis"]
                    chosen[predicted]+=1
                require(chosen[f]==summary["clear"] and
                        sum(chosen[z] for z in FIELDS[task] if z!=f)==summary["other_field"],"confusion mismatch")
                for predicted,count in sorted(chosen.items()):
                    errors.append(dict(**key,selected_or_error=predicted,count=count))
                pairs[f][arm]=values
            joined={gid:group_score(rs) for gid,rs in grouped.items()}
            totals={m:sum(r[m] for r in joined.values()) for m in ("ended",*SCORES)}
            groups.append(dict(**common,arm=arm,groups=len(joined),units=len({r["unit"] for r in joined.values()}),
                               **totals))
            pairs["all_fields"][arm]=joined
        for f,arms_by_field in sorted(pairs.items()):
            metrics=(*SCORES,"ended") if f=="all_fields" else ITEMS
            for seed in (42,43,44):
                for effect in paired(arms_by_field[f"S2_{seed}"],arms_by_field[f"S0_{seed}"],metrics):
                    effects.append(dict(**common,field=f,seed=seed,**effect))
    return {"items":items,"confusion":errors,"groups":groups,"paired":effects,
            "ledger":list(ledger(labels))}


def main(sheets,dest):
    decisions=sealed(sheets)
    raw=read_records()
    check_sheet(raw,read_csv(sheets/"anonymous.csv"))
    labels=join(raw,decisions)
    require(len(labels)==2520 and sum(r["strict"] for r in labels)==175,"original grades changed")
    require(all(r["strict"]==(r["status"]=="exact") for r in labels),"strict mismatch")
    require(sum(r["status"]=="pending" for r in labels)==739,"pending count")
    require(len({r["uid"] for r in anonymous(raw)})==407,"unexpected candidate count")
    output=breakdown(labels)
    dest.mkdir(exist_ok=True)
    for name,rows in {"labels":labels,**output}.items():
        write_csv(dest/f"{name}.csv",rows)
        print(name,len(rows))
    print("All rows",dict(Counter(r["diagnosis"] for r in labels)))
    print("Strict, clear, conservative",*[sum(r[m] for r in labels) for m in SCORES])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sheets",type=Path)
    p.add_argument("dest",type=Path)
    args=p.parse_args()
    main(args.sheets,args.dest)
