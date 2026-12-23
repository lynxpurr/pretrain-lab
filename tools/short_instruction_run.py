"""Read-only reuse, source verification and greedy inference for the d1 diagnostics."""
import argparse
from collections import Counter
import csv
import fcntl
import json
from pathlib import Path
import sys
import time

import torch
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_eval import TOKENIZER, digest, infer, load_model
from short_instruction_cases import ROOT, ARMS, build, read_rows, save_rows, token_info
from short_instruction_score import controls, marks
from short_paired_cases import E1, E2, K2

OUTPUT = ("answer", "stop", "answer_tokens", "prompt_tokens")
FILES = ("short_instruction_cases.py", "short_instruction_score.py", "short_instruction_run.py",
         "short_eval.py", "short_cross.py", "short_keep.py", "model.py", "eval.py")


def source_files(arm):
    old = arm.removesuffix("_42")
    root = Path("reports/v3-short-20261221-p1" if arm == "A" or old != arm
                else "reports/v3-replication-20261221-r1")
    files = {"k1": K2/f"{arm}-k1.jsonl", "guards":root/f"{old}-guards.jsonl"}
    if arm.startswith("S2"):
        files.update(main=E1/f"{arm}-main.jsonl", added=E2/f"{arm}-added.jsonl")
    return files


def prior(arm):
    paths = source_files(arm)
    data, info = {}, {}
    for split, path in paths.items():
        meta = json.loads(path.with_suffix(".json").read_text())
        for k in ("checkpoint", "tokenizer", "sha256"):
            assert info.setdefault(k, meta[k]) == meta[k]
        assert meta["step"] == 3815 and meta["precision"] == "fp32"
        assert meta["greedy"] and not meta["system"] and meta["stop_ids"] == [0,2]
        assert meta["outputs"] == digest(path) and meta["tokenizer"] == digest(TOKENIZER)
        assert meta["model"] == (arm.removesuffix("_42") if split == "guards" else arm)
        assert meta["translate_limit" if split == "k1" else "short_limit"] == 64
        rows = read_rows(path)
        data[split] = {r["case_id"]:r for r in rows}
        assert len(data[split]) == len(rows)
    return data, info


def reuse(r, data):
    if r["task"] == "instruction":
        old = data[r["pool"]][r["prior_id"]]
        assert all(r[k] == old[k] for k in ("reference","source","name","number"))
    else:
        old = data["main"][r["origin"]] if r["original"] else data["added"][r["previous"]]
        assert all(r[k] == old[k] for k in ("source","target","expected","slot"))
    if old["messages"] != r["messages"]:
        raise ValueError("Unmatched prompt "+r["case_id"])
    return {key:old[key] for key in OUTPUT}


def cases(folder, tok):
    first, second = build(tok)
    assert read_rows(folder/"cases/keep.jsonl") == first
    assert read_rows(folder/"cases/matched.jsonl") == second
    return {"keep":first, "matched":second}


def splits(arm):
    return ("keep","matched") if arm.startswith("S2") else ("keep",)


def fingerprint(folder):
    paths = {Path(__file__).with_name(name) for name in FILES}
    paths.update([TOKENIZER,folder/"protocol.md",folder/"cases/keep.jsonl",folder/"cases/matched.jsonl",
                  folder/"overlap.csv", E2/"cases/design.jsonl"])
    for arm in ARMS:
        for path in source_files(arm).values():
            paths.update([path,path.with_suffix(".json")])
    return {str(path.resolve().relative_to(Path.cwd())):digest(path) for path in sorted(paths)}


def preflight(folder, tok, sets):
    with (folder/"overlap.csv").open() as f:
        hits = list(csv.DictReader(f))
        assert hits and all(r["triage"] != "BLOCK" for r in hits)
    print("Audit", Counter(r["triage"] for r in hits))
    print("Controls", controls(sets["keep"]+sets["matched"]))
    weights = {}
    for arm in ARMS:
        data, info = prior(arm)
        ckpt = info["checkpoint"]
        if digest(ckpt) != info["sha256"]:
            raise ValueError("Unknown checkpoint "+arm)
        weights[ckpt] = info["sha256"]
        for split in splits(arm):
            rows = sets[split]
            old = [reuse(r,data) for r in rows if r["reuse"]]
            assert len(old) == (60 if split=="keep" else 1200)
            print(arm, split, "matched", len(old), "new", len(rows)-len(old), info["sha256"][:16], flush=True)
    assert len(set(weights.values())) == len(weights) == 7
    with (folder/"inputs.sha256").open("x") as f:
        for name, sha in {**fingerprint(folder),**weights}.items():
            print(sha+"  "+name, file=f)


def validate_output(r, output, tok):
    assert output["prompt_tokens"] == token_info(tok, r)["tokens"]
    assert output["stop"] in ("length","im_end","eos")
    n = output["answer_tokens"]
    limit = 128 if r["task"]=="long" else 64
    assert 0 <= n <= limit and (output["stop"] == "length") == (n == limit)


def run(folder, tok, sets, arm):
    manifest = folder/"inputs.sha256"
    expected = {name:sha for sha, name in (line.split("  ") for line in manifest.read_text().splitlines())}
    data, info = prior(arm)
    path = Path(info["checkpoint"])
    assert digest(path) == expected[str(path)] == info["sha256"]
    if any((folder/f"{arm}-{split}.jsonl").exists() for split in splits(arm)):
        raise FileExistsError(f"Already measured {arm}")
    model, cfg, step = load_model(path,"cpu")
    assert step == 3815 and cfg.block_size == 1024 and cfg.vocab_size == 32000
    assert next(model.parameters()).dtype == torch.float32
    model.eval().cuda()
    for split in splits(arm):
        start = time.monotonic()
        dest = folder/f"{arm}-{split}.jsonl"
        rows = sets[split]
        new = iter(infer(model, tok, [r for r in rows if not r["reuse"]], "cuda"))
        result = []
        for row in rows:
            if row["reuse"]:
                answer = reuse(row,data)
            else:
                r = next(new)
                assert r["case_id"] == row["case_id"]
                answer = {key:r[key] for key in OUTPUT}
            validate_output(row,answer,tok)
            score = marks(row,answer["answer"],answer["stop"])
            result.append(dict(case_id=row["case_id"], **answer, marks=score))
        assert next(new, None) is None
        save_rows(dest,result)
        meta = dict(**info, model=arm, split=split, precision="fp32", step=step, stop_ids=[0,2],
                    system=False, greedy=True, limits=[64,128], device=torch.cuda.get_device_name(),
                    torch=str(torch.__version__), cases=digest(folder/f"cases/{split}.jsonl"),
                    inputs=digest(manifest), outputs=digest(dest), seconds=round(time.monotonic()-start,2))
        with dest.with_suffix(".json").open("x") as f:
            json.dump(meta, f, indent=2)
            f.write("\n")
        print(arm,split,len(rows),Counter(r["stop"] for r in result),meta["seconds"],"s",flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["freeze","run"])
    p.add_argument("--folder", type=Path, default=ROOT)
    p.add_argument("--arms", nargs="+", choices=ARMS, default=ARMS)
    args = p.parse_args()
    tok = Tokenizer.from_file(str(TOKENIZER))
    sets = cases(args.folder,tok)
    if args.operation == "freeze":
        preflight(args.folder,tok,sets)
    else:
        with Path("out/v3-sampler/gpu.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
            expected = (args.folder/"inputs.sha256").read_text().splitlines()
            for name, sha in fingerprint(args.folder).items():
                assert sha+"  "+name in expected
            for arm in args.arms:
                run(args.folder,tok,sets,arm)
