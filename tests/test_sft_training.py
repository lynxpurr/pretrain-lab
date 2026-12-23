"""Offline CPU regression for data provenance, aligned sampling and exact resume."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

import numpy as np
from tokenizers import Tokenizer, models, pre_tokenizers
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import sft
import build_shards
from build_sft import BlockWriter
from model import GPT, GPTConfig


def equal(x, y):
    if isinstance(x, torch.Tensor):
        assert torch.equal(x, y)
    elif isinstance(x, dict):
        assert x.keys() == y.keys()
        for k in x:
            equal(x[k], y[k])
    elif isinstance(x, (tuple, list)):
        assert len(x) == len(y)
        for a, b in zip(x, y):
            equal(a, b)
    else:
        assert x == y


def fixture(root):
    tok = Tokenizer(models.WordLevel({"<|endoftext|>": 0, "A": 1, "B": 2, "C": 3},
                                     unk_token="<|endoftext|>"))
    tok.pre_tokenizer = pre_tokenizers.Whitespace()
    tok.save(str(root / "tok.json"))
    for split in ("train", "val"):
        writer = BlockWriter(root / (split+".bin"), root / (split+".labels.bin"), 16)
        for i in range(7):
            writer.add_conversation([(j+i)%4 for j in range(16)], [0]*3 + [1]*13)
        writer.close()
        assert writer.supervised == 7*12
    meta = dict(block_size=16, train=dict(tokens=112, supervised_ratio=0.75),
                val=dict(tokens=112), pretrain_mix=dict(ratio_blocks=0))
    (root/"meta.json").write_text(json.dumps(meta))

    sources = []
    for i in range(2):
        path = root / f"{i}.jsonl"
        path.write_text("".join(json.dumps({"text": f"A B C {i} {j}"})+"\n" for j in range(100)))
        sources.append(dict(id=f"s{i}", lang=["zh", "en"][i], weight=0.5, format="jsonl",
                            text_field="text", local_dir=str(root), files=[dict(path=path.name)],
                            repo=f"repo{i}", revision=f"rev{i}", est_tokens=100+i, size_bytes=500+i))
    (root/"manifest.json").write_text(json.dumps(dict(name="fixture", sources=sources)))
    with patch.object(sys, "argv", ["builder", "--manifest", str(root/"manifest.json"),
                      "--tokenizer", str(root/"tok.json"), "--out-dir", str(root/"shards"),
                      "--min-chars", "1", "--val-mod", "2", "--val-tokens", "20",
                      "--target-tokens", "300", "--smoke-tokens", "0",
                      "--report-csv", str(root/"report.csv")]), redirect_stdout(StringIO()):
        build_shards.main()
    report = json.loads((root/"shards/meta.json").read_text())
    for src in sources:
        for key in ("repo", "revision", "est_tokens", "size_bytes"):
            assert report["sources"][src["id"]][key] == src[key]


def exercise(root):
    for mode in ("offset", "block", "shuffle"):
        data = sft.SFTPairedData(root, 16, 42, mode)
        rng = np.random.default_rng(42)
        expected = (rng.integers(0, 95, 22) if mode == "offset" else
                    rng.integers(0, 7, 22)*16 if mode == "block" else
                    np.concatenate([rng.permutation(7) for _ in range(4)])[:22]*16)
        assert np.array_equal(data.offsets(6), expected[:6])
        restored = sft.SFTPairedData(root, 16, 77, mode)
        restored.load_state_dict(data.state_dict())
        assert np.array_equal(restored.offsets(16), expected[6:])
        assert np.array_equal(data.offsets(16), expected[6:])
        equal(data.batch(3, "cpu"), restored.batch(3, "cpu"))

    def run(name, sampler, rank, *extra):
        argv = ["sft", "--run-name", name, "--device", "cpu", "--init-from", "none",
                "--data-dir", str(root), "--tokenizer", str(root/"tok.json"),
                "--out-dir", str(root/name), "--log-dir", str(root/"logs"), "--n-embd", "16",
                "--n-layer", "1", "--n-head", "2", "--batch-size", "2", "--grad-accum", "2",
                "--warmup", "1", "--eval-iters", "1", "--eval-batch-size", "1", "--max-steps", "4",
                "--sample-every", "0", "--ckpt-every", "2", "--log-every", "1", "--sampler",
                sampler, "--lora-rank", str(rank), *extra]
        with patch.object(sys, "argv", argv), redirect_stdout(StringIO()):
            sft.main()
        return torch.load(root/name/"last.pt", map_location="cpu", weights_only=True)

    for mode, rank in [("offset", 0), ("block", 0), ("shuffle", 0), ("shuffle", 2)]:
        a = run(f"full-{mode}-{rank}", mode, rank)
        name = f"resume-{mode}-{rank}"
        first = run(name, mode, rank, "--max-minutes", "0.0000001")
        assert first["step"] == 1 and first["sampler_state"]["draws"] == 4
        b = run(name, mode, rank, "--resume", "auto")
        assert b["step"] == 4 and b["tokens_seen"] == 256
        equal(a, b)
        if rank:
            assert (root/name/"adapter.pt").is_file()
            merged = torch.load(root/name/"merged.pt", weights_only=True)
            assert merged["lora_merged"] and any("lora_A" in k for k in b["model"])
            GPT(GPTConfig(**merged["config"])).load_state_dict(merged["model"])
        print("OK continuous == resumed", mode, rank)
    for extra in (["--max-steps", "5"], ["--sampler", "block"]):
        try:
            run(name, mode, rank, "--resume", "auto", *extra)
        except ValueError as exc:
            assert "recipe mismatch" in str(exc)
        else:
            raise AssertionError("unsafe resume allowed")
    with (root/"train.bin").open("r+b") as file:
        file.write(b"\x02\x00")
    try:
        run(name, mode, rank, "--resume", "auto")
    except ValueError as exc:
        assert "recipe mismatch" in str(exc)
    else:
        raise AssertionError("changed data allowed")
    print("OK data fingerprints, schedule and sampler guards")


if __name__ == "__main__":
    torch.set_num_threads(1)
    with tempfile.TemporaryDirectory() as directory:
        fixture(Path(directory))
        exercise(Path(directory))
