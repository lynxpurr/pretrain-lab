"""F18 private join. Only publish aggregate distributions and interval estimates."""
from collections import Counter, defaultdict
from functools import lru_cache
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality_design import (CAPS, ROOT, SOURCES, VIEWS, cap, digest, read_csv,
                            require, write_csv, zero_upper)

TRANS = {"en_zh","zh_en","other_tr","unresolved_tr"}
BILINGUAL = {"en_zh","zh_en"}
FIELDS = ("person","quantity","predicate","negation","time","date","capacity","deadline","preparation")
OUTCOMES = {"ok","error","unknown","na"}
TASKS = TRANS | {"event","missing","ambiguous","other","admin"}
DOMAINS = {
    "all": ("bilingual","event","tr_miss","event_miss","missing","ambiguous","explicit","event_constraints"),
    "tr": ("translation","bilingual","missing","ambiguous","bilingual_ok","bilingual_error"),
    "note": ("event","admin","ambiguous","event_ok"),
}


def verify_local(root):
    for folder, name in (("frame","frame.sha256"),("delta","delta.sha256"),
                         ("","decisions.sha256"),("","delta_decisions.sha256"),("","missing.sha256")):
        for line in (root/name).read_text().splitlines():
            h,path = line.split("  ",1)
            require(digest(root/folder/path) == h, "private input changed: "+name)


def keyed(rows):
    out = {r["id"]:r for r in rows}
    require(len(rows) == len(out) and set(out) == {str(i+1) for i in range(len(rows))}, "bad IDs")
    return out


def validate(r):
    task, quality = r["task"], r["quality"]
    require(task in TASKS and quality in OUTCOMES, "invalid code")
    if task in TRANS | {"event"}:
        require(quality != "na", "missing answer judgment")
    elif task == "ambiguous":
        require(quality == "unknown", "ambiguous requests cannot establish correctness")
    else:
        require(quality == "na", "out-of-scope quality")
    if "explicit" in r:
        require(all(r[k] in OUTCOMES for k in FIELDS), "invalid field code")
        require(all(r[k] in ("0","1") for k in ("combined","explicit")), "invalid flags")
        if task not in TRANS:
            require(all(r[k] == "na" for k in FIELDS[:5]) and not int(r["explicit"]), "translation fields")
        if task != "event":
            require(all(r[k]=="na" for k in FIELDS[5:]), "notice fields")


def classify(r, tr, note):
    task, quality = r["task"], r["quality"]
    return dict(translation=task in TRANS, bilingual=task in BILINGUAL, event=task=="event",
                tr_miss=task in BILINGUAL and not tr, event_miss=task=="event" and not note,
                missing=task=="missing", ambiguous=task=="ambiguous", admin=task=="admin",
                bilingual_ok=task in BILINGUAL and quality=="ok",
                bilingual_error=task in BILINGUAL and quality=="error",
                event_ok=task=="event" and quality=="ok", explicit=bool(int(r["explicit"])),
                event_constraints=task=="event" and all(r[k]!="na" for k in ("date","capacity","deadline")))


@lru_cache(maxsize=None)
def upper(N,n,k,tails):
    """Exact finite-population upper bound by inverting P(X <= k) >= 1/tails."""
    require(0 <= k <= n <= N and n>0, "invalid sample count")
    denom = math.comb(N,n)
    low, high = k, N-n+k
    while low < high:
        mid = (low+high+1)//2
        count = sum(math.comb(mid,j)*math.comb(N-mid,n-j) for j in range(k+1))
        if count*tails >= denom:
            low = mid
        else:
            high = mid-1
    return low


def estimate(cells):
    """A weighted total and conservative 95% interval over mutually exclusive strata."""
    require(cells, "empty domain")
    tails = 40*max(1,sum(n<N for N,n,_ in cells))
    t = sum(N*k/n for N,n,k in cells)
    lo = sum(N-upper(N,n,n-k,tails) for N,n,k in cells)
    hi = sum(upper(N,n,k,tails) for N,n,k in cells)
    total = sum(N for N,_,_ in cells)
    return dict(population=total,drawn=sum(n for _,n,_ in cells),hits=sum(k for _,_,k in cells),
                estimated=round(t,2),pct=round(100*t/total,4),
                low_pct=round(100*lo/total,4),high_pct=round(100*hi/total,4))


def aggregate(mapping, scores, population):
    units = keyed(mapping)
    labels = keyed(scores)
    require(units.keys() == labels.keys(), "incomplete labels")
    counts, flags, reasons, fields = Counter(), Counter(), Counter(), Counter()
    seen = set()
    for uid, m in units.items():
        r = labels[uid]
        validate(r)
        src, layer = m["source"], m["layer"]
        require(src in SOURCES and layer in CAPS and (src,m["pair"]) not in seen, "duplicate pair")
        seen.add((src,m["pair"]))
        tr,note = int(m["tr"]),int(m["note"])
        require(tr in (0,1) and note in (0,1), "bad cue")
        reasons[src,r["task"],r["quality"],r["reason"]] += 1
        if r["task"] in TRANS | {"event"}:
            for field in FIELDS:
                if r[field]!="na":
                    fields[src,field,r[field]] += 1
        # These two rows tabulate overall quality within each context subset.
        if r["task"] in BILINGUAL:
            if r["person"] != "na" and r["quantity"] != "na":
                fields[src,"person_and_quantity_task",r["quality"]] += 1
            if int(r["combined"]):
                fields[src,"combined_task",r["quality"]] += 1
        u,w = int(m["unique"]),int(m["written"])
        require(u in (0,1) and 0 <= w <= int(m["repeats"]) and u+w>0, "bad draw membership")
        outcome = classify(r,tr,note)
        for view,n in zip(VIEWS,(u,w),strict=True):
            if not n:
                continue
            k = src,view,layer
            counts[k+(tr,note,r["task"],r["quality"])] += n
            flags[k+("distinct",)] += 1
            for name,value in outcome.items():
                flags[k+(name,)] += n*value
            for name,value in (("all",1),("tr",tr),("note",note)):
                flags[k+(name,)] += n*value
            for name in ("bilingual","missing","ambiguous","translation","admin",
                         "bilingual_ok","bilingual_error","event","event_ok"):
                value = outcome[name]
                flags[k+("tr_"+name,)] += n*tr*value
                flags[k+("note_"+name,)] += n*note*value
    stats, estimates = [], []
    require({(p["source"],p["view"],p["layer"]) for p in population} ==
            {(s,v,l) for s in SOURCES for v in VIEWS for l in CAPS} and
            len(population)==len(SOURCES)*len(VIEWS)*len(CAPS), "layer inventory")
    for src in SOURCES:
        for view in VIEWS:
            subset = [r for r in population if r["source"]==src and r["view"]==view]
            components = defaultdict(list)
            for p in subset:
                layer = p["layer"]
                N,n = int(p["population"]),int(p["sampled"])
                k = src,view,layer
                stat = {name:flags[k+(name,)] for name in DOMAINS["all"]}
                require(n == min(N,cap(src,layer)) == flags[k+("all",)] and
                        int(p["distinct_drawn"]) == flags[k+("distinct",)], "frame mismatch")
                for domain,metrics in DOMAINS.items():
                    size = flags[k+(domain,)]
                    # Edge is a census, every other stratum is homogeneous for each F17 cue.
                    require(n==N or size in (0,n), "mixed non-census domain")
                    if size:
                        for metric in metrics:
                            field = metric if domain=="all" else domain+"_"+metric
                            components[domain,metric].append((size if n==N else N,size,flags[k+(field,)]))
                stats.append(dict(**p,**stat,zero_upper_count=zero_upper(N,n) if n else ""))
            for (domain,metric),data in components.items():
                estimates.append(dict(source=src,view=view,domain=domain,metric=metric,**estimate(data)))
    cells = [dict(source=s,view=v,layer=l,tr=t,note=o,task=k,quality=q,n=n)
             for (s,v,l,t,o,k,q),n in sorted(counts.items())]
    labels = [dict(source=s,task=k,quality=q,reason=r,reviewed=n)
              for (s,k,q,r),n in sorted(reasons.items())]
    applicable = [dict(source=s,field=f,judgment=j,reviewed=n) for (s,f,j),n in sorted(fields.items())]
    return {"strata":stats,"estimates":estimates,"cells":cells,"review":labels,"fields":applicable}


def secondary(root):
    labels = keyed(read_csv(root/"delta_decisions.csv"))
    mapping = read_csv(root/"delta/mapping.csv")
    require(set(labels) == {r["id"] for r in mapping} and len(mapping) ==
            len({(r["id"],r["cue"]) for r in mapping}), "bad secondary draw")
    for r in labels.values():
        validate(r)
    rows = []
    for p in read_csv(root/"delta/population.csv"):
        part = [labels[r["id"]] for r in mapping if r["cue"]==p["cue"]]
        require(len(part) == min(12,int(p["remaining"])) == int(p["sample"]), "wrong secondary sample")
        counts = Counter(r["task"] for r in part)
        found = {"translation_delta":sum(counts[t] for t in BILINGUAL),
                 "invitation_delta":counts["event"],"missing_hint":counts["missing"]}[p["cue"]]
        rows.append(dict(**p, matches=found, ambiguous=counts["ambiguous"],missing=counts["missing"],
                         ok=sum(r["quality"]=="ok" for r in part),
                         error=sum(r["quality"]=="error" for r in part),
                         unknown=sum(r["quality"]=="unknown" for r in part)))
    return rows


def report(root, dest):
    verify_local(root)
    tables = aggregate(read_csv(root/"frame/mapping.csv"), read_csv(root/"decisions.csv"),
                       read_csv(root/"frame/population.csv"))
    tables["supplement"] = secondary(root)
    missing = {r["id"] for r in read_csv(root/"decisions.csv") if r["task"]=="missing"}
    reviewed = read_csv(root/"missing.csv")
    require(len(reviewed) == len(missing) and {r["id"] for r in reviewed} == missing, "missing review IDs")
    counts = Counter(r["behavior"] for r in reviewed)
    require(set(counts) <= {"asks_source","other_limitation","restate_instruction","unverifiable"},
            "missing-source review category")
    tables["missing"] = [dict(behavior=k,reviewed=n) for k,n in sorted(counts.items())]
    dest.mkdir()
    for name,rows in tables.items():
        write_csv(dest/(name+".csv"),rows)
    print("Rebuilt", len(tables), "F18 tables")


if __name__=="__main__":
    report(ROOT,Path(sys.argv[1]))
