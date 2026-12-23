"""Read-only CPU audit of stored S0/S2 labels, message boundaries and short-answer supply."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import random
import re
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sft_turns import (HEADS, END, LF, IGNORE, DIRECTIVE, VALUE_REQUEST, candidate, check_append,
                       check_replay, first_char, parse_chat, require, script, shape)

BASE=Path("data/sft-mix-v2e")
S2=Path("out/v3-short/20261221-p1/s2")
TOKENIZER=Path("data/tokenizer-32k/tokenizer.json")
D4=Path("reports/v3-fields-20261222-d4")
TRACES=Path("reports/v3-replication-20261221-r1/exposure.csv")
WIDTH=1024
KINDS=("copy","lookup","changed","unchanged")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def write_csv(path,rows):
    with path.open("x",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with path.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def mapping(root,part="train"):
    x,y=[np.memmap(root/(part+suffix),dtype=dt,mode="r").reshape(-1,WIDTH)
         for suffix,dt in [(".bin",np.uint16),(".labels.bin",np.int16)]]
    require(x.shape==y.shape and x.max()<32000,"size or vocab")
    return x,y


def verify_files():
    require(digest(TRACES)=="3a840833aaec915c6ef4adc18137ebab20cd5957060ba250d161ba8000e1df13",
            "changed reference trajectory")
    require(digest(TRACES.parent/"inputs.sha256")=="c08bb42e7e105b6d2d621a45d6f8dc96a2f3fa8ead874f7e9bb645467d885571",
            "changed replication inputs")
    pinned={p:h for h,p in (line.split("  ",1) for line in
            (TRACES.parent/"inputs.sha256").read_text().splitlines())}
    for root in (BASE,S2):
        for line in (root/"SHA256SUMS").read_text().splitlines():
            sha,name=line.split("  ",1)
            f=root/name
            require(digest(f)==sha,f"binary changed: {f}")
            if root==BASE:
                require(pinned[str(f)]==sha,"wrong S0 input")
    for f in (S2/"SHA256SUMS",BASE/"meta.json",TOKENIZER):
        require(pinned[str(f)]==digest(f),f"changed {f}")
    for name in ("val.bin","val.labels.bin"):
        require(digest(BASE/name)==digest(S2/name),"validation drift")


def capture_prompts(tok,rows):
    """Intercept exactly what the native evaluator encodes, before it allocates a model batch."""
    from short_eval import infer
    from types import SimpleNamespace
    captured=[]
    class Done(Exception):
        pass
    class Recorder:
        def encode(self,text,add_special_tokens):
            require(not add_special_tokens,"evaluation inserted special tokens")
            result=tok.encode(text,add_special_tokens=False)
            captured.append(result.ids)
            if len(captured)==len(rows):
                raise Done
            return result
    try:
        infer(SimpleNamespace(cfg=SimpleNamespace(block_size=WIDTH)),Recorder(),rows,"cpu")
    except Done:
        return captured
    raise ValueError("no prompt capture")


def prompt_audit(tok):
    from build_sft import conversation_segments
    require(tok.get_vocab_size()==32000,"vocabulary mismatch")
    for role,head in HEADS.items():
        require(tok.encode("<|im_start|>"+role+"\n",add_special_tokens=False).ids==head,"role drift")
    require(tok.encode("<|im_end|>\n").ids==[END,LF] and tok.encode("<|endoftext|>").ids==[0],"stop drift")
    for model in ("A","S0_42","S0_43","S0_44"):
        config=json.loads((D4/f"{model}.json").read_text())
        require(config["tokenizer"]==digest(TOKENIZER) and config["stop_ids"]==[0,2]
                and config["cases"]==digest(D4/"cases/pilot.jsonl"),"wrong evaluation inputs")
    rows=[json.loads(x) for x in (D4/"cases/pilot.jsonl").read_text().splitlines()]
    positions=read_csv(D4/"cases/positions.csv")
    require(len(rows)==len(positions)==896,"d4 size")
    counts=Counter()
    captured=capture_prompts(tok,rows)
    for r,pos,ids in zip(rows,positions,captured,strict=True):
        require(r["case_id"]==pos["case_id"] and len(ids)==int(pos["tokens"]),"different d4 geometry")
        answer=tok.encode(r["value"],add_special_tokens=False).ids
        messages=[*r["messages"],dict(role="assistant",content=r["value"])]
        seq,mask,n=conversation_segments(tok,messages,dict(HEADS),[END,LF])
        require(n==1 and seq==ids+answer+[END,LF],"d4 prompt or body segmentation")
        active=[seq[i+1] for i,v in enumerate(mask) if v]
        require(mask.index(1)==len(ids)-1 and active==answer+[END],"d4 mask alignment")
        counts[r["task"],r["lang"]]+=1
    return [dict(task=k[0],lang=k[1],prompts=n) for k,n in sorted(counts.items())]


class Statistics:
    def __init__(self,tok):
        self.tok=tok
        self.states=Counter()
        self.start=Counter()
        self.bins=defaultdict(Counter)
        self.totals=defaultdict(Counter)
        self.samples={}
        self.eligible=Counter()
        self.rng=random.Random(20261222)
        self.edges=[]
        self.position=defaultdict(Counter)
        self.neighbors=Counter()
        self.extra_samples=[]
        self.extra_rng=random.Random(20261223)
        self.value_seen=0

    def sample(self,kind,source,b,t,user,answer,lang):
        self.eligible[source,kind]+=1
        n=self.eligible[source,kind]
        j=n-1 if n<=4 else self.rng.randrange(n)
        if j<4:
            self.samples[source,kind,j]=dict(source=source,stratum=kind,block=b,header=t.start,
                first_label=t.body-1,body_end=t.end,lang=lang,query=(user or "")[:180],answer=answer[:180])

    def scan(self,source,b,x,turns,extra=None,shift=0):
        last_user=None
        stats=self.totals[source]
        short=0
        add_idx=0
        for idx,t in enumerate(turns):
            self.states[source,t.role,t.state]+=1
            if t.role=="system":
                last_user=None
            if t.role=="user":
                last_user=self.tok.decode(x[t.body:t.end].tolist(),skip_special_tokens=False)
            if t.role!="assistant":
                continue
            stats["headers"]+=1
            prev=turns[idx-1].role if idx else "start"
            after=turns[idx+1].role if idx+1<len(turns) else "end"
            state=("empty" if t.finished and not t.labels else "complete" if t.finished else "cut")
            self.neighbors[source,state,prev,after]+=1
            if not t.labels:
                stats["empty" if t.finished else "cut_no_body"]+=1
                continue
            answer=self.tok.decode(x[t.body:t.end].tolist(),skip_special_tokens=False)
            lang=script(last_user)
            kind="original"
            if extra is not None:
                task,q,_,value=extra["turns"][add_idx]
                add_idx+=1
                require(last_user==q and answer==value and t.finished and t.labels==extra["labels"][task],
                        "unexpected appended answer")
                require(lang in (("zh","mixed") if extra["language"]=="zh" else ("en",)), "language drift")
                lang,kind=extra["language"],task
            size=t.end-t.body
            level="cut" if not t.finished else ("short" if size<=16 else "long")
            if level=="short":
                short+=t.labels
            first=int(x[t.body])
            self.start[source,lang,level,first]+=1
            category=shape(answer)
            copied=candidate(answer,last_user)
            request=bool(last_user and DIRECTIVE.search(last_user))
            narrow=bool(last_user and VALUE_REQUEST.search(last_user))
            literal=category in ("digits","letters","alnum")
            band=next(name for upper,name in ((17,"0000-0017"),(67,"0018-0067"),(511,"0068-0511"),
                                             (767,"0512-0767"),(1023,"0768-1023")) if t.body<=upper)
            stats["min_answer_position"]=min(stats.get("min_answer_position",t.body),t.body)
            stats["max_answer_position"]=max(stats.get("max_answer_position",t.body),t.body)
            position=self.position[source,band,level]
            position["turns"]+=1
            position["labels"]+=t.labels
            position["end_labels"]+=int(t.finished)
            position["pure"]+=int(literal)
            position["starts_digit"]+=int(answer[0:1].isdigit())
            position["intro"]+=int(category=="intro")
            if source=="base" and narrow:
                self.value_seen+=1
                n=self.value_seen
                j=n-1 if n<=24 else self.extra_rng.randrange(n)
                if j<24:
                    pos=VALUE_REQUEST.search(last_user).start()
                    sample=dict(block=b,header=t.start,position=t.body,level=level,script=lang,shape=category,
                                cue=last_user[max(0,pos-48):pos+64],answer=answer[:96])
                    if n<=24:
                        self.extra_samples.append(sample)
                    else:
                        self.extra_samples[j]=sample
            flags=("turns","first_"+first_char(answer),"shape_"+category,"in_prompt_"+copied)
            for key in ((source,lang,level,"all"),(source,"all",level,"all"),
                        (source,lang,level,"directive" if request else "unmarked"),
                        (source,lang,level,"value_request") if narrow else None,
                        (source,lang,level,kind) if extra is not None else None):
                if key is None:
                    continue
                cell=self.bins[key]
                cell.update(flags)
                cell["labels"]+=t.labels
                cell["end_labels"]+=int(t.finished)
                cell["pure"]+=int(literal)
                cell["six_digit_3tok"]+=int(category=="digits" and len(answer)==6 and size==3)
                cell["six_title_3tok"]+=int(size==3 and bool(re.fullmatch("[A-Z][a-z]{5}",answer)))
            stats["labels"]+=t.labels
            stats["body"]+=size
            stats["end_labels"]+=int(t.finished)
            stats["supervised"]+=1
            stats["partial"]+=int(not t.finished)
            stats["short_turns"]+=int(level=="short")
            if source!="val":
                if not t.finished:
                    stratum="cut"
                elif extra is not None:
                    stratum=kind
                elif copied=="extra":
                    stratum="copied_plus"
                elif literal:
                    stratum="pure"
                elif category=="intro":
                    stratum="intro"
                elif request:
                    stratum="directive"
                else:
                    stratum=level
                self.sample(stratum,source,b,t,last_user,answer,lang)
            # Sample whole packed prefixes on a fixed stride, not by response content.
            if t.finished and (stats["supervised"]%1024==1 or source=="val" and b%37==0):
                end=t.end+1
                turn_ids=x[t.start:end].tolist()
                body_ids=x[t.body:t.end].tolist()
                head_ids=x[:t.body].tolist()
                for label,ids in [("prompt",head_ids),("assistant",turn_ids),("body",body_ids)]:
                    same=self.tok.encode(self.tok.decode(ids,skip_special_tokens=False),add_special_tokens=False).ids==ids
                    stats[label+"_checks"]+=1
                    if not same:
                        stats[label+"_mismatch"]+=1
                        self.edges.append(dict(source=source,block=b,header=t.start,issue=label))
        if extra is not None:
            require(add_idx==4 and turns[0].start==shift,"incomplete unit")
        stats["short"]+=short
        return short


def append_index():
    units={}
    with (S2/"units.jsonl").open() as f:
        for i,line in enumerate(f):
            r=json.loads(line)
            b=r["block"]
            require(b%4 and b not in units and r["source_id"]==f"syn-{i:07d}", "ambiguous source")
            turns=[t for conv in r["conversations"] for t in conv]
            require(len(turns)==4 and set(t[0] for t in turns)==set(KINDS),"source tasks")
            units[b]=dict(start=r["start"],stop=r["stop"],language=r["language"],turns=turns,labels=r["labels"])
    require(len(units)==74871,"unit count")
    return units


def audit_data(tok):
    stat=Statistics(tok)
    x,y=mapping(BASE)
    X,Y=mapping(S2)
    require(x.shape==X.shape==(244142,WIDTH),"block count")
    units=append_index()
    check_replay(x[::4],y[::4])
    require(np.array_equal(x[::4],X[::4]) and np.array_equal(y[::4],Y[::4]),"changed replay")
    info=Counter(blocks=len(x),replay_blocks=len(x[::4]),replay_labels=len(x[::4])*(WIDTH-1))
    chat=(y!=IGNORE).sum(1)
    added=(Y!=IGNORE).sum(1)-chat
    chat[::4]=0
    small=np.zeros_like(chat)
    block_issues=[]
    with (S2/"blocks.csv").open() as index:
        for b,entry in zip(range(len(x)),csv.DictReader(index),strict=True):
            require(int(entry["source_block"])==b and (b in units)==bool(int(entry["appended"]))
                    and entry["role"]==("chat" if b%4 else "replay"),"block index drift")
            if not b%4:
                continue
            turns,used=parse_chat(x[b],y[b])
            require(used==int(entry["used_before"]) and chat[b]==int(entry["original_supervised"]),"index mismatch")
            info["padding_before"]+=WIDTH-used
            if not chat[b]:
                info["zero_chat_blocks"]+=1
            last=turns[-1]
            if not last.finished:
                info["unfinished_blocks"]+=1
                info["assistant_cut_tail"]+=int(last.role=="assistant" and last.labels>0)
            if last.state!="complete" or not chat[b]:
                block_issues.append(dict(block=b,last=last.role,reason=last.state,header=last.start,
                                         used=used,labels=int(chat[b]),last_labels=last.labels))
            small[b]=stat.scan("base",b,x[b],turns)
            if b in units:
                unit=units[b]
                lo,hi=unit["start"],unit["stop"]
                require(lo==used,"padding start drift")
                new_turns=check_append(x[b],y[b],X[b],Y[b],lo,hi)
                shifted=[replace(t,start=t.start+lo,body=t.body+lo,end=t.end+lo) for t in new_turns]
                text="".join(f"<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n{v}<|im_end|>\n"
                             for task,q,key,v in unit["turns"])
                require(tok.encode(text,add_special_tokens=False).ids==X[b,lo:hi].tolist(),"whole S2 tokens")
                require(stat.scan("added",b,X[b],shifted,unit,lo)==added[b],"non-short insert")
                info["inserted"]+=hi-lo
            else:
                require(np.array_equal(x[b],X[b]) and np.array_equal(y[b],Y[b]),"unlisted change")
            if b%30000==1:
                print("checked block",b,flush=True)
    info["padding_after"]=info["padding_before"]-info["inserted"]
    info["altered"]=len(units)
    vx,vy=mapping(BASE,"val")
    for b in range(len(vx)):
        ts,used=parse_chat(vx[b],vy[b])
        stat.scan("val",b,vx[b],ts)
    require(stat.totals["val"]["labels"]==int((vy!=IGNORE).sum())==1422412,"validation drift")
    truth=json.loads((S2/"construction.json").read_text())
    for src,c,s in [("base",chat,small),("new",chat+added,small+added)]:
        ref=truth[src]
        require(int(c.sum())==ref["chat"] and int(s.sum())==ref["short"] and
                int(c.sum())+info["replay_labels"]==ref["total"],"stored label totals")
    for src,counts in stat.totals.items():
        require(counts["labels"]==counts["body"]+counts["end_labels"],src+" target tally")
        for field in ("turns","labels","end_labels"):
            expected=counts["supervised" if field=="turns" else field]
            by_position=sum(c[field] for k,c in stat.position.items() if k[0]==src)
            by_language=sum(c[field] for k,c in stat.bins.items() if k[0]==src and k[1]!="all" and k[3]=="all")
            require(by_position==by_language==expected,src+" different stratified totals")
    require(not stat.edges,"sampled BPE round trip mismatch: "+str(stat.edges[:5]))
    for k in KINDS:
        require(sum(v["labels"] for key,v in stat.bins.items() if key[3]==k)==truth["extra_labels"][k],k)
    historical=json.loads((BASE/"meta.json").read_text())["train"]["supervised_tokens"]
    require(historical-truth["base"]["total"]==info["replay_blocks"]+info["assistant_cut_tail"],"meta difference")
    info["historical_overcount"]=historical-truth["base"]["total"]
    require(stat.totals["base"]["labels"]==int(chat.sum()) and
            stat.totals["added"]["labels"]==int(added.sum()),"source label drift")
    return stat,info,block_issues,chat,small,added


def export(dest,private,stat,info,block_issues,chat,small,added):
    fields=sorted({k for c in stat.bins.values() for k in c})
    shapes=[]
    for (src,lang,level,sub),c in sorted(stat.bins.items()):
        for prefix in ("first_","shape_","in_prompt_"):
            require(sum(v for k,v in c.items() if k.startswith(prefix))==c["turns"],"shape sum")
        shapes.append(dict(source=src,lang=lang,length=level,subset=sub,**{k:c[k] for k in fields}))
    write_csv(dest/"distribution.csv",shapes)
    write_csv(dest/"positions.csv",[dict(source=key[0],band=key[1],length=key[2],**cell)
                                    for key,cell in sorted(stat.position.items())])
    write_csv(dest/"neighbors.csv",[dict(source=src,state=status,previous=prev,following=after,n=n)
                                    for (src,status,prev,after),n in sorted(stat.neighbors.items())])
    write_csv(dest/"value_sample_index.csv",[{k:v for k,v in r.items() if k not in ("cue","answer")}
                                              for r in stat.extra_samples])
    write_csv(private/"value_sample_text.csv",stat.extra_samples)
    write_csv(dest/"turns.csv",[dict(source=k[0],role=k[1],state=k[2],n=n) for k,n in sorted(stat.states.items())])
    write_csv(dest/"block_edges.csv",block_issues)
    write_csv(dest/"first_ids.csv",[dict(source=k[0],lang=k[1],length=k[2],first_label=k[3],count=v)
                                    for k,v in sorted(stat.start.items())])
    overview=dict(blocks=dict(info),sources=stat.totals,prefix_issues=stat.edges)
    for key,stats in stat.totals.items():
        require(stats["headers"]==stats["supervised"]+stats["empty"]+stats["cut_no_body"],"header total")
        require(sum(n for (src,_,_,_),n in stat.start.items() if src==key)==stats["supervised"],"first total")
    print(json.dumps(overview,ensure_ascii=False)[:1500],flush=True)
    with (dest/"totals.json").open("x") as f:
        json.dump(overview,f,sort_keys=True,indent=2)
        f.write("\n")
    selected=[]
    coords=[]
    for key,record in sorted(stat.samples.items()):
        row=dict(slot=key[2],population=stat.eligible[key[:2]],**record)
        selected.append(row)
        coords.append({k:v for k,v in row.items() if k not in ("answer","query")})
    write_csv(dest/"sample_index.csv",coords)
    # Local review only. Never copy training text into an evidence directory.
    write_csv(private/"sample_text.csv",selected)
    for name,col in [("chat",chat),("small",small),("added",added)]:
        with (private/f"{name}.npy").open("xb") as f:
            np.save(f,col,allow_pickle=False)


def main(work):
    verify_files()
    dest=work/"summary"
    private=work/"local"
    dest.mkdir(parents=True)
    private.mkdir(mode=0o700)
    tok=Tokenizer.from_file(str(TOKENIZER))
    write_csv(dest/"prompts.csv",prompt_audit(tok))
    print("d4 prefixes verified",flush=True)
    export(dest,private,*audit_data(tok))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    main(parser.parse_args().work)
