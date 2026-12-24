"""Greedy, free-form diagnostics for the v3 sampler study. Keep the v1.1.0 scorer intact."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
import torch
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval import load_model, ppl_on_windows
from v3_cases import NUM_GROUPS, TASKS, make_cases


def unique_fields(items):
    if len(items) != len(dict(items)):
        raise ValueError("duplicate field")
    return dict(items)


def grade(row, text: str, stop: str):
    """Content is a lexical diagnostic. Strict credit also requires a completed response."""
    task, gold = row["task"], row["expected"]
    value = text.strip()
    if task == "json":
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", value, re.S | re.I)
        try:
            obj = json.loads(fenced[1] if fenced else value, object_pairs_hook=unique_fields)
        except (ValueError, RecursionError):
            obj = None
        shape = (isinstance(obj, dict) and set(obj) == {"id", "city"}
                 and all(isinstance(v, str) for v in obj.values()))
        fmt = shape and not fenced
        content = shape and obj == gold
        exact = content and fmt
    else:
        width = 3 if task == "add" else 4
        fmt = bool(re.fullmatch(rf"[0-9]{{{width}}}", value) or
                   (task == "evidence" and value == "缺失"))
        exact = value == gold
        if gold == "缺失":
            content = value.rstrip("。.!！") == gold
        else:
            content = re.findall(r"[0-9]+", value) == [gold] and "缺失" not in value
    return dict(strict=bool(exact and stop in ("im_end", "eos")), content=content, format=fmt)


@torch.inference_mode()
def answer(model, tok, messages, device):
    prompt = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages)
    ids = tok.encode(prompt+"<|im_start|>assistant\n", add_special_tokens=False).ids
    if len(ids)+64 > model.cfg.block_size:
        raise ValueError("prompt plus generation exceeds context")
    x = torch.tensor([ids], device=device)
    output, stop = [], "length"
    for _ in range(64):
        choice = model(x)[0][0,-1].argmax()
        token = choice.item()
        if token in (0,2):
            stop = "eos" if token == 0 else "im_end"
            break
        output.append(token)
        x = torch.cat([x,choice.view(1,1)],dim=1)
    return tok.decode(output, skip_special_tokens=False), stop, len(ids), len(output)


def evaluate(name, checkpoint, folder, device="cuda"):
    model, cfg, step = load_model(checkpoint, "cpu")
    if step != 3815 or cfg.block_size != 1024 or cfg.vocab_size != 32000:
        raise ValueError("unexpected checkpoint")
    model.to(device)
    tok = Tokenizer.from_file("data/tokenizer-32k/tokenizer.json")
    cases = [json.loads(line) for line in (folder/"cases.jsonl").read_text().splitlines()]
    if cases != make_cases():
        raise ValueError("screen differs from frozen generator")
    scores = {"arm":name, "step":step}
    for label, data in [("old","shards"), ("new","shards-zhenlm-140m-30b-v2"), ("sft","sft-mix-v2e")]:
        root = Path("data")/data
        labels = np.memmap(root/"val.labels.bin", mode="r", dtype=np.int16) if label=="sft" else None
        x = np.memmap(root/"val.bin", mode="r", dtype=np.uint16)
        ce = ppl_on_windows(model,x,1024,40,8,device,labels)
        if not math.isfinite(ce):
            raise FloatingPointError("non-finite validation")
        scores[label+"_ppl"] = math.exp(ce)
    print(name, scores, flush=True)
    answers = []
    with (folder/f"{name}.jsonl").open("x") as f:
        for row in cases:
            text,stop,n,m = answer(model,tok,row["messages"],device)
            r = dict(**row, answer=text, stop=stop, prompt_tokens=n, answer_tokens=m,
                     **grade(row,text,stop))
            f.write(json.dumps(r, ensure_ascii=False)+"\n")
            answers.append(r)
    for key in ("strict","content","format"):
        scores[key] = sum(r[key] for r in answers)
    for task in TASKS:
        scores[task] = sum(r["strict"] for r in answers if r["task"]==task)
    scores["truncated"] = sum(r["stop"]=="length" for r in answers)
    print(scores,flush=True)
    (folder/f"{name}.metrics.json").write_text(json.dumps(scores,indent=2)+"\n")


def passes(a, b):
    return (b["strict"] >= a["strict"]+6 and b["content"] >= a["content"]
            and all(b[k]>=a[k]-2 for k in TASKS) and b["rep4"]<=0.15
            and b["sft_ppl"]<=a["sft_ppl"]*1.01
            and all(b[k]<=a[k]*1.05 for k in ("old_ppl","new_ppl")))


def compare(folder):
    cases = make_cases()
    metrics, matrix = {}, {}
    for name in "ABC":
        values = json.loads((folder/f"{name}.metrics.json").read_text())
        rows = [json.loads(s) for s in (folder/f"{name}.jsonl").read_text().splitlines()]
        if len(rows)!=len(cases) or values["arm"]!=name:
            raise ValueError("incomplete or incorrectly named comparison")
        for r, case in zip(rows, cases):
            if any(r[k]!=v for k,v in {**case, **grade(case,r["answer"],r["stop"])}.items()):
                raise ValueError(f"case mismatch in {name}")
        for k in ("strict","content","format",*TASKS):
            count = (sum(r["strict"] for r in rows if r["task"]==k) if k in TASKS
                     else sum(r[k] for r in rows))
            if values[k]!=count:
                raise ValueError(f"incorrect total {k}")
        matrix[name] = np.array([[int(r["strict"]), int(r["content"])] for r in rows])
        for suffix,n in [("eval-dev",18),("holdout-v3",90)]:
            with (folder/f"{name}-{suffix}.csv").open() as f:
                legacy = list(csv.DictReader(f))
            if len(legacy)!=n or any(r["model"]!=name for r in legacy):
                raise ValueError(f"invalid {suffix} data")
            values[suffix]=sum(int(r["pass"]) for r in legacy)
        values["rep4"] = sum(float(r["rep4"]) for r in legacy)/90
        metrics[name]=values
    base = metrics["A"]
    for arm, values in metrics.items():
        values["decision"] = "reference" if arm=="A" else ("retest" if passes(base,values) else "retain A")
    with (folder/"summary.csv").open("x", newline="") as f:
        writer=csv.DictWriter(f, fieldnames=list(base))
        writer.writeheader()
        writer.writerows(metrics.values())
    lines=["# ZhenLM v3 采样筛选结果", "",
           "单种子诊断。复验候选仍需多种子、独立盲测和人工判读。现役保持 A。","",
           "|组|严格 /192|内容 /192|格式 /192|SFT PPL|旧 / 新 PPL|旧 90 关键词|rep-4|建议|",
           "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for name,v in metrics.items():
        lines.append(f"|{name}|{v['strict']}|{v['content']}|{v['format']}|{v['sft_ppl']:.3f}|"
                     f"{v['old_ppl']:.3f} / {v['new_ppl']:.3f}|{v['holdout-v3']}|{v['rep4']:.4f}|{v['decision']}|")
    lines += ["","差值为题数，括号内为按 32 组重采样的 95% 区间。","","|配对|严格|内容|","|---|---:|---:|"]
    bootstrap = np.random.default_rng(42).integers(0,NUM_GROUPS,size=(10000,NUM_GROUPS))
    for left,right in ("BA","CB","CA"):
        diff = matrix[left]-matrix[right]
        by_group = diff.reshape(NUM_GROUPS,len(TASKS),2).sum(axis=1)
        low,high = np.percentile(by_group[bootstrap].sum(axis=1),[2.5,97.5],axis=0)
        cells = [f"{v:+d} ({lo:.1f}, {hi:.1f})" for v,lo,hi in zip(diff.sum(axis=0),low,high)]
        lines.append(f"|{left}−{right}|{'|'.join(cells)}|")
    lines += ["","[逐项数据](summary.csv) · [A](A.jsonl) · [B](B.jsonl) · [C](C.jsonl)",""]
    (folder/"comparison.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm",choices=["A","B","C","compare"])
    parser.add_argument("folder",type=Path)
    parser.add_argument("--ckpt",type=Path)
    args=parser.parse_args()
    if args.arm=="compare":
        compare(args.folder)
    elif args.ckpt is not None:
        evaluate(args.arm,args.ckpt,args.folder)
    else:
        parser.error("--ckpt required")
