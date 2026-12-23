"""Recheck every overlap hit and replay each pre-training run from its metadata."""
import csv
import json
from pathlib import Path
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
DIRS = {"3B":"main140m","30B":"zhenlm-140m-30b"}


def read(path):
    return json.loads(path.read_text())


def replay(train):
    base = Path("out") / DIRS[train]
    run = read(base/"run_meta.json")
    args = run["args"]
    ck = torch.load(base/"last.pt",map_location="cpu",weights_only=True,mmap=True)
    assert not run["resumed_from"] and ck["step"] == run["total_steps"]
    root = Path(args["data_dir"])
    parts = read(root/"meta.json")["shards"]
    sizes = [p["tokens"] for p in parts]
    starts = np.cumsum([0]+sizes[:-1]).tolist()
    rng = np.random.default_rng(args["seed"])
    bs, width = args["batch_size"], args["block_size"]
    probs = np.asarray(sizes,dtype=np.float64)/sum(sizes)
    offsets = np.empty(ck["step"]*args["grad_accum"]*bs, np.int64)
    n = 0
    for _ in range(ck["step"]*args["grad_accum"]):
        for k in rng.choice(len(sizes),size=bs,p=probs):
            offsets[n] = starts[k]+rng.integers(0,sizes[k]-width-2)
            n += 1
    assert ck["data_rng"] == rng.bit_generator.state and n*width == ck["tokens_seen"]
    offsets.sort()
    print(train, "RNG matched, reads", n*width, "distinct positions",width+np.minimum(np.diff(offsets),width).sum(),flush=True)
    shards = {p["name"]: (np.memmap(root/p["name"],dtype=np.uint16,mode="r"),s)
              for p,s in zip(parts,starts)}
    with (HERE/"matches.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["train"] == train]
    for val, path in DIRS.items():
        arr = np.fromfile(Path(read(Path("out")/path/"run_meta.json")["data_dir"])/"val.bin",dtype=np.uint16)
        eligible = np.all(arr.reshape(-1,64)!=0, axis=1)
        positions, hits = [], []
        for r in rows:
            if r["val"] != val:
                continue
            v,t = int(r["val_offset"]),int(r["first_offset"])
            data,shift = shards[r["shard"]]
            assert v%64==0 and eligible[v//64] and np.array_equal(arr[v:v+64],data[t:t+64])
            positions.append(v)
            hits.append(t+shift)
        assert len(set(positions))==len(hits)
        # Does at least one window contain this entire first occurrence?
        h = np.asarray(hits)
        covered = (offsets.searchsorted(h,side="right") >
                   offsets.searchsorted(h+64-width,side="left"))
        print(f"train={train} val={val} eligible={eligible.sum()} matches={len(h)} "
              f"matched_fraction={len(h)/eligible.sum():.3%} "
              f"sampled_first_match={covered.sum()} lower_bound={covered.sum()/eligible.sum():.3%}",flush=True)


if __name__ == "__main__":
    for name in DIRS:
        replay(name)
