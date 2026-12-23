"""Check frozen S2 inputs, verify training state, and write the machine-readable verdict."""
import argparse
import csv
import json
from pathlib import Path
import sys

import torch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from short_eval import digest, REFERENCE
from v3_eval import evaluate as old_screen
from model import GPT, GPTConfig

LEGACY=Path("reports/v3-sampler-20261221-s42")
METRICS=("sft_ppl","old_ppl","new_ppl")


def checkpoint(path):
    return torch.load(path,weights_only=True,mmap=True,map_location="cpu")


def verify(root, candidate):
    c=checkpoint(REFERENCE["S0"])
    assert c["init_from"]=="out/zhenlm-140m-30b/last.pt"
    assert c["recipe"]["total_steps"]==3815 and c["recipe"]["sampler"]=="shuffle"
    assert c["step"]==3815 and c["tokens_seen"]==250019840
    for arm in ("A","S0"):
        for split in ("dev","guards","levels","pilot"):
            meta=json.loads((root/f"{arm}-{split}.json").read_text())
            assert meta["cases"]==digest(root/"cases"/f"{split}.jsonl")
            assert meta["outputs"]==digest(root/f"{arm}-{split}.jsonl")
            assert meta["sha256"]==digest(REFERENCE[arm])
            assert meta["scorer"]==digest(Path(__file__).with_name("short_eval.py"))
            assert meta["generator"]==digest(Path(__file__).with_name("short_cases.py"))
    info=json.loads((root/"data-verified.json").read_text())
    assert info["replay_blocks"]==61036 and .019<=info["current"]["ratio"]<=.021
    assert abs(info["current"]["chat"]/info["original"]["chat"]-1)<=.02
    assert not any(r["triage"]=="BLOCK" for n in ("overlap","levels-overlap","added-overlap")
                   for r in csv.DictReader((root/f"{n}.csv").open()))
    if not candidate:
        print("S0, A, data, prompt and scoring checks passed")
        return
    s=checkpoint(root/"S2/last.pt")
    for k in ("step","config","tokens_seen","init_from","lora"):
        assert s[k]==c[k], k
    for k,val in c["recipe"].items():
        if k!="data_sha":
            assert s["recipe"][k]==val, k
    for file in c["recipe"]["data_sha"]:
        assert s["recipe"]["data_sha"][file]==digest(root/"s2"/file)
    for k,val in c["sampler_state"].items():
        actual=s["sampler_state"][k]
        assert (torch.equal(val,actual) if k=="order" else val==actual), k
    assert all(int(v["step"])==3815 for v in s["optimizer"]["state"].values())
    assert "stop=completed" in (root/"logs/S2.exit").read_text()
    torch.set_num_threads(2)
    model=GPT(GPTConfig(**s["config"]))
    model.load_state_dict(s["model"])
    assert model.num_params()==137847552 and all(torch.isfinite(p).all() for p in model.parameters())
    print("S2 terminal step, recipe, replay trajectory, RNG, weights and optimizer verified")


def summarize(results):
    def read(path):
        with path.open() as stream:
            return list(csv.DictReader(stream))
    scores={r["arm"]:r for r in read(results/"diagnostics/summary.csv") if r["split"]=="dev"}
    old={r["arm"]:r for r in read(LEGACY/"summary.csv")}
    new=json.loads((results/"legacy/S2.metrics.json").read_text())
    hist=read(results/"legacy/S2-holdout-v3.csv")
    assert len(hist)==90 and len({r['test_id'] for r in hist})==90
    new["rep4"]=sum(float(r["rep4"]) for r in hist)/90
    new["holdout-v3"]=sum(int(r["pass"]) for r in hist)
    a,c,s=(scores[k] for k in ("A","S0","S2"))
    def diff(k):
        return int(s[k])-int(c[k])
    tests={"pair_delta":diff("pair_success")>=10,"strict_delta":diff("strict")>=20,
           "retention":diff("unchanged")>=0,
           "above_A":all(int(s[k])>int(a[k]) for k in ("pair_success","strict")),
           "rep4":new["rep4"]<=.15}
    for k in METRICS:
        tests[k]=float(new[k])<=float(old["C"][k])*(1.01 if k=="sft_ppl" else 1.05)
    report=dict(checks=tests,delta_pairs=diff("pair_success"),delta_strict=diff("strict"),
                manual_review="pending",auto_pass=all(tests.values()),deployment="keep A")
    (results/"decision.json").write_text(json.dumps(report,indent=2)+"\n")
    msg="自动项全部通过，等待保持项复核。" if report["auto_pass"] else "自动项未全部通过。"
    lines=["# S2 首轮对照","",msg+" 保留 A。人工复核和多种子复验尚未完成。","",
           "|组|成对 /96|严格 /384|保留 /96|SFT PPL|旧 / 新 PPL|旧回归 /90|rep-4|",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name,item in [("A",old["A"]),("S0",old["C"]),("S2",new)]:
        r=scores[name]
        lines.append(f"|{name}|{r['pair_success']}|{r['strict']}|{r['unchanged']}|"
                     f"{float(item['sft_ppl']):.3f}|{float(item['old_ppl']):.3f} / "
                     f"{float(item['new_ppl']):.3f}|{item['holdout-v3']}|{float(item['rep4']):.4f}|")
    lines+=["","[各任务](diagnostics/summary.csv) · [配对区间](diagnostics/paired.csv) · "
            "[自动条件](decision.json) · [匿名保持项](review/anonymous.csv)","","两份对照的翻译与长答完整通过数为零。"
            "无法依据该通过率排除退化。参考答案损失和自由生成应分列。"]
    (results/"comparison.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("operation",choices=("preflight","verify","legacy","summarize"))
    p.add_argument("root",type=Path)
    p.add_argument("--results",type=Path)
    args=p.parse_args()
    if args.operation in ("preflight","verify"):
        verify(args.root, args.operation=="verify")
    elif args.operation=="legacy":
        old_screen("S2",args.root/"S2/last.pt",args.results/"legacy")
    else:
        summarize(args.results)
