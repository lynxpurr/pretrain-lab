"""Score local checkpoints with the same fixed windows, without training. Run from repo root."""
import csv
import math
import re
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from tokenizers import Tokenizer

sys.path.insert(0, str(Path("tools").resolve()))
from model import GPT, GPTConfig

HERE = Path(__file__).resolve().parent
MODELS = {"base3": "main140m", "sft3": "hf-sft-v2e",
          "base30": "zhenlm-140m-30b", "sft30": "hf-release-v2e-30b"}
VAL = {"3B": "shards", "30B": "shards-zhenlm-140m-30b-v2", "sft": "sft-mix-v2e"}
WIDTH = 1024


def load(name):
    ck = torch.load(Path("out") / MODELS[name] / "last.pt", mmap=True, map_location="cpu", weights_only=True)
    model = GPT(GPTConfig(**ck["config"]))
    model.load_state_dict(ck["model"])
    return model.eval().cuda()


def dataset(name, tok):
    root = Path("data") / VAL[name]
    tokens = np.fromfile(root / "val.bin", dtype=np.uint16)
    n = len(tokens)
    if name == "sft":
        labels = np.fromfile(root / "val.labels.bin", dtype=np.int16)
        active = labels != -100
        # A label run includes the im_end target for each completed response.
        starts = np.flatnonzero(active & ~np.roll(active, 1))
        ends = np.flatnonzero(active & ~np.roll(active, -1))
        first = np.zeros(n, bool)
        first[starts] = True
        assert np.all(tokens[starts] == 201)
        complete = labels[ends] == 2
        length = np.repeat(ends - starts, ends - starts + 1)
        ok = np.repeat(complete, ends - starts + 1)
        short = np.zeros(n, bool)
        long = np.zeros(n, bool)
        short[active] = ok & (length <= 16)
        long[active] = ok & (length > 128)
        masks = {"all": active, "first": first, "stop": labels == 2,
                 "body_le16": short, "body_gt128": long}
    else:
        labels = tokens[1:]
        # Fixed anchors in target coordinates. Keep all 1024-token windows, then
        # apply the analysis masks, never dropping context during the forward pass.
        chunks = tokens.reshape(-1, 64)
        eligible = (chunks != 0).all(axis=1)
        hits = {train: np.zeros(len(chunks), bool) for train in ("3B","30B")}
        with (HERE / "matches.csv").open() as stream:
            for row in csv.DictReader(stream):
                if row["val"] == name:
                    hits[row["train"]][int(row["val_offset"])//64] = True
        assert all(not (a & ~eligible).any() for a in hits.values())
        other = "3B" if name == "30B" else "30B"
        unmatched = eligible & ~(hits["3B"] | hits["30B"])
        masks = {"eligible": eligible, "matched_self": hits[name],
                 "matched_other": hits[other], "neither": unmatched}
        # Heuristics only, not corpus source IDs.
        zh = np.zeros(len(chunks), bool)
        en = zh.copy()
        for i in np.flatnonzero(eligible):
            text = tok.decode(chunks[i].tolist())
            c, l = len(re.findall(r'[\u4e00-\u9fff]',text)), len(re.findall('[a-zA-Z]',text))
            if c + l >= 20:
                zh[i] = c >= .3*(c+l)
                en[i] = not zh[i]
        for label, group in [("zh",zh), ("en",en)]:
            masks[label] = group
            masks[label+"_matched_self"] = group & hits[name]
            masks[label+"_neither"] = group & unmatched
        masks = {key: np.repeat(values,64)[1:] for key,values in masks.items()}
        masks["all"] = np.ones(len(labels), bool)
    size = len(labels)//WIDTH*WIDTH
    return (tokens[:size].reshape(-1,WIDTH), labels[:size].reshape(-1,WIDTH),
            {k:m[:size] for k,m in masks.items()})


@torch.inference_mode()
def score(model, x, y):
    all_loss = []
    for i in range(0,len(x),8):
        ids = torch.from_numpy(x[i:i+8].astype(np.int64)).cuda()
        targets = torch.from_numpy(y[i:i+8].astype(np.int64)).cuda()
        with torch.autocast("cuda", dtype=torch.bfloat16):
            h = model.wte(ids)
            for block in model.blocks:
                h = block(h, model.rope_cos, model.rope_sin)
            logits = model.lm_head(model.norm_f(h))
            ce = F.cross_entropy(logits.flatten(0,1),targets.flatten(),reduction="none")
        all_loss.append(ce)
        del logits
    return torch.cat(all_loss).cpu().numpy().astype(np.float64)


def main():
    tok = Tokenizer.from_file("data/tokenizer-32k/tokenizer.json")
    data = {name: dataset(name,tok) for name in VAL}
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["model","val","subset","labels","nll","ppl"])
    for name in MODELS:
        model = load(name)
        for split,(x,y,masks) in data.items():
            losses = score(model,x,y)
            for key,mask in masks.items():
                mean = losses[mask].mean()
                out.writerow([name,split,key,mask.sum(),f"{mean:.6f}",f"{math.exp(mean):.5f}"])
            sys.stdout.flush()
        del model


if __name__ == "__main__":
    main()
