# FAQ

### What is ZhenLM?

**ZhenLM** (真) means true/honest; it is the model family. "140M" is the
family label, and the exact parameter count is 137,847,552. The deployed SFT
variant is **ZhenLM-140M-SFT-v2e-30b** (Ollama `zhenlm-140m-sft-v2e-30b-q8`). The
repository is the `pretrain-lab` project.

### Why 140M parameters?

This size fit a single 16 GB card at about 51,000 training tokens per
second. Pre-training took about 16 hours for 3B tokens and 6.83 days for
the current 30B-token base. The parameter count stayed at 137,847,552.

### Why is the math so bad? Did you fix it?

Both v2e releases score 1/14 on the holdout math block. An earlier correct
answer on `3+5` overlapped a training example. Increasing pre-training to
30B tokens did not improve the block score.

### Why not deploy LoRA?

LoRA r=8/r=12 saves memory (9.74 GB vs 12.05 GB) and forgets less, but
1 epoch underfits: val 1.8253/1.8054 vs 1.6038 for full fine-tuning.
Rank r8→r12 buys only −0.020; 1→2 epochs buys only −0.013; the gap to full
fine-tuning remains ~0.19. LoRA is suitable for domain increments, not the
first alignment of a from-scratch base model. The 2-epoch run improves
capability (holdout 42→48) but still does not close the gap.

### Why Q8_0 instead of Q4_K_M?

Q4_K_M degraded arithmetic and translation on the earlier v2e release.
For v2e-30b, the default Q8_0 matched 5 of 6 greedy outputs exactly and
changed one explanation. F16 matched all six. See the
[deployment comparison](../reports/2026-12-18-deploy-v2e30b.md).

### What is the "+6"/"+7"? Is it statistically significant?

On the 90-question holdout, the original audit gave v2e 53/90 vs v2 47/90
(+6). A 2026-11-21 per-item re-judgment from the stored answers gives
v2e 52/90 vs v2 45/90 (+7). Both meet the pre-registered threshold (≥5)
**under the original labels**.

However, the paired McNemar exact test on the re-judgment is **p = 0.0923**
(not significant at 0.05), and the bootstrap 95% CI [0.000, 0.156] includes
0. More importantly, a 2026-11-22 second review of a 47-question subset
**did not reproduce the advantage**: v2e **11 vs v2 11** (kappa 0.660/0.453;
paired p=1.000). Even lenient re-adjudication gives at most +2. Read the
+6/+7 as **"threshold met under the original labels, not statistically
significant, and not robust to reviewer/rubric"**, not as a capability win.
The earlier 30-question "23 vs 23" was underpowered.

### Is it production-ready?

No. It has no safety tuning, no RLHF, no long context (1024 tokens), no
factuality guarantee, and weak math/translation. It is a learning/research
artifact and a local demo.

### Can I use it commercially?

The code and weights use Apache-2.0. Documentation and evaluation sets use
CC BY 4.0. Review [NOTICE](../NOTICE) and [the data terms](../data/LICENSE),
including the SkyPile terms, before choosing a use case.

### Can I run it on CPU?

Inference: yes, via GGUF + llama.cpp/Ollama. It is a 140M model, so CPU
generation is viable though slower than GPU. Training: not practically;
the full pipeline assumes a CUDA GPU with ~12 GB peak memory.

### Why Chinese and English? Why these datasets?

The current mixture targets 60% English and 40% Chinese with FineWeb-Edu,
Cosmopedia v2 and SkyPile-150B. The first release used FineWeb-Edu and
minimind. The original tokenizer and SFT mix were retained to enable
a controlled comparison.

### How was the evaluation contamination found?

While documenting the "dedup hard gate", a standalone checker
(`tools/check_eval_leak.py`) was run against the historical data. It found
that early SFT extras had copied evaluation prompts (e.g., the 2027 World
Cup question), and that the original in-build assertion had a
`len(prompt) >= 8` guard that skipped short prompts. The assertion and the
checker were fixed, the residues were disclosed, and v2e is labelled
"partially clean" (2 residues; clean subset 15/16). See
`reports/2026-11-20-eval-leak-recheck.md`.

### Why is there no public demo?

Hosting a 140M model is cheap but a public, unauthenticated chat endpoint
adds abuse and maintenance risk. The local demo runs in two minutes with
Ollama; a hosted Space may be added later. If you expose the demo, set a
bind address you trust and add rate limiting — the built-in server has no
authentication.

### What's next?

The [same-type field and event checks](../reports/v3-fields-20261222-d4/README.md)
found no complete baseline pairs or triples under strict scoring. Both
pilots have stopped. The [training-data audit](../reports/v3-audit-20261222-t1/README.md)
verified the label boundaries. A [follow-up audit](../reports/v3-audit-20261223-t4/README.md)
found no comparable original and added short answers under the task and
length criteria. On already recorded requests, a [copy check](../reports/v3-keep-20261223-f12/README.md)
found that higher exact-copy totals can hide cases where S2 drops a name.
The [new 16-context pilot](../reports/v3-keep-20261223-f13/README.md)
also found this pattern in both word orders. All seven requests with
the same regression in every seed came from three contexts.
The [marked-line pilot](../reports/v3-keep-20261224-f14/README.md)
stopped at the baseline stage. Future regressions can use the
[existing natural-sentence tasks](../reports/v3-keep-20261224-f15/README.md)
to track lost names and gains from stopping on time separately.
The [retention audit](../reports/v3-keep-20261224-f16/README.md) found
that matching names and digits can still mask a changed action. The
[training sample review](../reports/v3-audit-20261224-f18/README.md)
also found translation requests without source text. The [source audit](../reports/v3-audit-20261224-f19/README.md)
traced all 2,523 flagged turns. The next step is to check whether the new
review flags preserve valid requests for clarification on unseen prompts.
Long-answer and translation retention remain unresolved, and v2e-30b
remains deployed.

### How can I contribute?

Open an issue with the exact command, checkpoint, and expected vs actual
output. For evaluation changes, include the dedup check result and a
positive control. Please do not add evaluation prompts to training data —
that is the exact failure this project spent days fixing.
