"""S2 whole-block construction: extend only unlabelled, trailing padding after complete turns."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import random
import re
import shutil
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_sft import conversation_segments, sha256_file
from short_cases import TRAIN_DOMAINS, TASKS, read_rows
from short_audit import legacy

BASE = Path("data/sft-mix-v2e")
TOKENIZER = Path("data/tokenizer-32k/tokenizer.json")
N, WIDTH = 244142, 1024
SEED = 2471021
DOMAINS = [
    ("墨盒", "赤橙 绛紫 墨绿 湖蓝 银灰 月白 砂金 深棕", "ink", "Ruby Amber Pearl Teal Indigo Copper Aqua Onyx"),
    ("机甲", "疾电 迅影 追光 飞轮 破晓 银翼 寒冰 流火", "bot", "Aero Flux Gamma Nova Vega Pixel Axel Titan"),
    ("柜门", "东角 西角 南侧 北侧 左列 右列 后排 前排", "locker", "East West North South Upper Lower Middle Top"),
    ("工位", "打磨 抛光 上漆 切割 雕花 清洗 封装 装配", "bench", "Polish Weld Pack Clean Drill Paint Cut Sort"),
    ("砖样", "云纹 直纹 方格 波纹 细纹 圆点 碎花 星点", "tile", "Dots Stripes Grid Waves Lines Squares Curves Moons"),
    ("货箱", "坚果 咖啡 可可 燕麦 豆粉 白糖 蜂蜜 黑茶", "crate", "Coffee Honey Oats Sugar Cocoa Salt Rice Corn"),
]
TOPIC = [
    ("原样写出{d}批号 {v}，不要解释。","复写这段{d}标记：{v}。只输出标记。","抄录{d}上的 {v}，不要其他内容。","只回复{d}序列号 {v}。"),
    ("Copy the {d} serial {v} verbatim. No other words.","Repeat just this {d} token: {v}.",
     "Send back {v}, the {d} reference. No explanation.","Only reproduce the {d} mark {v}."),
]
WORDS = [
    ("只回代号","仅写对应值","只给结果","不要附加文字","仅输出代号","不用解释"),
    ("Value only","No extra words","Only its code","Just the value","No explanation","Code alone"),
]


def short_stats(y):
    active=(y!=-100).reshape(-1,WIDTH)
    total=int(active.sum())
    active[::4]=False
    chat=active.sum(1)
    flag=active.ravel()
    start=np.flatnonzero(flag & ~np.roll(flag,1))
    last=np.flatnonzero(flag & ~np.roll(flag,-1))
    assert np.all(last>=start)
    keep=(last-start>=1)&(last-start<=16)&(y.ravel()[last]==2)
    per=np.bincount(start[keep]//WIDTH,weights=(last-start+1)[keep],minlength=len(y)).astype(np.int64)
    return dict(total=total,chat=int(chat.sum()),short=int(per.sum()),ratio=float(per.sum()/chat.sum())),chat,per


def protected_values(folder):
    tokens=set()
    def add(text):
        tokens.update(re.findall("[A-Za-z0-9]{3,}",text))
    for path in sorted((folder/"cases").glob("*.jsonl")):
        for case in read_rows(path):
            add(str(case.get("expected","")))
            for m in case["messages"]:
                add(m["content"])
    for _,_,s in legacy():
        add(s)
    return {v.upper() for v in tokens}


def make_unit(rng,blocked,serial):
    domain=rng.randrange(len(DOMAINS))
    english=serial%2
    d,bank=DOMAINS[domain][english*2:english*2+2]
    x,y,z=rng.sample(bank.split(),3)
    # Same combination of styles in all roles, so length does not identify the target.
    style=rng.randrange(10)
    width=[4,4,5,6,7,4,6,8,9,10][style]
    values=[]
    while len(values)<5:
        v="".join(rng.choice("0123456789" if style<5 or j%2 else "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
                  for j in range(width))
        if v not in values and v not in blocked:
            values.append(v)
    literal,old,held,third,new=values
    initial={x:old,y:held,z:third}
    first=rng.choice(TOPIC[english]).format(d=d,v=literal)
    table=list(initial.items())
    rng.shuffle(table)
    sep=rng.choice(["=", ":", " → "])
    text=(", " if english else "，").join(k+sep+v for k,v in table)
    def ask(k):
        directive=rng.choice(WORDS[english])
        if english:
            return rng.choice([f"Code for {k}? {directive}.",f"{k}? {directive}.",f"Read {k}. {directive}."])
        return rng.choice([f"{k}对应什么？{directive}。",f"查{k}。{directive}。",f"{k}的代号？{directive}。"])
    header=f"{d} log: {text}. " if english else f"{d}对照单：{text}。"
    update=(rng.choice([f"Set {x} to {new}. ",f"{x} is now {new}. ",f"Revise {x} to {new}. "])
            if english else rng.choice([f"{x}换成{new}。",f"更新{x}为{new}。",f"把{x}改记为{new}。"]))
    tail=[("changed",x),("unchanged",y)]
    rng.shuffle(tail)
    direct=[("copy",first,"",literal)]
    turns=[("lookup",header+ask(z),z,third)]
    for i,(role,k) in enumerate(tail):
        turns.append((role,(update if i==0 else "")+ask(k),k,new if k==x else held))
    blocks=[direct,turns]
    rng.shuffle(blocks)
    return dict(source_id=f"syn-{serial:07d}",domain=TRAIN_DOMAINS[domain],
                language="en" if english else "zh",literal=literal,initial=initial,
                change={x:new},conversations=blocks)


def validate_unit(unit):
    assert sorted(len(c) for c in unit["conversations"])==[1,3]
    initial,change=unit["initial"],unit["change"]
    assert len(set([unit["literal"], *initial.values(), *change.values()]))==5
    assert len(initial)==3 and len(change)==1 and change.keys()<=initial.keys()
    seen=set()
    for conv in unit["conversations"]:
        state=dict(initial)
        for i,(role,q,key,value) in enumerate(conv):
            assert role not in seen and key in q and 1<=len(value)<=16
            seen.add(role)
            if len(conv)==1:
                assert role=="copy" and unit["literal"]==value and value in q
            else:
                if i==0:
                    assert role=="lookup"
                    for k,v in state.items():
                        assert re.search(re.escape(k)+r"(?:=|:| → )"+re.escape(v),q)
                else:
                    if i==1:
                        k,v=next(iter(change.items()))
                        assert k in q and v in q
                        state.update(change)
                    assert role==("changed" if key in change else "unchanged")
                assert value==state[key]
    assert seen==set(TASKS)


def encode(unit,tok,heads,end_ids):
    validate_unit(unit)
    messages=[]
    roles=[]
    for conv in unit["conversations"]:
        for role,user,_,value in conv:
            roles.append(role)
            messages.extend([dict(role="user",content=user),dict(role="assistant",content=value)])
    ids,mask,n=conversation_segments(tok,messages,heads,end_ids)
    assert n==4
    seq=np.asarray(ids,dtype=np.uint16)
    lab=np.full(len(ids),-100,np.int16)
    lab[:-1]=np.where(mask[:-1],seq[1:].astype(np.int16),-100)
    assert (seq==1).sum()==8 and (seq==2).sum()==8 and seq.max()<32000
    a=lab!=-100
    starts=np.flatnonzero(a&~np.roll(a,1))
    stops=np.flatnonzero(a&~np.roll(a,-1))
    assert len(starts)==len(stops)==4 and np.all(lab[stops]==2)
    assert np.all((stops-starts>=1)&(stops-starts<=16))
    return seq,lab,dict(zip(roles,(stops-starts+1).tolist()))


def mapping(root,split="train",mode="r"):
    return [np.memmap(root/(split+suffix),dtype=dtype,mode=mode).reshape(-1,WIDTH)
            for suffix,dtype in [(".bin",np.uint16),(".labels.bin",np.int16)]]


def index_blocks(x,y,tok):
    # Do not touch historical extras, the tool tail, replay blocks, or incomplete turns.
    end=WIDTH-np.argmax(x[:,::-1]!=0,axis=1)
    j=np.arange(len(x))
    usable=(j%4!=0)&(j>=550)&(j<237400)&(end<=WIDTH-100)
    usable &= (x[j,end-2]==2)&(x[j,end-1]==201)
    vocab=[tok.decode([i]) for i in range(tok.get_vocab_size())]
    han=np.array([bool(re.search("[一-鿿]",s)) for s in vocab])
    latin=np.array([bool(re.search("[a-zA-Z]",s)) for s in vocab])
    math=np.array([bool(re.search("=|times|frac|计算|等于|×",s)) for s in vocab])
    labels=(y!=-100).sum(1)
    groups=defaultdict(list)
    for b in range(0,len(x),2048):
        ix=np.flatnonzero(usable[b:b+2048])+b
        part=x[ix]
        zh=han[part].sum(1)>latin[part].sum(1)
        formulas=math[part].any(1)
        for i,c,m in zip(ix,zh,formulas):
            key=("zh" if c else "other")+("-math" if m else "-general")+f"-{end[i]//128}"
            groups[key].append(int(i))
    rng=np.random.default_rng(SEED)
    order=[]
    for key,ids in sorted(groups.items()):
        rng.shuffle(ids)
        order += [((k+rng.random())/len(ids),i,key) for k,i in enumerate(ids)]
    return sorted(order),end,labels


def main(folder,dest,smoke):
    tok=Tokenizer.from_file(str(TOKENIZER))
    heads={role:tok.encode(f"<|im_start|>{role}\n").ids for role in ("user","assistant")}
    end_ids=tok.encode("<|im_end|>\n").ids
    x,y=mapping(BASE)
    assert len(x)==N and x.max()<32000
    base,_,_=short_stats(y)
    assert (base["short"],base["chat"])==(854276,127474702)
    blocked=protected_values(folder)
    order,end,labels=index_blocks(x,y,tok)
    dest.mkdir(parents=True,exist_ok=False)
    if smoke:
        # Keep each replay block with its 3 adjacent dialogue blocks, evenly
        # spaced throughout the file. Preserve their original file coordinates.
        positions=(np.linspace(0,N//4-1,256,dtype=np.int64)[:,None]*4 + np.arange(4)).ravel()
        index={int(i):k for k,i in enumerate(positions)}
        order=[r for r in order if r[1] in index]
        for a,suffix in ((x,"train.bin"),(y,"train.labels.bin")):
            a[positions].tofile(dest/suffix)
        base,_,_=short_stats(y[positions])
    else:
        positions=range(N)
        for name in ("train.bin","train.labels.bin","val.bin","val.labels.bin"):
            shutil.copyfile(BASE/name,dest/name)
    X,Y=mapping(dest,mode="r+")
    need=round((.02*base["chat"]-base["short"])/.98)
    print("base",base,"required extra labels",need,"pool",len(order),flush=True)
    counts=Counter()
    langs=Counter()
    used=set()
    by_stratum=Counter()
    blocked_prompts=set()
    rng=random.Random(SEED)
    added=tried=0
    with (dest/"units.jsonl").open("x") as units:
        for _,i,key in order:
            if added>=need:
                break
            length=int(end[i])
            # Fit shorter and longer units without selecting on the requested answer.
            for _ in range(2):
                tried+=1
                unit=make_unit(rng,blocked,len(used))
                seq,lab,per=encode(unit,tok,heads,end_ids)
                first=next(t[1] for c in unit["conversations"] for t in c if t[0]=="copy")
                if length+len(seq)<=WIDTH and first not in blocked_prompts:
                    break
            else:
                continue
            blocked_prompts.add(first)
            assert (x[i,length:]==0).all() and (y[i,length-1:]==-100).all()
            assert i%4!=0 and i not in used
            used.add(i)
            assert not np.any(seq==0)
            out_i=index[i] if smoke else i
            X[out_i,length:length+len(seq)]=seq
            Y[out_i,length:length+len(seq)]=lab
            unit.update(block=i,start=length,stop=length+len(seq),stratum=key,labels=per)
            units.write(json.dumps(unit,ensure_ascii=False,separators=(",",":"))+"\n")
            counts.update(per)
            by_stratum[key]+=1
            langs[unit["language"]]+=1
            added+=sum(per.values())
            if len(used)%10000==0:
                print("units",len(used),"labels",added,flush=True)
    X.flush()
    Y.flush()
    with (dest/"blocks.csv").open("x",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["source_block","role","used_before","original_supervised","pool_stratum","appended"])
        pool={i:k for _,i,k in order}
        for i in positions:
            w.writerow([i,"chat" if i%4 else "replay",int(end[i]),labels[i],pool.get(i,""),int(i in used)])
    new,_,_=short_stats(Y)
    assert new["chat"]-base["chat"]==new["short"]-base["short"]==added
    report=dict(seed=SEED,base=base,new=new,pool=len(order),altered=len(used),attempts=tried,removed=0,
                extra_labels=counts,language=langs,stratum=by_stratum,smoke=smoke,
                short_delta=added,chat_fraction_delta=added/base["chat"])
    (dest/"construction.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report),flush=True)
    assert .019<=new["ratio"]<=.021 and added/base["chat"]<=.02
    assert all(.225 <= counts[k]/added <=.275 for k in TASKS)
    if not smoke:
        meta=json.loads((BASE/"meta.json").read_text())
        t=meta["train"]
        t["conversations"]+=len(used)*2
        t["supervised_tokens"]=new["total"]
        t["supervised_ratio"]=new["total"]/t["tokens"]
        meta["s2"]=report
        meta["source"]=str(BASE)
        meta["historical_v2_changes"]=meta.pop("v2_changes")
        meta.pop("mask_verify",None)
        for key in ("sample_checks","created","elapsed_s","extra_dir"):
            meta.pop(key,None)
        (dest/"meta.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n")
    with (dest/"SHA256SUMS").open("x") as f:
        for path in sorted(dest.iterdir()):
            if path.name!="SHA256SUMS":
                f.write(sha256_file(path)+"  "+path.name+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("dest",type=Path)
    p.add_argument("--smoke",action="store_true")
    args=p.parse_args()
    main(args.folder,args.dest,args.smoke)
