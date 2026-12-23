"""Exposure only. Same binary and total input reads. No optimization or weight changes."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from shift import BLOCK


def analyze():
    root=Path("data/sft-mix-v2e")
    x=np.memmap(root/"train.bin",mode="r",dtype=np.uint16)
    y=np.memmap(root/"train.labels.bin",mode="r",dtype=np.int16)
    blocks=len(x)//BLOCK
    n=3815*8*8
    # Completed user -> assistant subturns within one packed block, including
    # their final training label, independent of earlier dialogue history.
    p=np.flatnonzero(x==1)
    q=np.flatnonzero(x==2)
    a=np.flatnonzero((x[p[:-1]+1]==23062)&(x[p[1:]+1]==949))+1
    u=p[a-1]
    e=q[np.minimum(q.searchsorted(p[a]),len(q)-1)]
    valid=(e>p[a])&(e//BLOCK==u//BLOCK)&(y[e-1]==2)
    u,e=u[valid],e[valid]
    assert np.all(u<e)
    active=(y!=-100).reshape(-1,BLOCK)
    active[::4]=False
    cumulative=np.zeros(len(x)+1,dtype=np.int32)
    np.cumsum(active.ravel(),dtype=np.int32,out=cumulative[1:])
    print("dialogue labels in file",cumulative[-1],"completed user->assistant occurrences",len(u))
    for method in ("offset","aligned_replacement","aligned_permutation"):
        rng=np.random.default_rng(42)
        if method=="offset":
            starts=np.concatenate([rng.integers(0,len(x)-BLOCK-1,size=8) for _ in range(n//8)])
        elif method=="aligned_replacement":
            starts=rng.integers(0,blocks,size=n)*BLOCK
        else:
            starts=np.concatenate([rng.permutation(blocks),rng.permutation(blocks)[:n-blocks]])*BLOCK
        starts.sort()
        stops=starts+BLOCK
        left=np.maximum(starts,np.r_[0,stops[:-1]])
        unique_positions=(stops-left).sum()
        assistant_labels=(cumulative[stops]-cumulative[starts]).sum()
        distinct_labels=(cumulative[stops]-cumulative[left]).sum()
        covered=(starts.searchsorted(u,side="right")>starts.searchsorted(e-BLOCK)).sum()
        print(method,"input",len(starts)*BLOCK,"distinct_positions",unique_positions,
              "assistant_labels_read",assistant_labels,"distinct_labels",distinct_labels,
              "pair_occurrences_read_in_full",covered,
              "occurrence_coverage",f"{covered/len(u):.2%}",flush=True)


if __name__=="__main__":
    analyze()
