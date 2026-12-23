"""T4 common support. Compare original dialogues only to inserted turns, never to the union."""
import argparse
import csv
import json
from collections import Counter, defaultdict, namedtuple
from pathlib import Path
import sys

from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sft_support_rows import AUDIT, COLUMNS, band
from sft_supervision import D4, TOKENIZER, read_csv, write_csv
from sft_turns import require, shape

Row = namedtuple("Row", COLUMNS)
SOURCES = ("base","added")
LENGTH = ("shape","chars","tokens")
COARSE = LENGTH+("lang","history","band")
MAIN = COARSE+("task","arity")
COLUMNS_OUT = ("task","lang","shape","chars","tokens","history","band","arity")


class Count:
    __slots__=("n","labels","exact","templates","prompts")
    def __init__(self):
        self.n=self.labels=0
        self.exact=set()
        self.templates=set()
        self.prompts=set()

    def add(self,row):
        self.n+=1
        self.labels+=int(row.label_count)
        self.exact.add(row.exact)
        self.templates.add(row.template)
        self.prompts.add(row.prompt)

    def counts(self):
        return dict(rows=self.n,unique=len(self.exact),prompts=len(self.prompts),
                    templates=len(self.templates),labels=self.labels)


def key(row,dims):
    return tuple(getattr(row,k) for k in dims)


def summarize(rows,dims):
    bins=defaultdict(Count)
    for r in rows:
        bins[key(r,dims)].add(r)
    return bins


def marginal(rows,dims):
    return [{**dict(zip(dims,k)),**v.counts()} for k,v in sorted(summarize(rows,dims).items())]


def joint(rows,dims,targets=()):
    bins=defaultdict(lambda:{s:Count() for s in SOURCES})
    for r in rows:
        bins[key(r,dims)][r.source].add(r)
    for k in targets:
        bins[k]  # Retain unobserved d4 cells explicitly.
    results=[]
    for k,counts in sorted(bins.items()):
        a,b=[counts[s].counts() for s in SOURCES]
        label=("shared" if a["rows"] and b["rows"] else "base_only" if a["rows"]
               else "added_only" if b["rows"] else "neither")
        results.append({**dict(zip(dims,k)), "support":label,
                        **{"base_"+m:v for m,v in a.items()}, **{"added_"+m:v for m,v in b.items()},
                        **{"max_pairs_"+m:min(a[m],b[m]) for m in ("rows","unique","templates")}})
    return results


def overlap(rows,stage,dims):
    """Keep unique counts global to the slice. Per-cell minima can count a repeat twice."""
    bins=defaultdict(lambda:{s:Count() for s in SOURCES})
    for r in rows:
        bins[key(r,dims)][r.source].add(r)
    common={k for k,g in bins.items() if all(x.n for x in g.values())}
    result=dict(stage=stage,dimensions="+".join(dims),shared_cells=len(common))
    for source in SOURCES:
        selected=[bins[k][source] for k in common]
        result[source+"_rows"]=sum(c.n for c in selected)
        for attr in ("exact","templates"):
            ids=set()
            for c in selected:
                ids.update(getattr(c,attr))
            result[source+"_"+attr]=len(ids)
    result["max_pairs_rows"]=sum(min(x.n for x in bins[k].values()) for k in common)
    return result


def d4_rows(tok):
    rows=[]
    source=(D4/"cases/pilot.jsonl").read_text().splitlines()
    for line,geo in zip(source, read_csv(D4/"cases/positions.csv"),strict=True):
        c=json.loads(line)
        typ=c["task"]
        value=c["value"]
        require(c["case_id"]==geo["case_id"],"mismatched d4 position")
        token_len=len(tok.encode(value,add_special_tokens=False).ids)
        require(token_len==int(geo["width"]), "d4 value width changed")
        task="copy" if typ.startswith("literal") else "lookup"
        arity="0" if task=="copy" else "6" if typ=="event" else "2"
        rows.append(Row(typ,task,c["lang"],"single",shape(value),str(len(value)),str(token_len),
                        geo["tokens"],band(int(geo["tokens"])),"0",c["case_id"],"",str(c["unit"]),
                        "short","",arity,""))
    require(len(rows)==896,"d4 count changed")
    return rows


def target_support(rows,targets):
    stages={"value":LENGTH, "plus_position":LENGTH+("band",),
            "plus_language":LENGTH+("band","lang"),"matched":MAIN}
    indexes={}
    for label,dims in stages.items():
        keys={key(t,dims) for t in targets}
        bins=defaultdict(Count)
        for r in rows:
            k=key(r,dims)
            if k in keys:
                bins[r.source,k].add(r)
        indexes[label]=bins
    by_task=defaultdict(list)
    for t in targets:
        by_task[t.source,t.lang].append(t)
    for (typ,lang),part in sorted(by_task.items()):
        for s in SOURCES:
            item=dict(task=typ,lang=lang,source=s,requests=len(part),
                      units=len({t.prompt for t in part}),shape=part[0].shape,
                      chars=part[0].chars,tokens=part[0].tokens,band=part[0].band)
            for label,dims in stages.items():
                ks={key(t,dims) for t in part}
                require(len(ks)==1, "d4 stratum split")
                c=indexes[label][s,ks.pop()]
                item[label+"_rows"]=c.n
                item[label+"_unique"]=len(c.exact)
            yield item


def check_totals(counts,local,ref):
    # Counter omits zero counts on disk. Permit an absent cut_labels only
    # if the archived source independently confirms there were no cuts.
    cuts=local.get("cut",0)
    require(cuts==ref["partial"],"T1 truncation count mismatch")
    cut_labels=local["cut_labels"] if cuts else local.get("cut_labels",0)
    require((cut_labels>0)==bool(cuts),"inconsistent clipped labels")
    require(counts["short"]==ref["short_turns"] and counts["short_labels"]==ref["short"] and
            counts["long"]+counts["short"]==ref["end_labels"] and
            counts["long_labels"]+counts["short_labels"]+cut_labels==ref["labels"],
            "T1 denominator mismatch")


def verify(rows,folder):
    by_source=defaultdict(Counter)
    for r in rows:
        require(r.source in SOURCES and band(int(r.pos))==r.band,"invalid source or position")
        require(int(r.tokens)+1==int(r.label_count) and (int(r.tokens)<=16)==(r.level=="short"),
                "invalid length")
        if r.source=="added":
            expected={"copy":"copy","lookup":"lookup","changed":"state","unchanged":"state"}[r.declared]
            require(r.task==expected and r.arity==("0" if expected=="copy" else "3"),
                    "inserted prompt classifier mismatch")
        c=by_source[r.source]
        c[r.level]+=1
        c[r.level+"_labels"]+=int(r.label_count)
        c[r.shape]+=1
    ref=json.loads((AUDIT/"summary/totals.json").read_text())["sources"]
    local=json.loads((folder/"totals.json").read_text())
    ledger=read_csv(AUDIT/"ledger.csv")
    for src,old in zip(SOURCES,ledger[:2],strict=True):
        c=by_source[src]
        check_totals(c,local[src],ref[src])
        for kind in ("digits","letters","alnum"):
            require(c[kind]==int(old["shape_"+kind]),"T1 shape totals differ")
    require(local["base"]["conversations"]==595348 and local["added"]["conversations"]==149742,
            "wrong conversation counts")


def run(folder,dest):
    with (folder/"rows.csv").open(newline="") as f:
        reader=csv.reader(f)
        require(tuple(next(reader))==COLUMNS,"schema changed")
        rows=[Row(*values) for values in reader]
    verify(rows,folder)
    dest.mkdir(parents=True)
    short=[r for r in rows if r.level=="short"]
    typed=[r for r in short if r.shape!="other"]
    print("Matched source denominators",len(rows),"closed",len(short),"short",len(typed),"single ASCII")
    write_csv(dest/"population.csv",marginal(rows,("source","level")))
    write_csv(dest/"requests.csv",marginal(rows,("source","task","lang","history","level")))
    write_csv(dest/"roles.csv",marginal((r for r in rows if r.source=="added"),
                                         ("declared","task","lang","history","arity")))
    write_csv(dest/"shape.csv",marginal(short,("source","shape","tokens")))
    # Typed exact cells; other prose is tabulated separately, never treated as a literal value.
    write_csv(dest/"prose.csv",marginal((r for r in short if r.shape=="other"),
                                        ("source","task","lang","tokens","history","band")))
    targets=d4_rows(Tokenizer.from_file(str(TOKENIZER)))
    write_csv(dest/"cells.csv",joint(typed,COLUMNS_OUT,[key(t,COLUMNS_OUT) for t in targets]))
    write_csv(dest/"d4.csv",list(target_support(typed,targets)))
    write_csv(dest/"potential.csv",joint((r for r in typed if r.source=="added" or int(r.chars)>=4),LENGTH))
    # Requests are compared before conditioning on any answer feature.
    request_dims=("task","lang","history","band","arity")
    write_csv(dest/"request_support.csv",joint(rows,request_dims))
    stages=[
        ("shape",("shape",)),("shape_bpe",("shape","tokens")),("length",LENGTH),
        ("language",LENGTH+("lang",)),("history",LENGTH+("lang","history")),
        ("position",COARSE),("task",COARSE+("task",)),("main",MAIN),("exact_position",MAIN+("pos",)),
        ("task_first",LENGTH+("task",)),("without_position",LENGTH+("task","lang","arity","history")),
        ("ignore_chars",tuple(k for k in MAIN if k!="chars")),
    ]
    checks=[]
    for stage,dims in stages:
        checks.append(overlap(typed,stage,dims))
    pooled=[r._replace(history="single" if r.history=="first" else r.history) for r in typed]
    checks.append(overlap(pooled,"merge_first",MAIN))
    checks.append(overlap([r._replace(lang="zh" if r.lang=="mixed" else r.lang) for r in pooled],
                          "merge_first_mixed",MAIN))
    checks.append(overlap(rows,"request_only",request_dims))
    write_csv(dest/"funnel.csv",checks)
    for item in checks:
        print(item["stage"],item["shared_cells"],item["base_rows"],item["added_rows"],item["max_pairs_rows"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("dest",type=Path)
    args=p.parse_args()
    run(args.folder,args.dest)
