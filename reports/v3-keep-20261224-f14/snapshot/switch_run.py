"""Freeze F14 and run only A and its three matched S0 controls."""
import argparse
from datetime import datetime
import fcntl
from pathlib import Path
import shutil
import sys
import time

from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_pilot import BASELINES, load_rows, require, save_rows, write_csv, write_json
from copy_audit import sha, verify
from switch_cases import F13, PIN, ROOT, TOKENIZER, geometry
from switch_report import SETTINGS, inputs, load_arm, read, table
from switch_score import controls, grade

SCRIPTS = ("copy_audit", "copy_pilot", "switch_cases", "switch_score", "switch_report",
           "switch_run", "short_eval", "short_cases", "short_audit", "check_eval_leak",
           "v3_cases", "v3_eval", "model", "eval")


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def freeze():
    require(sha(F13/"SHA256SUMS") == PIN, "unrecognized F13 version")
    verify(F13/"SHA256SUMS", F13)
    verify(F13/"prepared/sources.sha256")
    src = ROOT/"prepared"
    audit, review = read(src/"audit.json"), read(src/"fragment-review.json")
    require(audit["full_collisions"] == 0 and review["status"] == "accepted" and
            audit["private_digest"] == sha(src/"local/overlap.csv") == review["local_sha256"],
            "overlap review or fingerprints missing")
    require("F14 input and overlap checks passed" in (ROOT/"audit-1.log").read_text() and
            (ROOT/"test-1.log").read_text().strip().endswith("OK"), "preflight incomplete")
    cases = load_rows(src/"cases.jsonl")
    geo = geometry(cases, Tokenizer.from_file(str(TOKENIZER)))
    require(table(src/"positions.csv") == [{k:str(v) for k,v in r.items()} for r in geo],
            "input geometry changed")
    refs = read(F13/"references.json")
    for arm in BASELINES:
        r = refs[arm]
        require(sha(TOKENIZER) == r["tokenizer"] and sha(Path(r["checkpoint"])) == r["sha256"],
                "model drift: "+arm)
        print(now(), arm, r["sha256"][:16])
    write_csv(src/"controls.csv", controls(cases))
    snap = ROOT/"snapshot"
    snap.mkdir()
    for module in SCRIPTS:
        name = module+".py"
        shutil.copyfile(Path("tools")/name, snap/name)
    shutil.copyfile("tests/test_switch_pilot.py", ROOT/"test_switch_pilot.py")
    files = [p for p in src.iterdir() if p.is_file()] + list(snap.glob("*.py"))
    files.extend(ROOT/name for name in ("head.txt","protocol-frozen.txt","audit-1.log",
                                       "test-1.log","test_switch_pilot.py"))
    with (ROOT/"frozen.sha256").open("x") as f:
        for path in sorted(files):
            print(sha(path), path.relative_to(ROOT), sep="  ", file=f)
    print(now(), "frozen", len(files), sha(ROOT/"frozen.sha256"))


def run():
    import torch
    from short_eval import infer, load_model
    require(Path(__file__).resolve().parent == (ROOT/"snapshot").resolve(), "use the frozen runner")
    require(not (ROOT/"baseline").exists(), "baseline already analyzed")
    cases = inputs(ROOT)
    refs = read(F13/"references.json")
    require(sha(TOKENIZER) == refs["A"]["tokenizer"], "tokenizer mismatch")
    tok = Tokenizer.from_file(str(TOKENIZER))
    raw = ROOT/"raw"
    raw.mkdir(exist_ok=True)
    for arm in BASELINES:
        dest = raw/(arm+".jsonl")
        if dest.exists() or dest.with_suffix(".json").exists():
            load_arm(ROOT, arm, cases)
            print(now(), arm, "existing result verified", flush=True)
            continue
        ref = refs[arm]
        path = Path(ref["checkpoint"])
        require(sha(path) == ref["sha256"], "checkpoint fingerprint drift")
        print(now(), "start", arm, flush=True)
        start = time.monotonic()
        model, cfg, step = load_model(path, "cpu")
        require((cfg.block_size,cfg.vocab_size,cfg.n_layer,cfg.n_head,cfg.n_embd,step)
                == (1024,32000,16,12,768,3815), "model configuration mismatch")
        model.eval().cuda()
        require(next(model.parameters()).dtype == torch.float32, "not native FP32")
        results = []
        for r, a in zip(cases, infer(model, tok, cases, "cuda"), strict=True):
            require(all(a[k] == v for k,v in r.items()), "input order changed")
            record = {k:a[k] for k in ("case_id","answer","stop","prompt_tokens","answer_tokens")}
            record["marks"] = grade(r, a["answer"], a["stop"])
            results.append(record)
        save_rows(dest, results)
        meta = dict(**SETTINGS, **ref, model=arm, outputs=sha(dest), inputs=sha(ROOT/"frozen.sha256"),
                    cases=sha(ROOT/"prepared/cases.jsonl"), torch=str(torch.__version__),
                    gpu=torch.cuda.get_device_name(), timestamp=now(), seconds=round(time.monotonic()-start,2))
        write_json(dest.with_suffix(".json"), meta)
        load_arm(ROOT, arm, cases)
        print(now(), arm, len(results), "exact", sum(r["marks"]["exact"] for r in results),
              "seconds", meta["seconds"], flush=True)
        del model


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["freeze", "baseline"])
    if p.parse_args().action == "freeze":
        freeze()
    else:
        with Path("out/v3-sampler/gpu.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            run()
