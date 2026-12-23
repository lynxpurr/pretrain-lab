"""Sensitivity of effective SFT exposure to rebuilding the packed files."""
import hashlib
from pathlib import Path

import numpy as np

BLOCK = 1024


def pairs(recipe):
    folder = Path(f"data/sft-mix-{recipe}")
    x = np.memmap(folder/"train.bin",dtype=np.uint16,mode="r")
    y = np.memmap(folder/"train.labels.bin",dtype=np.int16,mode="r")
    # Headers verified against the released BPE. Look for an adjacent user and
    # completed assistant response. Include content irrespective of earlier history.
    p = np.flatnonzero(x==1)
    assert np.all((p//BLOCK)%4!=0)
    ends = np.flatnonzero(x==2)
    a = np.flatnonzero((x[p[:-1]+1]==23062)&(x[p[1:]+1]==949))+1
    u = p[a-1]
    e = ends[np.minimum(np.searchsorted(ends,p[a]),len(ends)-1)]
    ok = (e>p[a])&(e//BLOCK==u//BLOCK)&(y[e-1]==2)
    u,e = u[ok],e[ok]
    assert np.all(e>u)
    rng = np.random.default_rng(42)
    starts = np.concatenate([rng.integers(0,len(x)-BLOCK-1,size=8) for _ in range(3815*8)])
    ratio = np.mean([y[o:o+BLOCK]!=-100 for o in starts[:8]])
    print(recipe,"first supervised",f"{ratio:.2%}")
    offs = np.sort(starts)
    # The entire user turn and all labels through assistant im_end in a single
    # window. The terminal im_end is a target at input position e-1.
    inside = offs.searchsorted(u,side="right")>offs.searchsorted(e-BLOCK)
    seen,all_pairs = set(),set()
    for start,last,touched in zip(u,e,inside):
        key = hashlib.blake2b(x[start:last+1],digest_size=16).digest()
        all_pairs.add(key)
        if touched:
            seen.add(key)
    print(recipe,len(x),"positions",len(u),"pairs",len(all_pairs),"distinct",
          len(seen),"fully sampled",flush=True)
    return all_pairs,seen


if __name__=="__main__":
    base,exposed = pairs("v2e")
    for version in ["v2h","v2i","v2j","v2k"]:
        pool,sampled = pairs(version)
        common = base & pool
        a,b = exposed&common,sampled&common
        print("vs v2e",version,"common",len(common),"retained",round(len(common)/len(base),5),
              "both",len(a&b),"only_v2e",len(a-b),"only_variant",len(b-a),
              "neither",len(common)-len(a|b),"changed_share",round(len(a^b)/len(common),5),flush=True)
        del pool,sampled,common,a,b
