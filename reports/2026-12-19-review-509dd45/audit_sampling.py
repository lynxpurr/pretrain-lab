"""Read-only replay of the two ZhenLM v2e-30b samplers from the project root.

The default checks just the SFT offsets and labels. Add --pretrain to replay the
full pre-training index stream and compare its final RNG state to last.pt.
No model forward/backward passes, disk writes or network access.
"""
import argparse
import json
from pathlib import Path

import numpy as np


def union_size(starts, width):
    """Union length of equal-width half-open intervals, with multiplicity removed."""
    ordered = np.sort(starts)
    return int(width + np.minimum(width, np.diff(ordered)).sum())


def sft():
    root = Path("data/sft-mix-v2e")
    meta = json.loads((root / "meta.json").read_text())
    labels = np.memmap(root / "train.labels.bin", dtype=np.int16, mode="r")
    width = meta["block_size"]
    replay_period = meta["pretrain_mix"]["every_n_blocks"]
    assert (len(labels), width, replay_period) == (250_001_408, 1024, 4)
    assert np.all(labels[width - 1::width] == -100)
    assert np.all(labels.reshape(-1, width)[::replay_period, :-1] != -100)

    # tools/sft.py:59-63, seed 42, 3,815 steps with 8 microbatches of 8.
    rng = np.random.default_rng(42)
    starts = np.concatenate([
        rng.integers(0, len(labels) - width - 1, size=8) for _ in range(3815 * 8)
    ])
    covered = union_size(starts, width)
    first = np.mean([labels[o:o + width] != -100 for o in starts[:8]])
    print(f"SFT first microbatch supervised {first:.2%}")
    print(f"SFT input positions {covered:,}/{len(labels):,} ({covered / len(labels):.3%})")
    print(f"Offsets away from block boundary {np.mean(starts % width != 0):.3%}")

    # An assistant body token is predicted by the previous label and
    # predicts the next body token or im_end. Exclude all replay blocks.
    dialogue = starts[(starts // width) % replay_period != 0]
    inside = dialogue[(labels[dialogue - 1] != -100) & (labels[dialogue] != -100)]
    print(f"Inside an answer at window start {len(inside):,}/{len(dialogue):,}")
    missing, total = 0, 0
    for batch in np.array_split(inside, 100):
        active = labels[batch[:, None] + np.arange(width)] != -100
        # Every such prefix ends at or before the last (masked) label in its block.
        assert not active.all(axis=1).any()
        missing += int(np.argmin(active, axis=1).sum())
    for batch in np.array_split(starts, 250):
        indices = batch[:, None] + np.arange(width)
        mask = (indices // width) % replay_period != 0
        total += int(np.count_nonzero(mask & (labels[indices] != -100)))
    print(f"Prefix labels missing the prompt {missing:,}/{total:,} ({missing / total:.3%})")
    print(f"Metadata supervised {meta['train']['supervised_tokens']:,}, "
          f"actual stored labels {np.count_nonzero(labels != -100):,}")


def pretrain():
    import torch

    folder = Path("out/zhenlm-140m-30b")
    run = json.loads((folder / "run_meta.json").read_text())
    args = run["args"]
    ckpt = torch.load(folder / "last.pt", map_location="cpu", mmap=True, weights_only=True)
    assert ckpt["step"] == run["total_steps"] and not run["resumed_from"]
    data = Path(args["data_dir"])
    parts = json.loads((data / "meta.json").read_text())["shards"]
    sizes = [(data / p["name"]).stat().st_size // 2 for p in parts]
    assert sizes == [p["tokens"] for p in parts]
    lengths = np.array(sizes, dtype=np.float64)
    prob = lengths / lengths.sum()
    origins = np.cumsum([0] + sizes[:-1]).tolist()
    rng = np.random.default_rng(args["seed"])
    width, bs = args["block_size"], args["batch_size"]
    steps = run["total_steps"] * args["grad_accum"]
    starts = np.empty(steps * bs, dtype=np.int64)
    i = 0
    # Same interleaving of categorical and integer draws as tools/train.py:64-68.
    for _ in range(steps):
        for shard in rng.choice(len(parts), size=bs, p=prob):
            starts[i] = origins[shard] + rng.integers(0, sizes[shard] - width - 2)
            i += 1
    assert rng.bit_generator.state == ckpt["data_rng"]
    assert i * width == ckpt["tokens_seen"]
    covered = union_size(starts, width)
    print(f"Pretraining RNG matched. Input reads {i * width:,}")
    print(f"Pretraining input positions {covered:,}/{sum(sizes):,} ({covered / sum(sizes):.3%})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pretrain", action="store_true")
    opts = parser.parse_args()
    sft()
    if opts.pretrain:
        pretrain()
