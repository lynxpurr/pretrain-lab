"""Sampler experiment input and checkpoint gates, independent of exit status."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import GPT, GPTConfig
from sft import SFTPairedData

DATA = Path("data/sft-mix-v2e")
MODE = dict(A="offset", B="block", C="shuffle")
EXPECTED = dict(A=452627, B=514961, C=816134)
STEPS, BS, ACCUM, WIDTH = 3815, 8, 8, 1024


def draw(name):
    data = SFTPairedData(DATA,WIDTH,42,MODE[name])
    starts = np.concatenate([data.offsets(BS) for _ in range(STEPS*ACCUM)])
    return data,starts


def check_inputs():
    data = SFTPairedData(DATA,WIDTH,42)
    assert data.n_blocks==244142
    for part in ("train","val"):
        x = np.memmap(DATA/f"{part}.bin", dtype=np.uint16, mode="r")
        y = np.memmap(DATA/f"{part}.labels.bin", dtype=np.int16, mode="r")
        assert len(x)==len(y) and len(x)%WIDTH==0 and x.max()<32000
        assert np.all(y[WIDTH-1::WIDTH]==-100)
        for start in range(0,len(y)-1,1<<20):
            end = min(start+(1<<20),len(y)-1)
            lab = y[start:end]
            assert np.all((lab==-100)|(lab==x[start+1:end+1]))
        print(part,len(x),"max",x.max(),"supervised",(y!=-100).sum())
    x,y = data.x,data.y
    p = np.flatnonzero(x==1)
    q = np.flatnonzero(x==2)
    a = np.flatnonzero((x[p[:-1]+1]==23062)&(x[p[1:]+1]==949))+1
    start = p[a-1]
    stop = q[np.minimum(q.searchsorted(p[a]),len(q)-1)]
    ok = (stop>p[a]) & (stop//WIDTH==start//WIDTH) & (y[stop-1]==2)
    start,stop = start[ok],stop[ok]
    assert len(start)==816134
    for name in MODE:
        data,offs = draw(name)
        rng = np.random.default_rng(42)
        if name=="A":
            expected=rng.integers(0,len(x)-WIDTH-1,size=len(offs))
        elif name=="B":
            expected=rng.integers(0,data.n_blocks,size=len(offs))*WIDTH
        else:
            expected=np.concatenate([rng.permutation(data.n_blocks),rng.permutation(data.n_blocks)[:18]])*WIDTH
        assert np.array_equal(offs,expected)
        print(name,MODE[name],"first supervision",f"{np.mean([y[i:i+WIDTH]!=-100 for i in offs[:BS]]):.2%}")
        offs.sort()
        n = (offs.searchsorted(start,side="right")>offs.searchsorted(stop-WIDTH)).sum()
        print(name,"complete",n,"/",len(start),"distinct input positions",WIDTH+np.minimum(WIDTH,np.diff(offs)).sum())
        assert n==EXPECTED[name]


def check_checkpoint(name, folder):
    ck=torch.load(folder/name/"last.pt", map_location="cpu", weights_only=True, mmap=True)
    if ck["step"]!=STEPS or ck["tokens_seen"]!=STEPS*BS*ACCUM*WIDTH:
        raise ValueError("partial training checkpoint")
    if ck["recipe"]["sampler"]!=MODE[name] or ck["recipe"]["total_steps"]!=STEPS:
        raise ValueError("different sampler or schedule")
    state = ck["sampler_state"]
    data,_ = draw(name)
    expected = data.state_dict()
    for k,value in expected.items():
        if not (torch.equal(state[k],value) if k=="order" else state[k]==value):
            raise ValueError("unexpected sampler state: "+k)
    model = GPT(GPTConfig(**ck["config"]))
    model.load_state_dict(ck["model"])
    torch.set_num_threads(2)
    if model.num_params()!=137847552 or not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("invalid weights")
    marker = (folder/"logs"/f"{name}.exit").read_text()
    if not marker.startswith("EXIT:0 step=3815 ") or "stop=completed" not in marker:
        raise ValueError("missing successful completion marker")
    log = (folder/"logs"/f"{name}.txt").read_text()
    peak = max(map(float,re.findall(r"peak ([0-9.]+) GB",log)))
    if peak>14:
        raise ValueError("peak memory above 14 GiB")
    print(name, marker.strip(), "peak_gib",peak,"sampler + weights OK")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=["inputs","B","C"])
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    if args.mode=="inputs":
        check_inputs()
    else:
        check_checkpoint(args.mode,args.folder)
