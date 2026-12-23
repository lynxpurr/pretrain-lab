"""Exercise the whole evaluation launcher on a tiny local CPU checkpoint."""
import csv
from dataclasses import asdict
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from tokenizers import Tokenizer, models, pre_tokenizers
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from model import GPT, GPTConfig
from build_sft_v2 import assert_no_eval_leak

# A collision in one user turn must survive unrelated follow-up messages.
turns = [{"role": "user", "content": "一年有"},
         {"role": "user", "content": "给我讲个故事。"}]
try:
    assert_no_eval_leak([("short", {"conversations": turns})], [ROOT / "tests/fixtures/leak_eval.json"])
except AssertionError as exc:
    assert "short" in str(exc), exc
else:
    raise AssertionError("the SFT builder missed an individual short user turn")

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for d in ("tools", "scripts", "data/eval"):
        shutil.copytree(ROOT / d, root / d, ignore=shutil.ignore_patterns("__pycache__"))
    release = root / "models/ZhenLM-140M-SFT-v2e-30b"
    release.mkdir(parents=True)
    tok = Tokenizer(models.WordLevel({"[UNK]": 0, "test": 1}, unk_token="[UNK]"))
    tok.pre_tokenizer = pre_tokenizers.Whitespace()
    tok.save(str(release / "tokenizer.json"))
    cfg = GPTConfig(vocab_size=2, n_embd=8, n_layer=1, n_head=1, block_size=32, multiple_of=8)
    torch.manual_seed(42)
    torch.save({"model": GPT(cfg).state_dict(), "config": asdict(cfg), "step": 1}, release / "last.pt")
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", PYTHON=sys.executable,
               TOKENIZER="", DATE="fixture", REPORT_DIR="results", MODEL_NAME="tiny")
    cmd = ["bash", "scripts/reproduce_eval.sh"]
    missing = subprocess.run(cmd + ["--require-ppl"], cwd=root, env=env, text=True,
                             capture_output=True, timeout=60)
    assert missing.returncode != 0 and "data/shards/val.bin" in missing.stderr, missing
    subprocess.run(cmd, cwd=root, env=env, timeout=120, check=True, stdout=subprocess.DEVNULL)
    for kind, count in (("eval-dev", 18), ("holdout-v3", 90)):
        output = root / f"results/fixture-{kind}"
        with output.with_suffix(".csv").open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == count and all(r["model"] == "tiny" for r in rows)
        assert "PPL 已跳过" in output.with_suffix(".md").read_text()
    assert "identity-v1" in (root / "results/fixture-identity.md").read_text()
    # Local tokenizer fallback and explicit, tiny validation splits.
    tokenizer = root / "data/tokenizer-32k"
    tokenizer.mkdir()
    (release / "tokenizer.json").rename(tokenizer / "tokenizer.json")
    for p in ("shards/val.bin", "sft-mix/val.bin", "sft-mix/val.labels.bin"):
        file = root / "data" / p
        file.parent.mkdir(exist_ok=True)
        np.zeros(33, dtype=np.uint16).tofile(file)
    subprocess.run([sys.executable, "-I", "tools/eval.py", "--ckpt", f"tiny={release}/last.pt",
                    "--device", "cpu", "--ppl-iters", "1", "--ppl-batch", "1", "--block", "16",
                    "--max-new", "1", "--out", "results/ppl.md"], cwd=root, env=env, timeout=60,
                   check=True, stdout=subprocess.DEVNULL)
    report = (root / "results/ppl.md").read_text()
    assert "跳过" not in report and "SFT val PPL" in report
print("OK CPU eval: download-only dev + holdout, required PPL error, local validation and tokenizer")
