"""Checks and paired reports for the two independently retrained S0/S2 seed pairs."""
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import GPT, GPTConfig
from sft import SFTPairedData
from short_cases import read_rows
from short_data import mapping, short_stats
from short_eval import digest, scores, table, paired
from short_order import order_scores, variants
from short_report import compare
from short_review import review
from v3_eval import evaluate as evaluate_legacy

P1 = Path("out/v3-short/20261221-p1")
PREVIOUS = Path("reports/v3-short-20261221-p1")
SOURCE = {"S0": Path("data/sft-mix-v2e"), "S2": P1/"s2"}
REF = {"S0": Path("out/v3-sampler/20261221-s42/C/last.pt"), "S2": P1/"S2/last.pt"}
STEPS, WIDTH, BS, ACCUM, BLOCKS = 3815, 1024, 8, 8, 244142
SEEDS = (42, 43, 44)


def read_csv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+"\n")


def checkpoint(path):
    return torch.load(path, mmap=True, map_location="cpu", weights_only=True)


def check_name(name):
    if not re.fullmatch(r"S[02]_4[34]", name):
        raise ValueError(f"unexpected new run {name}")
    arm, seed = name.split("_")
    return arm, int(seed)


def trajectory(arm, seed):
    data = SFTPairedData(SOURCE[arm], WIDTH, seed, "shuffle")
    assert data.n_blocks == BLOCKS
    order = np.stack([data.offsets(BS)//WIDTH for _ in range(STEPS*ACCUM)])
    ref = np.random.default_rng(seed)
    expected = np.concatenate((ref.permutation(BLOCKS), ref.permutation(BLOCKS)[:18]))
    assert np.array_equal(expected, order.ravel()) and ref.bit_generator.state == data.state_dict()["rng"]
    return order, data.state_dict()


def fingerprint(order):
    import hashlib
    return hashlib.sha256(order.astype("<i8").tobytes()).hexdigest()


def preflight(folder):
    assert digest(PREVIOUS/"cases/dev.jsonl") == "9f1d2d0220eea12a00622495c427a8d59a50b73ba2bb31fe73b88eef72170221"
    cases = read_rows(PREVIOUS/"cases/dev.jsonl")
    assert len(variants(cases)) == 384
    traces, records = {}, []
    for arm, root in SOURCE.items():
        ck = checkpoint(REF[arm])
        assert ck["step"] == STEPS and ck["init_from"] == "out/zhenlm-140m-30b/last.pt"
        for filename, expected in ck["recipe"]["data_sha"].items():
            assert digest(root/filename) == expected
        _, labels = mapping(root)
        stats, chat, short = short_stats(labels)
        assert stats["chat"] == (127474702 if arm == "S0" else 129204528)
        active = np.where(np.arange(BLOCKS)%4 == 0, 1023, chat)
        for seed in SEEDS:
            order, state = trajectory(arm, seed)
            if seed == 42:
                compare_state(ck["sampler_state"], state)
            sha = fingerprint(order)
            assert traces.setdefault(seed, sha) == sha
            sup = active[order].sum(1)
            assert sup.min() > 0
            records.append(dict(arm=arm, seed=seed, permutation_sha256=sha,
                                draws=order.size, first_supervised=f"{sup[0]/(BS*WIDTH):.2%}",
                                chat_read=int(chat[order].sum()), short_read=int(short[order].sum()),
                                short_micro_weight=float(np.mean(short[order].sum(1)/sup))))
    assert len(set(traces.values())) == 3
    for filename in ["val.bin", "val.labels.bin"]:
        assert digest(SOURCE["S0"]/filename) == digest(SOURCE["S2"]/filename)
    table(folder/"exposure.csv", records)
    print("Both corpora verified, identical paired orders, three distinct seed trajectories")


def compare_state(actual, expected):
    if actual.keys() != expected.keys():
        raise ValueError("missing sampler fields")
    for k, value in expected.items():
        if not (torch.equal(actual[k],value) if k=="order" else actual[k]==value):
            raise ValueError(f"sampler mismatch: {k}")


def verify(folder, name):
    arm, seed = check_name(name)
    path = folder/name/"last.pt"
    ck, ref = checkpoint(path), checkpoint(REF[arm])
    if ck["recipe"] != dict(ref["recipe"], seed=seed):
        raise ValueError(f"{name}: wrong recipe or data")
    for key in ("config", "lora", "init_from", "tokens_seen", "step"):
        if ck[key] != ref[key]:
            raise ValueError(f"{name}: changed {key}")
    assert ck["tokens_seen"] == STEPS*WIDTH*BS*ACCUM and ck["step"] == STEPS
    order, state = trajectory(arm, seed)
    compare_state(ck["sampler_state"], state)
    opts = ck["optimizer"]["state"]
    assert len(opts) == 114 and all(int(s["step"]) == STEPS for s in opts.values())
    for filename, expected in ck["recipe"]["data_sha"].items():
        assert digest(SOURCE[arm]/filename) == expected
    torch.set_num_threads(2)
    model = GPT(GPTConfig(**ck["config"]))
    model.load_state_dict(ck["model"])
    assert model.num_params() == 137847552 and all(torch.isfinite(p).all() for p in model.parameters())
    marker = (folder/"logs"/f"{name}.exit").read_text().strip()
    assert marker.startswith("EXIT:0 step=3815 ") and marker.endswith("stop=completed")
    log = (folder/"logs"/f"{name}.txt").read_text()
    peak = max(map(float, re.findall(r"peak ([0-9.]+) GB",log)))
    assert peak <= 14 and math.isfinite(peak)
    meta = dict(name=name, seed=seed, arm=arm, step=ck["step"], tokens=ck["tokens_seen"],
                permutation_sha256=fingerprint(order), sha256=digest(path), peak_gib=peak, exit=marker)
    print(json.dumps(meta))
    write_json(folder/name/"verified.json", meta)


def verdict(control, candidate):
    return {
        "pair_gain":candidate["pair_success"]-control["pair_success"] >= 10,
        "strict_gain":candidate["strict"]-control["strict"] >= 20,
        "unchanged":candidate["unchanged"] >= control["unchanged"],
        "above_A":candidate["strict"]>5 and candidate["pair_success"]>0,
        "rep4":candidate["rep4"]<=0.15,
        **{k:candidate[k]<=control[k]*ratio for k,ratio in
           [("old_ppl",1.05), ("new_ppl",1.05), ("sft_ppl",1.01)]},
    }


def regression(folder, name, checkpoint_sha):
    meta = json.loads((folder/f"{name}-dev.json").read_text())
    assert meta["sha256"] == checkpoint_sha and meta["step"] == STEPS
    old = json.loads((folder/"legacy"/f"{name}.metrics.json").read_text())
    assert old["arm"] == name and old["step"] == STEPS
    hist = read_csv(folder/"legacy"/f"{name}-holdout-v3.csv")
    assert len(hist)==90 and len({r["test_id"] for r in hist})==90
    assert all(r["model"]==name and r["decode"]=="greedy" for r in hist)
    ppl = {k:float(old[k]) for k in ("old_ppl","new_ppl","sft_ppl")}
    assert all(math.isfinite(v) and v>0 for v in ppl.values())
    return dict(**ppl, old_strict=int(old["strict"]), holdout=sum(int(r["pass"]) for r in hist),
                rep4=sum(float(r["rep4"]) for r in hist)/90)


def reference_42(arm):
    # S0 is the earlier C, with a different legacy report path from S2.
    if arm == "S2":
        return regression(PREVIOUS, "S2", digest(REF[arm]))
    old = Path("reports/v3-sampler-20261221-s42")
    r, = [r for r in read_csv(old/"summary.csv") if r["arm"]=="C"]
    assert json.loads((PREVIOUS/"S0-dev.json").read_text())["sha256"] == digest(REF["S0"])
    return dict(**{k:float(r[k]) for k in ("old_ppl","new_ppl","sft_ppl")},
                old_strict=int(r["strict"]),holdout=int(r["holdout-v3"]),rep4=float(r["rep4"]))


def summarize(folder, dest, seeds):
    base = read_rows(PREVIOUS/"cases/dev.jsonl")
    metrics, parts, checks, effects, stability = [], [], {}, [], []
    lines = ["# S0 / S2 配对复验", "",
             "开发集自动结果。保持项待匿名复核，保留现役 A。42 为原发现组，43、44 为新增种子。", "",
             "|种子|组|成对 /96|严格 /384|保留 /96|错抄新值 /96|SFT PPL|旧 / 新 PPL|rep-4|",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for seed in seeds:
        pair, rows = {}, {}
        for arm in ("S0","S2"):
            key=f"{arm}_{seed}"
            name=arm if seed==42 else key
            if seed==42:
                src=PREVIOUS
                legacy=reference_42(arm)
                orderfile=folder/"snapshot"/"seed42"/f"{arm}-order.jsonl"
            else:
                src=folder/"measure"/key
                verify_meta=json.loads((folder/key/"verified.json").read_text())
                assert verify_meta["name"]==key
                legacy=regression(src,key,verify_meta["sha256"])
                orderfile=src/f"{key}-order.jsonl"
            cases=read_rows(src/f"{name}-dev.jsonl")
            rows[arm]=cases
            result=scores(cases)
            assert result==json.loads((src/f"{name}-dev.json").read_text())["metrics"]
            pair[arm]=dict(seed=seed,arm=arm,**result,**legacy)
            metrics.append(pair[arm])
            for lang in ["zh","en",*sorted({r["family_id"] for r in cases})]:
                group=[r for r in cases if r["lang"]==lang or r["family_id"]==lang]
                parts.append(dict(seed=seed,arm=arm,group=lang,**scores(group)))
            perturbed=order_scores(base,cases,read_rows(orderfile))
            assert perturbed["base"]==result["pair_success"]
            stability.append(dict(seed=seed,arm=arm,**perturbed))
            lines.append(f"|{seed}|{arm}|{result['pair_success']}|{result['strict']}|{result['unchanged']}|"
                         f"{result['overwritten']}|{legacy['sft_ppl']:.3f}|{legacy['old_ppl']:.3f} / "
                         f"{legacy['new_ppl']:.3f}|{legacy['rep4']:.4f}|")
        delta=paired(rows["S2"],rows["S0"])
        effects.extend(dict(seed=seed,**m) for m in delta)
        check=verdict(pair["S0"],pair["S2"])
        checks[seed]=dict(automatic=check,all_automatic=all(check.values()),pair_ci_above_zero=delta[0]["low"]>0)
    lines+=["","|种子|成对增量与 95% 区间|严格增量与 95% 区间|自动条件|","|---|---:|---:|---|"]
    for seed in seeds:
        cells=[f"{r['delta']:+d} [{r['low']:.1f}, {r['high']:.1f}]" for r in effects
               if r["seed"]==seed and r["metric"]!="unchanged"]
        failed=[k for k,v in checks[seed]["automatic"].items() if not v]
        lines.append(f"|{seed}|{'|'.join(cells)}|{', '.join(failed) or '通过'}|")
    lines+=["","[语言与题族](groups.csv) · [配对区间](paired.csv) · [历史变化测试](order.csv) · [详细指标](metrics.csv)",
            "","历史变化测试 V 交换两个初值，O 调换表格顺序。all_six 为原题和两个变体六问均对的组数。"
            "区间按每个种子的相同题族和情境配对计算，不跨种子合并题量。训练日志中的验证子集随种子变化。"]
    for filename,body in [("metrics",metrics),("groups",parts),("order",stability),("paired",effects)]:
        table(dest/f"{filename}.csv",body)
    write_json(dest/"decision.json",dict(by_seed=checks,manual="pending",deployment="keep A"))
    (dest/"comparison.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


def report(folder, dest, arm_seed):
    import shutil
    seeds = (int(arm_seed),) if arm_seed else SEEDS
    dest.mkdir()
    names=[]
    shutil.copytree(PREVIOUS/"cases", dest/"cases")
    for seed in seeds:
        for arm in ("S0","S2"):
            key=f"{arm}_{seed}"
            if seed == 42:
                continue
            src=folder/"measure"/key
            assert json.loads((folder/key/"verified.json").read_text())["sha256"] == digest(folder/key/"last.pt")
            for f in src.glob(key+"-*"):
                shutil.copyfile(f,dest/f.name)
            for suffix in (".txt",".exit","-loss_curve.csv"):
                shutil.copyfile(folder/"logs"/(key+suffix),dest/(key+suffix))
            shutil.copyfile(folder/key/"verified.json",dest/f"{key}-verified.json")
            shutil.copytree(src/"legacy",dest/"legacy"/key)
            names.append(key)
    compare(dest,dest/"diagnostics",names)
    review(dest,names,dest/"review")
    summarize(folder,dest,seeds)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=["preflight","verify","legacy","report"])
    parser.add_argument("folder",type=Path)
    parser.add_argument("--name")
    parser.add_argument("--seed",type=int,choices=(43,44))
    parser.add_argument("--dest",type=Path)
    args=parser.parse_args()
    if args.operation=="preflight":
        preflight(args.folder)
    elif args.operation=="verify":
        verify(args.folder,args.name)
    elif args.operation=="legacy":
        check_name(args.name)
        evaluate_legacy(args.name,args.folder/args.name/"last.pt",args.dest/"legacy")
    else:
        report(args.folder,args.dest,args.seed)
