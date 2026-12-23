"""Replay actual label reads. Count clipping at both edges of SFT windows without model calls."""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sft_supervision import BASE, S2, TRACES, WIDTH, mapping, read_csv, write_csv
from sft_turns import HEADS, END, IGNORE, require


def overlap(starts,width,first,last,user):
    """Count multiplicity for each inclusive run. All windows have at least the run length."""
    require(len(first)==len(last)==len(user) and np.all((0<=first)&(first<=last)&(last-first<width)),
            "invalid run")
    a=np.sort(np.asarray(starts,dtype=np.int64))
    sums=np.concatenate(([0],a.cumsum()))
    # Full windows have last-width < start <= first. A partial run can lose only one edge.
    r0,r1,l0,l1=[a.searchsorted(p,side="right") for p in (first-width,last-width,first,last)]
    left=l1-l0
    right=r1-r0
    full=l0-r1
    prefix=(last+1)*left-(sums[l1]-sums[l0])
    suffix=(width-first)*right+(sums[r1]-sums[r0])
    num_first=l0-r0
    num_last=l1-r1
    with_prompt=np.maximum(0,a.searchsorted(user,side="right")-r1)
    require(np.all((with_prompt<=full)&(prefix>=0)&(suffix>=0)), "bad coverage tally")
    return dict(read=full*(last+1-first)+prefix+suffix, full=full, prompt_and_full=with_prompt,
                first=num_first,last=num_last, left_cut=left,right_cut=right,
                left_labels=prefix,right_labels=suffix)


def runs(x,y):
    """Derive assistant runs from actual stored labels independently of the structural parser."""
    active=(y!=IGNORE)
    active[::4]=False
    require(not active[:,-1].any(),"cross-block labels")
    flag=active.ravel()
    first=np.flatnonzero(flag & ~np.roll(flag,1))
    last=np.flatnonzero(flag & ~np.roll(flag,-1))
    require(np.all(first//WIDTH==last//WIDTH) and np.all(first%WIDTH>=3),"bad run geometry")
    xx=x.ravel()
    for j,v in enumerate(HEADS["assistant"]):
        require(np.all(xx[first-3+j]==v),"label does not start at assistant header")
    headers=np.flatnonzero(xx==1)
    headers=headers[headers+2<len(xx)]
    users=headers[(xx[headers+1]==HEADS["user"][1])&(xx[headers+2]==HEADS["user"][2])]
    k=users.searchsorted(first)-1
    q=users[k]
    q[(q//WIDTH!=first//WIDTH)|(k<0)]=-1
    return first,last,q,y.ravel()[last]==END


def draw(data,seed,mode):
    from sft import SFTPairedData
    import hashlib
    sampler=SFTPairedData(data,WIDTH,seed,mode)
    starts=np.concatenate([sampler.offsets(8) for _ in range(3815*8)])
    rng=np.random.default_rng(seed)
    if mode=="offset":
        expected=rng.integers(0,len(sampler.x)-WIDTH-1,size=len(starts))
    else:
        expected=np.r_[rng.permutation(sampler.n_blocks),rng.permutation(sampler.n_blocks)[:18]]*WIDTH
    require(np.array_equal(starts,expected),"wrong sampler replay")
    check=SFTPairedData(data,WIDTH,seed,mode)
    xb,yb=check.batch(8,"cpu")
    take=starts[:8,None]+np.arange(WIDTH)
    require(np.array_equal(xb.numpy(),sampler.x[take]) and np.array_equal(yb.numpy(),sampler.y[take]),
            "reader introduced a second shift")
    token_index=starts if mode=="offset" else starts//WIDTH
    return starts,hashlib.sha256(token_index.astype("<i8").tobytes()).hexdigest()


def analyze(work,dest):
    src=work/"local"
    chat,small,added=[np.load(src/f"{s}.npy",allow_pickle=False) for s in ("chat","small","added")]
    frozen={(a["arm"],int(a["seed"])):a for a in read_csv(TRACES)}
    records=[]
    for root,arm in [(BASE,"S0"),(S2,"S2")]:
        x,y=mapping(root)
        first,last,q,closed=runs(x,y)
        short=closed & (last-first<=16) & (last>first)
        bins=first//WIDTH
        labels=last-first+1
        per_chat=np.bincount(bins,weights=labels,minlength=len(x)).astype(np.int64)
        per_short=np.bincount(bins[short],weights=labels[short],minlength=len(x)).astype(np.int64)
        require(np.array_equal(per_chat,chat+(added if arm=="S2" else 0)),"different structural counts")
        require(np.array_equal(per_short,small+(added if arm=="S2" else 0)),"different short counts")
        extra=np.zeros(len(first),dtype=bool)
        if arm=="S2":
            _,old=mapping(BASE)
            extra=old.ravel()[first]==IGNORE
            require(extra.sum()==299484 and np.all(short[extra]),"added turn drift")
        modes=[("shuffle",seed) for seed in (42,43,44)]
        if arm=="S0":
            modes.insert(0,("offset",42))
        for mode,seed in modes:
            offsets,sha=draw(root,seed,mode)
            a=overlap(offsets,WIDTH,first,last,q)
            weight=""
            if mode=="offset":
                require(a["left_cut"].sum()==123680 and a["left_labels"].sum()==18056937 and
                        a["read"].sum()==127406167,"historical A replay mismatch")
            else:
                block=(offsets//WIDTH).reshape(-1,8)
                total=np.where(np.arange(len(x))%4==0,WIDTH-1,per_chat)[block].sum(1)
                require(total.min()>0 and not a["left_cut"].any() and not a["right_cut"].any(),
                        "shuffled windows should never cut label runs")
                weight=float(np.mean(per_short[block].sum(1)/total))
                ref=frozen[arm,seed]
                require(int(ref["chat_read"])==a["read"].sum() and
                        int(ref["short_read"])==a["read"][short].sum() and
                        sha==ref["permutation_sha256"] and abs(weight-float(ref["short_micro_weight"]))<1e-12,
                        "exposure or trajectory mismatch")
            name="A" if mode=="offset" else arm
            subsets=[("chat",np.ones(len(first),dtype=bool)),("short",short),("stored_cut",~closed)]
            if arm=="S2":
                subsets.extend((("original",~extra),("added",extra)))
            for subset,ix in subsets:
                totals={k:int(v[ix].sum()) for k,v in a.items()}
                records.append(dict(arm=name,seed=seed,mode=mode,subset=subset,
                        windows=len(offsets),misaligned=int((offsets%WIDTH!=0).sum()),
                        stored_runs=int(ix.sum()),no_user=int((ix&(q<0)).sum()),**totals,
                        end_labels=int(a["last"][ix&closed].sum()),
                        distinct_full=int((a["full"][ix&closed]>0).sum()),
                        distinct_with_user=int((a["prompt_and_full"][ix&closed]>0).sum()),
                        short_micro_weight=weight if subset=="short" else "",order_sha256=sha))
            print(name,seed,"read",a["read"].sum(),"first",a["first"].sum(),
                  "end",a["last"][closed].sum(),"prefix",a["left_labels"].sum(),flush=True)
    write_csv(dest/"exposure.csv",records)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    args=p.parse_args()
    analyze(args.work,args.work/"summary")
