"""F13 one-stage-at-a-time inference. Never schedule candidates from a baseline run."""
import argparse
import csv
from datetime import datetime
import fcntl
from pathlib import Path
import shutil
import sys
import time

from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_audit import D1, D4, TOKENIZER, old_templates, positions, verify
from copy_pilot import (BASELINES, CANDIDATES, ROOT, controls, load_rows, require,
                        save_rows, score, validate, write_json)
from copy_results import CONFIG, check_frozen, digest, load_arm, read, reviewed

SCRIPTS = ("copy_pilot", "copy_audit", "copy_run", "copy_results", "short_cases",
           "short_audit", "short_eval", "eval", "v3_eval", "v3_cases", "model", "check_eval_leak")


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def preflight():
    require(digest(D1/"SHA256SUMS") == "a47b059eebd2269267439cbeb0f039ab3bf28d0cb8248244f64ae775e2d48fc4",
            "unexpected d1 inventory")
    require(digest(D4/"SHA256SUMS") == "70d8aa1fed4b8e9614bf09993a3fe7962c3c6dc65a0876f1e91f5538e3b0915c",
            "unexpected d4 inventory")
    verify(D1/"SHA256SUMS", D1)
    verify(D4/"SHA256SUMS", D4)
    folder = ROOT/"prepared"
    verify(folder/"sources.sha256")
    audit = read(folder/"audit.json")
    require(audit["full_matches"] == audit["masked_matches"] == 0 and
            audit["old_copy_families"] == 26 and audit["new_templates"] == 32 and
            audit["prior_conversations"] == 6452, "audit failed")
    for role, expected in (("train/user",1136967), ("train/assistant",1178503),
                           ("val/user",6311), ("val/assistant",6309)):
        require(audit["messages"][role] == expected, "audit denominator changed")
    review = read(folder/"fragment_review.json")
    require(review["decision"] == "pass" and review["local_sha256"] == digest(folder/"local/overlap.csv")
            and review["reverse_count"] == sum(r["count"] for r in audit["reverse"]), "check fragments")
    require((ROOT/"controls-test.log").read_text().strip().endswith("OK"), "tests incomplete")
    rows = load_rows(folder/"cases.jsonl")
    validate(rows)
    expected = {"positions":positions(rows, Tokenizer.from_file(str(TOKENIZER))),
                "controls":controls(rows), "old_templates":old_templates()}
    for name, values in expected.items():
        with (folder/(name+".csv")).open(newline="") as f:
            require(list(csv.DictReader(f)) == [{k:str(v) for k,v in r.items()} for r in values],
                    f"wrong {name} table")
    refs = {}
    for arm in BASELINES + CANDIDATES:
        meta = read(D1/"raw"/f"{arm}-keep.json")
        require(meta["model"] == arm and meta["tokenizer"] == digest(TOKENIZER) and
                meta["step"] == CONFIG["step"], "wrong reference")
        refs[arm] = {k:meta[k] for k in ("checkpoint", "sha256", "tokenizer")}
    require(len({r["sha256"] for r in refs.values()}) == 7, "duplicate checkpoint")
    return refs


def freeze():
    refs = preflight()
    for arm in BASELINES:
        require(digest(Path(refs[arm]["checkpoint"])) == refs[arm]["sha256"], arm+" drift")
    snap = ROOT/"snapshot"
    snap.mkdir()
    for name in SCRIPTS:
        shutil.copyfile(Path("tools", name+".py"), snap/(name+".py"))
    shutil.copyfile("tests/test_copy_pilot.py", ROOT/"test_copy_pilot.py")
    write_json(ROOT/"references.json", refs)
    paths = [p for p in (ROOT/"prepared").iterdir() if p.is_file()]
    paths += list(snap.glob("*.py"))
    paths += [ROOT/f for f in ("protocol-frozen.txt", "head.txt", "references.json", "audit-1.log",
                              "test_copy_pilot.py", "controls-test.log")]
    with (ROOT/"frozen.sha256").open("x") as f:
        for path in sorted(paths):
            print(digest(path), path.relative_to(ROOT), sep="  ", file=f)
    print(now(), "frozen", len(paths), "files", digest(ROOT/"frozen.sha256"))


def run(comparison):
    import torch
    from short_eval import infer, load_model
    require(Path(__file__).resolve().parent == (ROOT/"snapshot").resolve(), "use frozen runner")
    cases = check_frozen(ROOT)
    if comparison:
        reviewed(ROOT, cases)
    arms = CANDIDATES if comparison else BASELINES
    refs = read(ROOT/"references.json")
    require(digest(TOKENIZER) == refs["A"]["tokenizer"], "tokenizer mismatch")
    tok = Tokenizer.from_file(str(TOKENIZER))
    raw = ROOT/"raw"
    raw.mkdir(exist_ok=True)
    for arm in arms:
        ref = refs[arm]
        dest = raw/(arm+".jsonl")
        if dest.exists() or dest.with_suffix(".json").exists():
            load_arm(ROOT, arm, cases)
            print(now(), arm, "existing result verified")
            continue
        print(now(), "checking", arm, flush=True)
        path = Path(ref["checkpoint"])
        require(digest(path) == ref["sha256"], arm+" drift")
        start = time.monotonic()
        model, cfg, step = load_model(path, "cpu")
        require((cfg.block_size, cfg.vocab_size, cfg.n_layer, cfg.n_head, cfg.n_embd, step)
                == (1024, 32000, 16, 12, 768, 3815), "wrong configuration")
        model.eval().cuda()
        require(next(model.parameters()).dtype == torch.float32, "wrong precision")
        results = []
        for r, a in zip(cases, infer(model, tok, cases, "cuda"), strict=True):
            require(all(a[k] == v for k,v in r.items()), "case order changed")
            record = {k:a[k] for k in ("case_id","answer","stop","prompt_tokens","answer_tokens")}
            record["marks"] = score(r, a["answer"], a["stop"])
            results.append(record)
        save_rows(dest, results)
        meta = dict(**CONFIG, **ref, model=arm, outputs=digest(dest), inputs=digest(ROOT/"frozen.sha256"),
                    cases=digest(ROOT/"prepared/cases.jsonl"), torch=str(torch.__version__),
                    gpu=torch.cuda.get_device_name(), timestamp=now(), seconds=round(time.monotonic()-start, 2))
        if comparison:
            meta["review"] = digest(ROOT/"candidate-review.json")
        write_json(dest.with_suffix(".json"), meta)
        load_arm(ROOT, arm, cases)
        print(now(), arm, len(results), "exact", sum(r["marks"]["exact"] for r in results),
              "seconds", meta["seconds"], flush=True)
        del model


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "baseline", "comparison"))
    action = parser.parse_args().action
    if action == "freeze":
        freeze()
    else:
        with Path("out/v3-sampler/gpu.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            run(action == "comparison")
