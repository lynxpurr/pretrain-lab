# pretrain-lab

[v1.1.0 release notes](docs/release-notes-v1.1.0.md) · [Quick start](docs/quickstart.md)

**ZhenLM-140M — a 137.8M-parameter Chinese–English language model trained from random initialization on one 16GB GPU.**

This is not a competitive open model. It is a complete, reproducible pipeline:
tokenizer → 3B-token pre-training → six SFT iterations → LoRA ablations →
manifest-driven 30B-token re-training → GGUF/Ollama deployment, with every
run's evidence in [`reports/`](reports/).
The evaluation section documents the contamination finding, the
deduplication-checker fix, the 90-question holdout, the 47-question second
review, and the failure modes (math, translation).

**Naming**: **ZhenLM** (真) is the model family; "140M" is the family label
(exact 137,847,552 params); the deployed SFT variant is **v2e-30b**
(30B-token base; the 3B-era **v2e** remains published).
This repository is the `pretrain-lab` project.

- **Model**: **ZhenLM-140M** · 137,847,552 params · d_model 768 · 16 layers · 12 heads · RoPE + RMSNorm + SwiGLU + tied embeddings · 32k BPE · context 1024
- **Pre-training**: v1 3.0B tokens (FineWeb-Edu/minimind, 16 h, val 2.7709) · v2 **30B tokens** — FineWeb-Edu + Cosmopedia v2 (en 59.9%) / SkyPile-150B (zh 40.1%) — 6.83 d · val **2.7868**
- **SFT**: 250M tokens, assistant-only mask · deployed **ZhenLM-140M-SFT-v2e-30b** (SFT val **1.4848**, holdout rep-4 **0.106**)
- **Hardware**: one RTX 5070 Ti 16GB · single-GPU, local
- **Deployment**: Q8_0 GGUF (166 MiB) → Ollama (`zhenlm-140m-sft-v2e-30b-q8`) → zero-dependency local chat page

## Quick start

Weights and GGUF: [`lynxpurr/ZhenLM-140M-SFT-v2e-30b`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b) ·
[`...-GGUF`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b-GGUF)
(predecessor: [`ZhenLM-140M-SFT-v2e`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e)).
To build from source, see [`docs/reproduction.md`](docs/reproduction.md).

### Ollama + GGUF (recommended)

Start Ollama on `127.0.0.1:11434` and install the `hf` CLI and Python 3.12.

```bash
bash scripts/download_model.sh
( cd models/ZhenLM-140M-SFT-v2e-30b-GGUF && \
  ollama create zhenlm-140m-sft-v2e-30b-q8 \
  -f Modelfile-ZhenLM-140M-SFT-v2e-30b-q8 )
bash scripts/run_demo.sh                # http://127.0.0.1:7860
```

### Hugging Face `transformers`

```bash
# after `bash scripts/setup.sh` (or use your own Python 3.12 environment)
uv pip install --python .venv-pre/bin/python -r requirements-hf.txt
.venv-pre/bin/python - <<'PY'
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
repo = "lynxpurr/ZhenLM-140M-SFT-v2e-30b"
tok = AutoTokenizer.from_pretrained(repo)
model = AutoModelForCausalLM.from_pretrained(repo, dtype=torch.float16)
messages = [{"role": "user", "content": "请用一句话介绍杭州。"}]
inputs = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt")
out = model.generate(**inputs, max_new_tokens=80, do_sample=False)
print(tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
PY
```

Build from source: [`docs/reproduction.md`](docs/reproduction.md) (v2 30B:
166.5 GB plus the original inputs, ~6.8 d pre-training; v1 3B: ~38 GB, ~16 h).

## Results

### Historical 3B-base comparison

All numbers are greedy decoding, same chat template and tokenizer. Dev is for
iteration; the 90-question holdout is for acceptance. `rep-4` = 4-gram
repetition rate (lower is better).

| Model | Dev 18 | Holdout 90 (manual) | rep-4 ↓ | Notes |
|---|---|---|---|---|
| base (pre-training) | 6/18 | 12/90 | 0.738 | no instruction following |
| SFT v1 | 16/18 | 47/90 | 0.248 | clean baseline |
| SFT v2 | 15/18 | 47/90 | 0.168 | calibration/translation fixed, math regressed |
| SFT v2e (3B base) | **17/18**\* | **53/90** | **0.138** | \*2 known residues; clean subset **15/16** |
| LoRA r=12, 2 epochs | 15/18 | 48/90 | 0.283 | not deployed |

> Manual scores are the original audit. The 2026-11-21 re-judgment gives
> v2e **52** vs v2 **45** (+7), but McNemar is **p = 0.0923** (not significant).
> A 2026-11-22 47-question second review did **not** reproduce the advantage:
> v2e **11 vs 11** (kappa 0.660/0.453; paired p=1.000), and even lenient
> re-adjudication gives at most +2. The +6/+7 is **rubric-sensitive**, not a
> robust capability gain. See [`docs/evaluation.md`](docs/evaluation.md) §6.1.

**Capability blocks** (14 math / 14 translation / 6 calibration):

| Block | Score | What it means |
|---|---|---|
| Math | 0–3 / 14 | lookup table, **not arithmetic** (`13×5`, `17+6`, `100−37` all wrong) |
| Translation | 0–5 / 14 | sentence-pattern level, **not general translation** (zh→en simple sentences; en→zh mostly fails) |
| Calibration | 5–6 / 6 lenient; 1–3 / 6 strict | refuses to invent, but premise corrections are often factually wrong (2044/2046 are event years) |

The capability blocks are the acceptance unit; single-question fixes do not
generalize.

### 30B re-train (2026-12-18) — controlled comparison

The v2e SFT recipe re-trained on a 30B-token base (only the pre-training
corpus differs; same data, SHA-verified). What is robust (identical data and
protocol, no scoring noise): SFT val loss 1.6065 → **1.4848** (PPL 4.847 →
4.320), holdout rep-4 0.138 → **0.106**. Block-level: translation 4/14 →
**7/14**; **calibration 6/6 → 4/6** — the 30B model fabricates future-event
specifics (e.g. Olympics host cities) where v2e refused; math 1/14 flat.
The holdout-90 difference (59 → 60) is noise (McNemar p≈1.0). Two
calibration-fix rounds failed and are kept as negative results (zero-sum at
140M). See [`docs/evaluation.md`](docs/evaluation.md) §10 and
`reports/2026-12-18-sft-v2e-30b.md`.

## Limits

- **Math**: memorized a few dev answers, not arithmetic.
- **Translation**: Simple prompts work better on the new base. Seven of 14 translation questions still fail.
- **Knowledge**: 140M parameters (3B and 30B tokens both) ≈ GPT-2-level; it
  will hallucinate names, dates, and details. The 30B model is more fluent
  but states wrong specifics more confidently (e.g. "Toronto" as Canada's
  capital, invented future Olympics hosts).
- **Identity**: The model may claim to be MiniMind in Chinese or Qwen from Alibaba Cloud in English.
- **Context / safety**: 1024 tokens; no safety tuning, no RLHF, no bias evaluation.

## Evaluation notes

- **Contamination**: early SFT "fixes" copied evaluation prompts into the
  training extras, so v2–v2d dev scores were partly memory. v1 is the clean
  baseline; v2e has 2 residues (clean subset 15/16).
- **Checker false negative**: the first dedup checker skipped short prompts;
  the current one removes non-word characters, has no length guard, and
  self-tests with a known collision ([`tools/check_eval_leak.py`](tools/check_eval_leak.py)).
- **Holdout + second review**: dev rankings only partly reproduce; the
  90-question holdout is the acceptance set, and a 47-question second review
  did not reproduce the +7 (11 vs 11). See [`docs/evaluation.md`](docs/evaluation.md) §6.1.
- **Quantization**: On v2e-30b, F16 matched PyTorch on 6/6 prompts and the default Q8_0 matched 5/6. The older v2e degraded under Q4_K_M.

## Reproduce evaluation

The released checkpoint and its tokenizer are sufficient for all 108 questions.

```bash
bash scripts/setup.sh
bash scripts/download_model.sh
bash scripts/reproduce_eval.sh models/ZhenLM-140M-SFT-v2e-30b/last.pt
```

The script reports skipped perplexity when validation files are missing.
For PPL, [rebuild the validation files](docs/reproduction.md) and add `--require-ppl`.
[Both evaluation paths](reports/2026-12-19-v110-repro.md) reproduced all 108 archived answers.
Identity diagnostics appear alongside the original keyword scores.

## Repository map

| Path | What |
|---|---|
| `tools/` | model, training, SFT, LoRA, evaluation, GGUF, demo |
| `data/eval/` | dev 18 + holdout 30 + holdout 90 question sets |
| `data/PROVENANCE.md` | data sources, licenses, SHA256 fingerprints |
| `reports/` | evidence: summaries, CSVs, raw logs (append-only) |
| `docs/` | quickstart, reproduction, evaluation, architecture, FAQ |
| `REPORT.md` / `HISTORY.md` | full report / historical commit-message notes |
| `MODEL_CARD.en.md` / `MODEL_CARD.md` | model card (English / Chinese) |

## Implementation note

AI-assisted code and documentation; human-directed scope, experiments,
evaluation, and release. Headline claims were verified independently
(bit-for-bit data, byte-identical eval, F16 5/5, known-collision control,
McNemar).

## License and citation

- **Code and model weights**: Apache License 2.0 — see [`LICENSE`](LICENSE).
- **Documentation and evaluation sets**: CC BY 4.0 — see [`docs/LICENSE-CC-BY-4.0.txt`](docs/LICENSE-CC-BY-4.0.txt) and [`data/LICENSE`](data/LICENSE).
- **Upstream data**: FineWeb-Edu (ODC-BY 1.0, Common Crawl ToU), Cosmopedia
  v2 (ODC-BY), SkyPile-150B (**Skywork Community License**), and
  minimind_dataset (Apache-2.0). See [`NOTICE`](NOTICE).
- If you use this project, cite it via [`CITATION.cff`](CITATION.cff).

## Acknowledgements

Architecture and data-format ideas from
[minimind](https://github.com/jingyaogong/minimind) (Apache-2.0) and
[nanoGPT](https://github.com/karpathy/nanoGPT) (MIT); GGUF layout conventions
from [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT); the v2 30B
mixture follows the SmolLM-corpus recipe (FineWeb-Edu + Cosmopedia) extended
with SkyPile-150B for Chinese; SFT seed data from
[minimind_dataset](https://huggingface.co/datasets/jingyaogong/minimind_dataset).

*This is a learning/research artifact. It is not affiliated with, endorsed by,
or a replacement for any of the above projects.*
