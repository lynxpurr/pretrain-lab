# Quick start · v1.1.0

The default model is **ZhenLM-140M-SFT-v2e-30b**, a 137,847,552-parameter model
trained on 30B tokens. The [v1.0.0 release](release-notes-v1.0.0.md) uses the
older 3B-token base. Both variants use a 1024-token context.

## Local chat with Ollama

Run commands from the repository root. You need Ollama, the `hf` CLI and Python
3.12 for the chat page. The page uses only the Python standard library.
If Ollama is already running, reuse it. Otherwise run `ollama serve` in another
terminal. Its default address is `127.0.0.1:11434`. To use a separate instance,
export `OLLAMA_HOST=127.0.0.1:11435` in both terminals before starting it.

For chat alone, download the 166 MiB Q8_0 file and its matching Modelfile.

```bash
hf download lynxpurr/ZhenLM-140M-SFT-v2e-30b-GGUF \
  ZhenLM-140M-SFT-v2e-30b-Q8_0.gguf Modelfile-ZhenLM-140M-SFT-v2e-30b-q8 \
  --local-dir models/ZhenLM-140M-SFT-v2e-30b-GGUF

( cd models/ZhenLM-140M-SFT-v2e-30b-GGUF && \
  ollama create zhenlm-140m-sft-v2e-30b-q8 -f Modelfile-ZhenLM-140M-SFT-v2e-30b-q8 )
bash scripts/run_demo.sh
```

Open [the chat page](http://127.0.0.1:7860). The launcher checks the model
on the same server that handles chat. It reads `OLLAMA_HOST` first, then
`OLLAMA_URL`. Both accept a bare host and port or an HTTP URL. Override the
model with `MODEL` and the page port with `PORT`. The server binds to loopback
and has no authentication. Keep `BIND=127.0.0.1` for local use.

For terminal chat, run `ollama run zhenlm-140m-sft-v2e-30b-q8`. If the starter
reports a missing model, check `ollama list` with the same `OLLAMA_HOST`.
The older `zhenlm-140m-sft-v2e-q8` tag is a separate model.

## Reproduce the 108 questions

```bash
bash scripts/setup.sh
bash scripts/download_model.sh
bash scripts/reproduce_eval.sh models/ZhenLM-140M-SFT-v2e-30b/last.pt
```

The full download includes both GGUF files, Transformers weights, the
training checkpoint and the tokenizer. The script verifies all nine entries
in the two downloaded checksum files and cross-checks all four weight files
against [the tracked release pins](../RELEASE_SHA256SUMS). To verify again,
run `bash scripts/verify_release.sh --downloaded`.

The evaluator only needs `last.pt` and `tokenizer.json` beside it for the
question sets. Only load trusted training checkpoints. The wrapper skips
perplexity when validation data is absent and writes the reason in the
report. See [reproduction](reproduction.md) for the original validation
splits and training recipe. See [evaluation](evaluation.md) for score
definitions, including the separate identity diagnostics.

## Transformers inference

After setup, install the optional dependency and run the example. You can
also set `repo` to the downloaded directory for offline inference.

```bash
uv pip install --python .venv-pre/bin/python -r requirements-hf.txt
.venv-pre/bin/python - <<'PY'
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
repo = "lynxpurr/ZhenLM-140M-SFT-v2e-30b"
tok = AutoTokenizer.from_pretrained(repo)
model = AutoModelForCausalLM.from_pretrained(repo, dtype=torch.float16).eval()
messages = [{"role": "user", "content": "请用一句话介绍杭州。"}]
inputs = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt")
with torch.inference_mode():
    out = model.generate(**inputs, max_new_tokens=80, do_sample=False, eos_token_id=[0, 2])
print(tok.decode(out[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True))
PY
```

This is a research model. It can repeat itself, make arithmetic errors,
invent facts, and misidentify its model family or developer.
