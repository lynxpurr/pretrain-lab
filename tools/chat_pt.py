"""chat_pt.py — 终端里直接对话任意 .pt checkpoint（部署前实测用）。

与 eval.py 完全相同的 chat 模板；默认采样解码（T=0.7 top_p=0.9，与 demo 页一致），
--temperature 0 切 greedy 复现评测口径。多轮上下文，超过 ~900 token 自动截断最旧轮。

用法（仓库根目录）：
  .venv-pre/bin/python -I tools/chat_pt.py --ckpt out/sft-v2e-30b/last.pt
  .venv-pre/bin/python -I tools/chat_pt.py --ckpt out/sft-v2e/last.pt   # 对照旧模型
输入空行或 Ctrl-D 退出；/reset 清空上下文。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import GPT, GPTConfig  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--tokenizer", default="data/tokenizer-32k/tokenizer.json")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--top-p", type=float, default=0.9)
    ap.add_argument("--max-new", type=int, default=200)
    ap.add_argument("--device", default="cuda")
    args = ap.parse_args()

    device = args.device if args.device == "cpu" else ("cuda" if torch.cuda.is_available() else "cpu")
    ck = torch.load(args.ckpt, map_location=device, weights_only=False)
    cfg = GPTConfig(**ck["config"])
    model = GPT(cfg).to(device)
    model.load_state_dict(ck["model"])
    model.eval()
    tok = Tokenizer.from_file(args.tokenizer)
    step = ck.get("step", "?")
    print(f"[chat] {args.ckpt}（step={step}，{cfg.n_layer}L/{cfg.n_embd}d）"
          f" · T={args.temperature} top_p={args.top_p} · 空行退出，/reset 清上下文", flush=True)

    history: list[dict] = []
    while True:
        try:
            q = input("\n你> ").strip()
        except EOFError:
            break
        if not q:
            break
        if q == "/reset":
            history.clear()
            print("[chat] 上下文已清空", flush=True)
            continue
        history.append({"role": "user", "content": q})
        while True:
            text = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in history)
            text += "<|im_start|>assistant\n"
            ids = tok.encode(text, add_special_tokens=False).ids
            if len(ids) <= 900:
                break
            history = history[2:]  # 丢最旧一轮
        idx = torch.tensor([ids], dtype=torch.long, device=device)
        with torch.no_grad():
            out = model.generate(
                idx, args.max_new,
                temperature=args.temperature, top_k=None, top_p=args.top_p,
                repetition_penalty=1.0, greedy=args.temperature <= 0)
        full = tok.decode(out[0].tolist(), skip_special_tokens=False)
        ans = full[len(text):].split("<|im_end|>")[0].strip()
        history.append({"role": "assistant", "content": ans})
        print(f"\n助手> {ans}", flush=True)


if __name__ == "__main__":
    main()