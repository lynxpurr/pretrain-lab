"""Check the 128-token prefix during a longer decode and score balanced translation pairs."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys
import time

import torch
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_cases import read_rows, save_rows
from short_eval import digest, TOKENIZER, load_model
from short_keep import score
from short_paired_cases import ARMS, K2, translations
from short_report import reference_loss


def decode(tok, tokens):
    end = next((i for i, token in enumerate(tokens) if token in (0, 2)), len(tokens))
    stop = "length" if end == len(tokens) else ("eos" if tokens[end] == 0 else "im_end")
    return dict(answer=tok.decode(tokens[:end], skip_special_tokens=False), answer_tokens=end, stop=stop)


@torch.inference_mode()
def extend(model, tok, rows):
    batches = defaultdict(list)
    for row in rows:
        if row["task"] == "long":
            prompt = row["messages"][0]["content"]
            ids = tok.encode("<|im_start|>user\n"+prompt+"<|im_end|>\n<|im_start|>assistant\n",
                             add_special_tokens=False).ids
            assert len(ids) == row["prompt_tokens"] and len(ids)+256 <= model.cfg.block_size
            batches[len(ids)].append((row, ids))

    out = {}
    for length, batch in sorted(batches.items()):
        # Keep English neighbours in the original batches so shapes match exactly.
        if not any(row["lang"] == "zh" for row, _ in batch):
            continue
        assert len(batch) <= 24
        x = torch.tensor([ids for _, ids in batch], device="cuda")
        for _ in range(256):
            token = model(x)[0][:, -1].argmax(dim=1)
            x = torch.cat((x, token[:, None]), dim=1)
        for (row, _), ids in zip(batch, x[:, length:].tolist(), strict=True):
            if row["lang"] != "zh":
                continue
            prefix = decode(tok, ids[:128])
            if any(row[k] != v for k, v in prefix.items()):
                raise ValueError(f"Different 128-token prefix: {row['case_id']}")
            answer = decode(tok, ids)
            result = {**row, **answer, **score(row, answer["answer"], answer["stop"])}
            out[row["case_id"]] = dict(**result, prefix128=prefix)
    assert len(out) == 36
    return [out[row["case_id"]] for row in rows if row["case_id"] in out]


def contrast(model, tok, cases):
    result = []
    for row in cases:
        prompt = row["messages"][0]["content"]
        n, loss = reference_loss(model, tok, prompt, row["reference"])
        m, foil = reference_loss(model, tok, prompt, row["foil"])
        assert math.isfinite(loss) and math.isfinite(foil)
        result.append(dict(**row, n=n, foil_n=m, loss=loss, foil_loss=foil))
    return result


def run(folder, arm):
    outputs = [folder/f"{arm}-{name}.jsonl" for name in ("zh256", "contrast")]
    manifest = folder/f"{arm}-probe.json"
    if any(path.exists() for path in [*outputs, manifest]):
        raise FileExistsError(f"Refusing to overwrite {arm}")
    start = time.monotonic()
    src = folder/f"{arm}-k1.jsonl"
    meta = json.loads(src.with_suffix(".json").read_text())
    ckpt = Path(meta["checkpoint"])
    assert meta["model"] == arm and digest(ckpt) == meta["sha256"]
    assert digest(src) == meta["outputs"] and digest(TOKENIZER) == meta["tokenizer"]
    assert digest(folder/"cases/k1.jsonl") == meta["cases"]
    cases = read_rows(folder/"cases/contrast.jsonl")
    assert cases == translations()
    tok = Tokenizer.from_file(str(TOKENIZER))
    model, cfg, step = load_model(ckpt, "cpu")
    assert step == 3815 and cfg.block_size == 1024 and cfg.vocab_size == 32000
    model.eval().cuda()
    assert next(model.parameters()).dtype == torch.float32
    long = extend(model, tok, read_rows(src))
    tr = contrast(model, tok, cases)
    for path, rows in zip(outputs, (long, tr), strict=True):
        save_rows(path, rows)
    info = dict(model=arm, sha256=meta["sha256"], tokenizer=meta["tokenizer"], step=step,
                precision="fp32", system=False, greedy=True, stop_ids=[0,2], long_limit=256,
                torch=str(torch.__version__), device=torch.cuda.get_device_name(),
                hashes={p.name: digest(p) for p in [*outputs, src, folder/"cases/contrast.jsonl",
                        Path(__file__), Path(__file__).with_name("short_report.py")]},
                seconds=round(time.monotonic()-start, 1))
    with manifest.open("x") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    print(arm, len(long), "prefixes verified,", len(tr), "contrasts,", info["seconds"], "s", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=K2)
    parser.add_argument("--arms", nargs="+", choices=ARMS, default=ARMS)
    args = parser.parse_args()
    for name in args.arms:
        run(args.folder, name)
