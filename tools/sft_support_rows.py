"""T4: recover the exact logical turn, keeping raw text and row identities local."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import blake2b
import json
from pathlib import Path
import random
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sft_turns import parse_chat, check_append, require, script, shape, VALUE_REQUEST
from sft_supervision import BASE, S2, WIDTH, TOKENIZER, mapping, verify_files, write_csv
from short_data import DOMAINS, validate_unit

AUDIT = Path("reports/v3-audit-20261222-t1")
COLUMNS = ("source","task","lang","history","shape","chars","tokens","pos","band","label_count",
           "exact","template","prompt","level","cue","arity","declared")
# Query-side heuristics do not inspect the answer. Keep audited S2 roles separately.
ARITH = re.compile(r"\d+\s*(?:[-+×*/加减]|乘以|除以|plus|minus|times|divided by)\s*\d+",re.I)
COPY = re.compile(r"原样(?:写出|输出|返回|复写|复制|照抄)|复写|照抄|抄录|只复制|只回复.{0,12}序列号|"
                  r"\b(?:copy|repeat|transcribe|reproduce|send back)\b",re.I)
BIND = re.compile(r"[\w]+\s*(?:=|:|：|→)\s*([A-Za-z0-9]+)(?![A-Za-z0-9])")
CHANGE = re.compile(r"更新|换成|改记为|改为|改成|\b(?:set|revise|is now|change|update)\b",re.I)
RETRIEVE = re.compile(r"查|对应|代号|编号|序列号|标记|只给|只回|解释|附加文字|"
                      r"\b(?:look up|read|key|code|value|no extra words|no explanation)\b",re.I)
TRANSLATE = re.compile(r"翻译|译成|译为|\btranslat(?:e|ion|ing)\b",re.I)
MASK_VALUE = re.compile(r"[A-Za-z0-9]*[0-9][A-Za-z0-9]*")


def identity(data):
    return blake2b(data,digest_size=16).hexdigest()


def band(pos):
    require(0 <= pos < WIDTH, "position outside block")
    return next(name for upper,name in [(17,"0000-0017"),(67,"0018-0067"),(127,"0068-0127"),
                                        (511,"0128-0511"),(767,"0512-0767"),(1023,"0768-1023")] if pos<=upper)


def language(query):
    # Literal codes in Chinese can contain Latin letters. Remove whole runs with a digit.
    return script(MASK_VALUE.sub(" ",query)) if query is not None else "unknown"


def query_kind(query,previous,history):
    if history in ("tool","unclear") or not query:
        return "context"
    if ARITH.search(query):
        return "arithmetic"
    if TRANSLATE.search(query):
        return "translate"
    if COPY.search(query):
        return "copy"
    if len(BIND.findall(query))>=2 and RETRIEVE.search(query):
        return "lookup"
    if history=="later" and RETRIEVE.search(query) and any(
            len(BIND.findall(q))>=2 for q in previous):
        return "state" if CHANGE.search(query) or any(CHANGE.search(q) for q in previous) else "lookup"
    return "extract" if VALUE_REQUEST.search(query) else "other"


def family(query,unit=None):
    text = MASK_VALUE.sub("<v>",query or "")
    if unit is not None:
        domain=DOMAINS[unit["domain_index"]][2 if unit["language"]=="en" else 0]
        for key in sorted([domain,*unit["initial"]],key=len,reverse=True):
            # The generator may use the same surface in a domain and a query key.
            text=text.replace(key,"<slot>")
    return identity(" ".join(text.lower().split()).encode())


def history_kind(roles,index):
    if "tool" in roles[:index]:
        return "tool"
    if not index or roles[index-1]!="user":
        return "unclear"
    if roles[:index].count("user")>1:
        return "later"
    return "first" if roles.count("user")>1 else "single"


def base_intervals(path,x):
    """One writer.append call per interval. A change of speaker is not a session delimiter."""
    prev, cursor = -1, 0
    with path.open() as f:
        for e in csv.DictReader(f):
            block,start,stop = [int(e[k]) for k in ("block","start","stop")]
            if block!=prev:
                if prev!=-1:
                    require(not x[prev,cursor:].any(), "uncovered conversation suffix")
                expected=prev+1
                if expected%4==0:
                    expected+=1
                require(block==expected,"replay or missing block")
                prev,cursor=block,0
            require(block%4 and start==cursor and start<stop<=x.shape[1],"overlap, gap or bad interval")
            cursor=stop
            yield block,start,stop
    require(prev==len(x)-1 and not x[prev,cursor:].any(),"incomplete index")


class Inventory:
    def __init__(self,tok,writer):
        self.tok=tok
        self.writer=writer
        self.totals=defaultdict(Counter)
        self.random=random.Random(20261223)
        self.samples={}
        self.pop=Counter()
        self.rare=[]
        self.terms=Counter()

    def sample(self,stratum,entry):
        self.pop[stratum]+=1
        n=self.pop[stratum]
        slot=n-1 if n<=4 else self.random.randrange(n)
        if slot<4:
            self.samples[stratum,slot]=entry

    def conversation(self,source,block,x,turns,origin,unit=None,answers=None):
        roles=[t.role for t in turns]
        users=[]
        stats=self.totals[source]
        stats["conversations"]+=1
        seen=0
        for i,t in enumerate(turns):
            if t.role=="user":
                users.append(self.tok.decode(x[origin+t.body:origin+t.end].tolist(),skip_special_tokens=False))
            if t.role!="assistant":
                continue
            stats["headers"]+=1
            if not t.labels:
                stats["empty"]+=1
                continue
            start,end=origin+t.body,origin+t.end
            stats["labels"]+=t.labels
            if not t.finished:
                stats["cut"]+=1
                stats["cut_labels"]+=t.labels
                continue
            text=self.tok.decode(x[start:end].tolist(),skip_special_tokens=False)
            q=users[-1] if users else None
            hist=history_kind(roles,i)
            task=query_kind(q,users[:-1],hist)
            arity=max((len(BIND.findall(msg)) for msg in users),default=0) if task in ("lookup","state") else 0
            lang=language(q)
            declared="none"
            if answers is not None:
                declared,expected,_,gold=answers[seen]
                seen+=1
                require((q,text)==(expected,gold) and lang==unit["language"], "source or language mismatch")
                require(unit["labels"][declared]==t.labels,"insert label count")
                self.terms[declared,task]+=1
            typ=shape(text)
            typ=typ if typ in ("digits","letters","alnum") else "other"
            level="short" if end-start<=16 else "long"
            stats[level]+=1
            stats[level+"_labels"]+=t.labels
            if typ!="other":
                stats[typ]+=1
            # Use only this conversation's token IDs. Exclude unrelated turns in the block.
            whole=identity(x[origin:end+1].tobytes())
            prefix=identity(x[origin:start].tobytes())
            tpl=family(q,unit)
            cue=int(bool(q and VALUE_REQUEST.search(q)))
            self.writer.writerow((source,task,lang,hist,typ,len(text),end-start,start,band(start),
                                  t.labels,whole,tpl,prefix,level,cue,arity,declared))
            # No source text or row-level hashes are exported into reports.
            info=dict(block=block,header=origin+t.start,task=task,lang=lang,history=hist,
                      shape=typ,tokens=end-start,position=start,declared=declared,
                      request=(q or "")[:300],answer=text[:110])
            if source=="base" and typ in ("digits","alnum") and 4<=len(text)<=10:
                self.rare.append(info)
            if source=="added":
                self.sample("added_"+declared,info)
            elif task in ("copy","lookup","state","extract","arithmetic"):
                self.sample("base_"+task+"_"+level,info)
            elif level=="short":
                self.sample("base_other_"+typ,info)
        if answers is not None:
            require(seen==len(answers),"incomplete inserted conversation")


def scan(folder,intervals):
    from short_cases import TRAIN_DOMAINS
    verify_files()
    tok=Tokenizer.from_file(str(TOKENIZER))
    x,y=mapping(BASE)
    X,Y=mapping(S2)
    folder.mkdir(mode=0o700)
    with (folder/"rows.csv").open("x",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(COLUMNS)
        inv=Inventory(tok,writer)
        for i,(block,lo,hi) in enumerate(base_intervals(intervals,x),1):
            turns,used=parse_chat(x[block,lo:hi],y[block,lo:hi])
            require(used==hi-lo,"padding inside conversation")
            inv.conversation("base",block,x[block],turns,lo)
            if i%100000==0:
                print("Replayed conversations",i,flush=True)
        require(i==595348,"incorrect source count")
        seen=set()
        with (S2/"units.jsonl").open() as units:
            for i,line in enumerate(units):
                unit=json.loads(line)
                validate_unit(unit)
                b,lo,hi=(unit[k] for k in ("block","start","stop"))
                require(b not in seen and b%4 and unit['source_id']==f"syn-{i:07d}","duplicate unit or block")
                seen.add(b)
                turns=check_append(x[b],y[b],X[b],Y[b],lo,hi)
                unit["domain_index"]=TRAIN_DOMAINS.index(unit["domain"])
                # The inserted unit contains two logically separate conversations.
                j=0
                for conv in unit["conversations"]:
                    part=turns[j:j+2*len(conv)]
                    offset=part[0].start
                    seq=X[b,lo+offset:lo+part[-1].end+2]
                    labels=Y[b,lo+offset:lo+part[-1].end+2]
                    msg,n=parse_chat(seq,labels)
                    require(n==len(seq),"insert padding")
                    inv.conversation("added",b,X[b],msg,lo+offset,unit,conv)
                    j+=len(part)
                require(j==8,"wrong inserted size")
        require(len(seen)==74871,"unit count mismatch")
    ref=json.loads((AUDIT/"summary/totals.json").read_text())["sources"]
    for src,c in inv.totals.items():
        r=ref[src]
        for k,v in {"headers":"headers","empty":"empty","labels":"labels","cut":"partial",
                    "short":"short_turns","short_labels":"short"}.items():
            require(c[k]==r.get(v,0),f"{src} mismatch: {k}")
        require(c["short"]+c["long"]==r["end_labels"],"end count")
        require(c["short_labels"]+c["long_labels"]+c["cut_labels"]==c["labels"],"label accounting")
        print(src,dict(c),flush=True)
    print("S2 declared vs prompt cues",sorted(inv.terms.items()))
    write_csv(folder/"sample.csv",[dict(stratum=k[0],slot=k[1],population=inv.pop[k[0]],**v)
                                   for k,v in sorted(inv.samples.items())])
    if inv.rare:
        write_csv(folder/"rare.csv",inv.rare)
    (folder/"totals.json").write_text(json.dumps(inv.totals,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("intervals",type=Path)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    scan(args.folder,args.intervals)
