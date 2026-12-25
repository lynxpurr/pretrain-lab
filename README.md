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
out = model.generate(**inputs, max_new_tokens=80, do_sample=False, eos_token_id=[0, 2])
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

### The 30B-token release

Both bases used the same v2e SFT data and recipe. Pre-training changed
both the corpus and the token budget. SFT validation loss fell from 1.6065
to 1.4848 and holdout repetition from 0.138 to 0.106. The 90-question
keyword score rose from 59 to 60 (paired p=1). Translation went from
4/14 to 7/14, calibration from 6/6 to 4/6, and math stayed at 1/14.
The small blocks and scoring errors limit inference. Both calibration
experiments failed their original criteria.
[Evaluation details](docs/evaluation.md#10-30b-base-controlled-comparison-2026-12-18)

### Local sampling experiment, 2026-12-21

On the same 30B-token base, shuffling whole blocks reduced SFT perplexity
from 4.320 to 4.198 in one run. All three checkpoints scored 0/192 under
strict output checks. Neither candidate qualified for replication.
**v2e-30b remains the default.** See the
[item-level review](reports/2026-12-21-v3-closeout/README.md).

### Short-answer study (local research)

[Study scope and task status (Chinese)](specs/2026-12-23-v3-integration.md) ·
[Check the archived results](docs/reproduction.md#verify-the-v3-research-archive)

With the same block order within each seed, S2 raised the share of short
assistant labels from 0.67% to 2.00%. On the same 96 development scenarios,
S2 answered both the changed and unchanged field correctly in 48, 45 and
51 cases at seeds 42, 43 and 44. S0 scored zero at each seed. All four
new runs scored zero on the original long-answer and translation checks,
so regressions remain unresolved. **v2e-30b remains deployed.**

In a field-selection pilot, all three S2 runs returned the correct code
on 48/48 code requests. When asked for the name, they still returned the
code 47, 48 and 43 times. The 48 pairs reuse eight records. No S0 run
finished both answers for any pair. An
[assistant review of the archived responses](reports/v3-review-20261222-d3/README.md)
found some correct single values with extra wording. Crediting them
did not add a single complete pair or triple. The original scores stand.

The [same-type field and event pilot](reports/v3-fields-20261222-d4/README.md)
found no complete strict passes on A or any S0 baseline. The pilot
stopped before testing S2. A [CPU audit](reports/v3-audit-20261222-t1/README.md)
verified the stored assistant labels and all 896 evaluation prefixes.
The [training-data comparison](reports/v3-audit-20261223-t4/README.md)
found no original and added examples matching on task, value shape,
character count and token count.

A [review of sentence copying](reports/v3-keep-20261223-f12/README.md)
found net gains of 1, 11 and 14 exact copies on 32 development sentences.
Every newly incorrect copy omitted the name. Three older examples showed
that regression across all three seeds. Retention remains unresolved.

On [128 new copy requests](reports/v3-keep-20261223-f13/README.md),
S2 produced 21, 34 and 27 more exact sentences than its paired S0 controls,
yet kept the requested name in 15, 13 and 23 fewer responses. Seven
requests went from exact copies to number-containing fragments in all
three seeds. These requests cover only three of the 16 contexts.

A [separate instruction-switching check](reports/v3-keep-20261224-f14/README.md)
marked the two parts of each line explicitly. A and all three S0 controls
scored zero on exact copying and extraction, so this check stopped before
testing S2. The [offline copy regression tool](reports/v3-keep-20261224-f15/README.md)
uses the earlier natural-sentence tasks and keeps their denominators separate.

An [audit of archived translations and notices](reports/v3-keep-20261224-f16/README.md)
found insufficient verified successes in all 17 baseline conditions.
The [training-data check](reports/v3-audit-20261224-f17/README.md)
found translation-related wording in 13,161 original dialogue turns.
A [stratified review](reports/v3-audit-20261224-f18/README.md)
found both missed tasks and translation requests without source text.
The [source replay](reports/v3-audit-20261224-f19/README.md) traced
2,523 flagged turns to separate original records. Three had material in
earlier messages. The other 2,520 were already missing the text in the
local input. Some responses appropriately asked for clarification.
No examples were removed. The deployed model remains v2e-30b.

[Replication](reports/2026-12-22-v3-replication-closeout/README.md) ·
[Recheck](reports/2026-12-22-v3-recheck/README.md) ·
[Review](reports/2026-12-21-s2-review/README.md) ·
[History perturbations](reports/2026-12-21-v3-order-42/README.md)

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
