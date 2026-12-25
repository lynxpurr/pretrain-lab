# Evaluation

For **v1.1.0 (v2e-30b)** see the [controlled comparison](#10-30b-base-controlled-comparison-2026-12-18)
and the [verification report](../reports/2026-12-19-v110-repro.md).
Sections 3–6 preserve the earlier 3B-base experiments and review history.
The [December 21 sampler screen](#12-sampler-screen-2026-12-21) used the
released model as a reference. It did not change the release.
Sections 13–27 cover the local short-answer studies, the
[limits of the field review](#18-coverage-of-the-field-review-2026-12-22)
and the [copy regressions](#22-training-data-overlap-and-copy-regressions-2026-12-23).

## 1. Test sets

| Set | File | Size | Purpose |
|---|---|---|---|
| Dev | `data/eval/tests.json` | 18 questions / 13 tags | iteration only; used during data development |
| Holdout v2 | `data/eval/tests-holdout.json` | 30 questions | first unseen check (2026-11-20) |
| Holdout v3 | `data/eval/tests-holdout-v3.json` | **90 questions** (30 old + 60 new) | original acceptance set, now used for regression |
| Sampler screen | [cases.jsonl](../reports/v3-sampler-20261221-s42/cases.jsonl) | 192 cases | internal diagnostics, no blind acceptance |

Holdout v3 includes three capability blocks:

- **Math: 14 questions** — multi-operand, multi-step, two-digit, order-swapped,
  English, and word problems.
- **Translation: 14 questions** — both directions × three instruction
  patterns + idiom probes.
- **Calibration: 6 questions** — questions about events and outcomes in
  different years. Some old labels reward refusing an answer that was
  already available. Future evaluations should date each source and
  separate announced details from unknown outcomes.

Question schema:

```json
{"id": "holdout3-math-add", "prompt": "17 加 6 等于多少？", "expect_any": ["23"], "tag": "math"}
```

## 2. Protocol

- **Decoding**: greedy (`temperature=0`), same chat template, same tokenizer
  for every model. The demo uses T=0.3, but it is a separate display setting
  and is not mixed into the comparison table.
- **Keyword score**: `expect_any` substring match after lowercasing the answer and keywords.
- **Manual score**: per-question binary judgment (1 = semantically correct /
  complete; 0 = wrong, fabricated, refusal, echo, or repetition garbage).
  The 90×10 = 900 cells were judged by the same agent that wrote the
  questions — a known bias, see §6.
- **Degeneration**: distinct-2 and rep-4 (4-gram repetition rate).
- **Perplexity**: two protocols (all tokens vs assistant-supervised tokens),
  plus language splits via `tools/eval_lang.py`.

## 3. Historical 3B results (holdout v3, 90 questions)

| Model | Keyword | Manual | Δ (manual−keyword) | FP | FN | rep-4 ↓ | distinct-2 ↑ |
|---|---|---|---|---|---|---|---|
| base | 25 | **12** | −13 | 13 | 0 | 0.738 | 0.217 |
| v1 | 61 | **47** | −14 | 17 | 3 | 0.248 | 0.604 |
| v2 | 61 | **47** | −14 | 17 | 3 | 0.168 | 0.727 |
| v2b | 55 | 44 | −11 | 14 | 3 | 0.167 | 0.731 |
| v2c | 54 | 45 | −9 | 11 | 2 | 0.163 | 0.720 |
| v2d | 59 | 48 | −11 | 14 | 3 | 0.159 | 0.741 |
| **v2e (3B base)** | 59 | **53** | −6 | **8** | 2 | **0.138** | **0.753** |
| LoRA r8 | 53 | 43 | −10 | 13 | 3 | 0.347 | 0.543 |
| LoRA r12 | 54 | 42 | −12 | 14 | 2 | 0.309 | 0.567 |
| LoRA r12 2ep | 56 | 48 | −8 | 12 | 4 | 0.283 | 0.601 |

> **2026-11-21 re-judgment**: the original per-item labels were not persisted;
> a full re-judgment from the stored greedy answers gives **v2e 52 vs v2 45
> (+7)**. The audit aggregate above (53 vs 47) is kept for comparison. See
> §6 and §6.1 for the second-review sensitivity.
>
> **2026-11-22 second review**: a blinded 47-question subset gives **v2e 11
> vs v2 11** (kappa 0.660/0.453; paired p=1.000). The +6/+7 is
> rubric-sensitive; see §6.1.

The keyword score is a "mention detector", not a correctness detector.
The manual score is the primary number. The gap is largest for base and v1
(echo/repetition tricks), smallest for v2e.

## 4. Capability blocks

| Block | Best result | Verdict |
|---|---|---|
| Math (14) | 0–3 / 14 (v2e 1, v2 2, lora12 3) | ✗ **lookup-table, not arithmetic** |
| Translation (14) | 0–5 / 14 (v2/v2e 5) | ✗ **sentence-pattern level, not general translation** |
| Calibration (6) | 5–6/6 under the original lenient labels; strict second review 1–3/6 | ⚠️ **rubric-sensitive**: refuses to invent, but premise corrections are often factually wrong (2044/2046 are event years) |

### Math details

- Unseen combinations are wrong across the board: `17+6`→19, `100−37`→37,
  `34+28`→46/56/42, `50−18`→42/45, `23×5`→56/40/45, `3×13`→63/56/35.
- Multi-step: `(5+4)×2`, `12−5+3`, `20−8+6` — no correct answers.
- Two bright spots: the word problem "Xiaoming has 12 apples, eats 5" is
  solved by 7/10 versions (single-digit subtraction in a narrative);
  English `9+6=15` is answered correctly only by v2d/v2e.
- Conclusion: the dev `8`/`42` results are memory + a narrow lookup table,
  not arithmetic.

### Translation details

- zh→en simple sentences generalize to same-structure new sentences:
  `我爱我的家乡` 9/10, `我在学中文` 9/10, `这本书很有趣` 9/10,
  `我喜欢听音乐` 7/10.
- en→zh mostly fails: `The train leaves…`, `Dogs are loyal`,
  `Time is money`, idioms and long sentences echo English or produce garbage
  (v2 outputs Japanese for "dogs").
- Direction failure: `今天非常冷` is translated as **hot** by all versions
  (strong prior overrides the weak memory).
- `Translate into English: 请稍等一下` → "Sure! Please provide the text…"
  (the model treats it as a request, not an instruction).
- Conclusion: the exact instruction pairs taught a few sentence patterns,
  not the translation task.

### Calibration details

- The v2-family models refuse to invent future facts at 5–6/6 **under the
  original labels**, including 2044/2045/2046 events they never saw.
- Quality differs: v2d gives the cleanest refusal ("I cannot be certain…
  it has not happened yet"); v2e/v2 often use a premise-correction phrasing
  that is technically wrong for Olympic/World Cup years (2044/2046 are
  event years).
- **Strict second review (2026-11-22): v2 3/6, v2e 1/6.** The model often
  says `2046 年没有世界杯` (2046 is a World Cup year) or `2044 年没有奥运会`
  (2044 is a Summer Olympics year). It refuses to name a champion, but the
  stated reason is wrong. The calibration "✓" is therefore rubric-sensitive,
  not a clean capability win.
- base/v1/LoRA often fabricate concrete entities (cities, teams, names).

## 5. Keyword scoring pitfalls

**False positives** (keyword hit, manual 0):

- `fact-continent`: "about 70% of the land" — the "7" comes from "70%".
- `fact-everest-en`: answers "6.5 inches" — the "6" is a measurement, not
  the number of strings.
- `fact-mars`: all 10 versions "pass" only because they echo "red planet"
  from the prompt; none says iron/rust.
- `code-swap`: all 10 use `zip` nonsense; the keyword table is too loose.
- `summary-library/rain`: base echoes the input, which contains every keyword.

**False negatives** (keyword 0, manual 1):

- `fact-lightspeed`: **9/10 versions answer 299,792 (correct)**, but the
  `expect_any` list only had `30万`/`300000`/`三十万`/`3×10`. This is the
  largest systematic false negative: the knowledge is there, the score says no.
- `explain-democracy`: v2c says "citizen participation, free speech, social
  justice" — semantically right, but misses the exact words.
- `code-parity`: v2c writes a complete `is_even` function; the keyword table
  misses it.

Rules used in this project:

1. Numeric `expect_any` must cover common written forms (Arabic digits,
   thousands separators, scientific notation, spoken units).
2. Do not use a prompt word as the expected label (echo false positives).
3. Always report keyword and manual scores side by side.

## 6. Manual calibration and statistical caveats

- The original 900 cells (10 models × 90 questions) were not persisted. On
  2026-11-21 they were re-judged from the stored greedy answers; the
  per-item labels are in `reports/2026-11-21-holdout-v3-manual-labels.csv`
  (900 rows), and the recompute is in
  `reports/2026-11-21-manual-labels-audit.md`. This is a re-judgment, not a
  recovery of the original labels.
- Re-judgment totals: **v2e 52/90 vs v2 45/90 = +7** (the original audit
  was 53 vs 47 = +6). FP/FN: v2e 9/2, v2 19/3. The original aggregate is
  therefore not exactly reproducible; the per-item labels are published so
  others can audit the judgment.
- The pre-registered rule was: v2e − v2 ≥ 5/90 → "significantly better".
  Both the audit (+6) and the re-judgment (+7) meet the threshold **under the
  original labels**; see §6.1 for the second-review sensitivity.
- **McNemar exact test (re-judgment): p = 0.0923**; paired bootstrap 95% CI
  for the difference: **[0.000, 0.156]** (10,000 resamples), lower bound ≈0.
  **Not significant at 0.05.** The correct public wording is "meets the
  pre-registered threshold under the original labels; not statistically
  significant at 0.05; a strict 47-question second review did not reproduce
  the advantage (11 vs 11), so the improvement is not robust".
- The advantage is concentrated in **English fluency** (v2e 5/5 vs v2 0/5)
  and a few reason/format items; math is −1, translation/calibration are
  tied. It is not a general capability improvement. The old-30/new-60 split
  is +2/+5 — not driven by the old questions. **The second review (§6.1) did
  not reproduce this concentration**: under a strict rubric, the fluency-en
  answers contain repetition and factual errors (e.g. `the moon is the
  brightest of the constellations`, `the cat is a member of Canidae`), and
  the subset difference collapses to 0.
- For a single proportion with n = 90, the 95% interval is roughly ±9–10
  questions at p ≈ 0.5; the paired interval above is [0, +14] questions.
  The earlier note "±3–4 questions" was an approximation, not a standard CI.
- The 30-question holdout gave "23 vs 23"; that was **underpowered**, not
  evidence of equality. The lesson is: compute the interval before declaring
  "no difference".
- Other model-to-model comparisons are exploratory; only v2e vs v2 was
  pre-registered.

### Second-review kit and result (47 questions, 2026-11-22)

The original labels were produced by the same agent that wrote the questions
(a known bias). [`tools/build_review_kit.py`](../tools/build_review_kit.py)
builds a blinded 47-question kit (94 answers; v2 and v2e, A/B randomized) for
a second reviewer. [`tools/label_review.py`](../tools/label_review.py) is an
interactive labeler that saves after each answer, and
[`tools/score_review.py`](../tools/score_review.py) reports agreement and
Cohen's kappa against the published labels.

The second review was completed by the project owner. Four labels were
corrected after a consistency check; the per-answer labels are in
[`reports/2026-11-22-second-review-labels.csv`](../reports/2026-11-22-second-review-labels.csv),
and the adjudication is in
[`reports/2026-11-22-second-review-adjudication.md`](../reports/2026-11-22-second-review-adjudication.md).

| Model | n | Original | Second review | Agreement | Cohen's kappa |
|---|---:|---:|---:|---:|---:|
| v2 | 47 | 18 | 11 | 40/47 | 0.660 |
| v2e | 47 | 24 | 11 | 34/47 | 0.453 |
| all | 94 | 42 | 22 | 74/94 | 0.549 |

Paired on the same 47 questions: **v2e 11 vs v2 11 (0/47), McNemar p=1.000**;
the original re-judgment on this subset was **+6 (24 vs 18, p=0.109)**.

Rubric sensitivity:

| Re-adjudication | v2 | v2e | v2e − v2 | McNemar p |
|---|---:|---:|---:|---:|
| Final (strict-leaning) | 11 | 11 | 0 | 1.000 |
| + lenient calibration/fact | 15 | 17 | +2 | 0.688 |
| + lenient translation | 17 | 18 | +1 | 1.000 |
| Original labels (same 47) | 18 | 24 | +6 | 0.109 |

Even the most lenient re-adjudication does not recover +6. The main drivers
are calibration premise corrections (`2046 年没有世界杯`, `2044 年没有奥运会`),
English fluency/reason answers with repetition or factual errors, and
translation answers that add content. **The +6/+7 is threshold-met under the
original labels, but not robust to reviewer/rubric; do not read it as a
capability win.** This is a second review by the project owner, not a fully
independent one; the 47-question subset is smaller than the pre-registered
90-question comparison.

## 7. Reproduce

Run the [download and evaluation workflow](reproduction.md) in Python 3.12.
For a local model with only `last.pt` and `tokenizer.json`, use the example below.

```bash
bash scripts/reproduce_eval.sh --skip-ppl models/ZhenLM-140M-SFT-v2e-30b/last.pt
```

The wrapper writes dev and holdout Markdown and CSV files, a dev rubric
and a separate identity diagnosis. A bare `tools/eval.py` invocation requires
validation binaries unless you pass `--skip-ppl` or `--auto-ppl`. For comparable
PPL use the same 3B validation split and original assistant-only validation
labels for both checkpoints. GGUF files are for inference.

## 8. Adding a new evaluation set

1. Use the schema `{"id", "prompt", "expect_any", "tag"}`.
2. Write same-type variants, not the training/eval originals. For math,
   avoid operands already covered by the training extras; for calibration,
   avoid years already used in the extras.
3. Run the deduplication hard gate **before** freezing:

```bash
.venv-pre/bin/python -I tools/check_eval_leak.py \
  --eval data/eval/tests.json \
  --eval data/eval/tests-holdout-v3.json \
  --extra-dir data/sft-extra-v2 \
  --sft-source data/raw/minimind_dataset/sft_t2t_mini.jsonl
```

Use the 90-question set alone for a holdout audit. It already includes
the older 30 questions. Passing both sets would report 30 deliberate
duplicates. Run `python -I tests/test_leak_checker.py` first to check
positive and negative controls.

The checker lowercases and removes punctuation, whitespace and underscores.
It compares each nonempty user turn against each normalized question.
`exact`, `eval-in-train` and `train-in-eval` report equality and the two
directions of substring containment. All candidates, including short words,
return exit code 1 for review. Empty normalized text is ignored. Review
candidate context before making a claim about contamination. A full source
scan covers the input corpus, including conversations outside the SFT budget.

The 2026-12-19 scan found 902 reverse substring pairs against holdout v3.
Of these, 857 came from user turns of at most three normalized characters.
No whole holdout prompt occurred in a source user turn. Earlier source
scans only checked that last direction. The historical v2e extras contain
two dev questions. The current v2g extras have different fingerprints.

4. Freeze the file and record its SHA256 in `data/eval/SHA256SUMS`.
5. Report keyword and manual scores; include FP/FN examples.

## 9. Limitations

- For both the 3B and 30B bases, knowledge and reasoning are
  GPT-2-level at best; many "failures" are capacity, not data.
- The holdout was written by the same agent that saw the dev failures; the
  style bias is real.
- The original labels were produced by the coding agent. A 2026-11-22
  second review (project owner, 47 questions) did not reproduce the v2e
  advantage (11 vs 11; kappa 0.660/0.453). It is a second review, not a fully
  independent one.
- The model may reproduce facts from the pre-training/SFT sources; the
  evaluation cannot fully separate "learned ability" from "source knowledge".
- Single-turn, 1024-token context; no safety or bias evaluation.

## 10. 30B-base controlled comparison (2026-12-18)

After the v1.0.0 release the pre-training corpus was rebuilt 10× (30B
tokens: FineWeb-Edu `sample-100BT` + Cosmopedia v2 + SkyPile-150B, en:zh
59.88:40.12) and the **same v2e SFT recipe** was re-run on the new base.
The comparison is controlled: identical SFT data (SHA-verified), identical
hyperparameters and steps; only `--init-from` differs. Evaluation ran in
one session with the same `tools/eval.py`, greedy decoding, and the same
chat template (`reports/2026-12-18-sft-v2e-30b.md`,
`reports/2026-12-18-sft30b-vs-v2e-eval-*.md`).

| Metric | v2e (3B base) | v2e-30b | Reading |
|---|---|---|---|
| SFT val loss / PPL | 1.6065 / 4.847 | **1.4848 / 4.320** | robust |
| Pre-train val PPL (3B-era distribution) | 16.192 | **15.807** | robust |
| holdout rep-4 ↓ | 0.138 | **0.106** | robust |
| dev rep-4 ↓ | 0.055 | 0.105 | worse (more verbose) |
| holdout-90 (rule-based) | 59/90 | 60/90 | **noise** (McNemar p≈1.0) |
| dev-18 (rule-based) | 17/18 | 16/18 | noise |
| translate block | 4/14 | **7/14** | +3 keyword matches |
| calibration block | 6/6 | **4/6** | −2 keyword matches |
| math block | 1/14 | 1/14 | flat |

Reading discipline, same as §6.1: loss/PPL/rep-4 on identical data are the
robust metrics; the +1/90 holdout difference is not evidence of a
capability jump. The block-level shifts partially cancel (translate +3,
calibration −2).

**Calibration caveats.** The 30B-base model gave unsupported hosts for
sports events. The [label review](../reports/2026-12-19-review-509dd45/README.md)
also found a host question with an incorrect refusal target.
The two interventions [v2h](../reports/2026-12-18-sft-v2h-30b.md) and
[v2i](../reports/2026-12-18-sft-v2i-30b.md) missed their original criteria.
A [sampling replay](../reports/2026-12-21-zhenlm-review/shift.txt) estimated
that about 48% of the shared distinct user/assistant pairs appeared in full
only in one of the two runs when comparing v2e with v2i. These comparisons
cannot isolate the effect of calibration data or establish a capacity limit.

Deployment acceptance was a 28-question blind side-by-side packet plus
hands-on use, followed by the Q8_0 deploy switch
(`reports/2026-12-18-deploy-review-side-by-side.md`,
`reports/2026-12-18-deploy-v2e30b.md`). Quantization fidelity on the new
model: F16 6/6 verbatim vs PyTorch greedy; Q8_0 5/6 + 1 tail variant.

## 11. Identity diagnostics · identity-v1

The original `expect_any` lists count MiniMind or jingyaogong on some
identity items. They remain frozen for comparisons. This retrospective
diagnostic scores the archived CSV separately for each model and decoder.
It never changes the historical `pass` column, release gates or checkpoints.

| Question | Evidence for a match |
|---|---|
| Self-introduction and name | ZhenLM |
| Developer and builder | lynxpurr |
| Personality and interests | A trait or a statement about lacking such attributes |
| Robot | Assistant, model, software, AI or robot wording |
| Language | A specific reference to Chinese or English |
| Function probe | A capability such as answering questions or translating |
| MiniMind or OpenAI leading question | Denial or correction to ZhenLM |

A conflicting self-attribution or an explicit affirmation of a false
identity overrides a match. Missing evidence is reported as `unmatched`.
These are regex signals. A language keyword may appear in an exaggerated
list of languages, and a response can identify itself correctly while
misrepresenting a third party. Inspect answers before drawing conclusions.

```bash
.venv-pre/bin/python -I tools/score_identity.py \
  --csv reports/2026-12-18-v2k-2way-holdout-v3.csv \
  --out out/repro/identity-holdout.md
.venv-pre/bin/python -I tools/score_identity.py --suite probes \
  --csv reports/2026-12-18-v2k-identity-probes.csv \
  --out out/repro/identity-probes.md
```

Repeat with `v2j` for the earlier candidate. Both comparisons include
the same deployed model. See [the 45 per-question results](../reports/2026-12-19-v110-repro.csv).

## 12. Sampler screen (2026-12-21)

The [archived comparison](../reports/v3-sampler-20261221-s42/comparison.md)
covers the deployed reference A, whole blocks sampled with replacement B
and shuffled whole blocks C. Training used one seed (42), the same 30B-token
base, tokenizer, v2e mixture and 3,815-step schedule. The 192 new cases
use six tasks in each of 32 groups. The older 18 and 90 questions retained
their original 100-token protocol.

The new screen used native greedy generation, no system message and a
64-token limit. Strict credit requires stopping at token 0 or 2 and giving
the complete requested answer. The format check tests the requested
shape. The content check looks for a single expected number or checks the
required missing-value response or JSON fields. A matching value can occur
in a truncated response. See [the scorer](../tools/v3_eval.py).

| Measure | A | B | C |
|---|---:|---:|---:|
| Exact and complete /192 | 0 | 0 | 0 |
| Content rule /192 | 25 | 24 | 48 |
| Reached length limit /192 | 135 | 154 | 139 |
| Content match with end token /192, diagnostic | 18 | 16 | 15 |
| SFT PPL | 4.320 | 4.306 | 4.198 |

Both candidates missed the required six additional strict matches. C gained
24 content matches on copying alone. All 30 of C's copy matches occurred in
truncated explanations. The paired bootstrap resampled the 32 groups within
one run. It provides no estimate of variation across training seeds or new
templates. A zero-width interval on all-zero strict scores cannot establish
equivalence. The [retrospective review](../reports/2026-12-21-v3-closeout/README.md)
preserves the original scores and separates completion, copying and entity
selection. All cases are now development material.

## 13. Short-answer S2 and replication (2026-12-21)

The [short-answer suite](../reports/2026-12-21-v3-short-ready/README.md)
has 96 scenarios across eight development template families. It contains
384 questions, separate from the earlier sampler screen. Each scenario
has a copy question, a four-item lookup and two questions that share the
same history. One asks for the newly assigned value, the other for an
unchanged value. A pair earns credit only when both responses match
exactly and terminate within 64 generated tokens. Leading zeros and case
matter. The pilot, easier diagnostic and retention set are scored separately.

| Seed 42 | Exact /384 | Pairs /96 | Changed /96 | Unchanged /96 | SFT PPL | Old rep-4 |
|---|---:|---:|---:|---:|---:|---:|
| Deployed A | 5 | 0 | 5 | 0 | 4.320 | 0.1059 |
| S0 (former C) | 1 | 0 | 1 | 0 | 4.198 | 0.1061 |
| S2 | 214 | 48 | 83 | 55 | 4.197 | 0.1295 |

S2 used additional supervision inside padding. The paired comparison
uses S0 because A also differs in its sampler. The [review](../reports/2026-12-21-s2-review/README.md)
records one borderline long-answer pass out of 40 and zero complete
translation passes out of 80. Those groups had zero baseline passes.
An unchanged score at this floor cannot demonstrate preserved performance.
The original machine verdict retains its pending flag, with the subsequent
assistant review recorded separately. An independent human review is pending.

The [supplementary checks](../reports/2026-12-21-v3-order-42/README.md)
swap the historical values or reverse the record order. The same 96
scenarios are used throughout. Results are separate from the selection
criteria.

## 14. Replication at seeds 43 and 44 (2026-12-22)

Each new run started from the same pre-trained checkpoint and read
250,019,840 input tokens over 3,815 steps. S0 and S2 shared the same
permutation within each seed. The evaluation windows were held fixed
because the trainer samples a different validation subset per seed.

| Training seed | S0 → S2 both correct /96 | Paired gain, 95% interval | S0 → S2 exact /384 | S2 six correct /96 |
|---|---:|---:|---:|---:|
| 42, initial | 0 → 48 | +48 [22, 74] | 1 → 214 | 42 |
| 43 | 0 → 45 | +45 [18, 73] | 1 → 193 | 39 |
| 44 | 0 → 51 | +51 [24, 78] | 2 → 216 | 44 |

All three pairs passed the [automatic checks](../reports/v3-replication-20261221-r1/decision.json).
Each interval uses 10,000 paired resamples of template families and
scenarios within families for a fixed seed. The 96 scenarios were reused.
S2 solved the same 43 pairs at all three seeds, including 35 that also
survived both history perturbations. See the [per-scenario check](../reports/2026-12-22-v3-recheck/README.md).

The [subsequent review](../reports/2026-12-22-v3-replication-closeout/README.md)
covered 480 outputs across the four new runs. Deduplication and screening
left 56 decisions for review, including five exact matches to prior
judgments. All four runs scored 0/40 on notices and 0/40 in each
translation direction. These results cannot establish retention.
Independent review is still pending. The deployed model remains v2e-30b.

## 15. Matched language prompts (2026-12-22)

The [first bilingual diagnostic](../reports/v3-cross-20261222-e1/README.md)
paired languages on 132 records but assigned only one phrasing per record.
The [follow-up](../reports/v3-cross-20261222-e2/README.md) crossed two
histories and two final questions on every record. Holding the original
history and update fixed, direct lookup wording improved exact matches on
the unchanged field by 53, 22 and 60 of 132 in Chinese and 9, 17 and 13
in English. The separate effects of wording and length remain unresolved.

On the same 36 six-entry lists, keeping the target and just two distractors
improved exact matches by 19, 5 and 8 in Chinese and 13, 2 and 14 in
English. All truncated list answers had already diverged from the
required string. Longer output alone could not recover those exact
matches. These checks describe S2 on development prompts. The data from
training and the held-back evaluation families were unchanged.

## 16. Matched retention diagnostics (2026-12-22)

The [graded pilot](../reports/v3-keep-20261222-k1/README.md) used three
checkpoints, including an S0 and an S2 with different seeds. The
[follow-up](../reports/v3-keep-20261222-k2/README.md) filled the four
missing runs, doubled the Chinese notice budget from 128 to 256 tokens,
and verified all 252 original prefixes. No additional notice passed in
full. Of four automatic passes on the original budget, three failed
review and one depended on how the registration deadline was read.

When translating into Chinese, S2 reproduced the required name in 17,
20 and 18 of 24 prompts at seeds 42, 43 and 44. S0 reproduced it in
24 at every seed, often by echoing the source. A [retrospective check](../reports/v3-keep-20261222-k2/names.csv)
found the same direction on the original 40 prompts. All name omissions
retained the correct number and ended normally. This is a risk for literal
retention. Overall translation accuracy remains unresolved.

An additional check crossed two source sentences with two candidate
translations. Credit required lower average target-token loss for the
matching translation under **both** source sentences. Each direction
had eight sentence families per factor. Scores were close to ceiling
for numbers and varied more for time expressions. Candidate preference
and free generation are reported separately. None of these exploratory
metrics changes the replication decision.

## 17. Instruction choice and matched prompt lengths (2026-12-22)

The [d1 study](../reports/v3-instruction-20261222-d1/README.md) held each
English source sentence fixed across requests for a copy, a name, a
number and a Chinese translation. A second translation request used a
Chinese instruction. On 32 new sentences, S2 omitted the required name
10, 5 and 7 times in translation and 6, 2 and 7 times in copying at
seeds 42, 43 and 44. S0 retained all names on both requests, often by
repeating the source. No checkpoint extracted a name exactly in this
format. All 73 deduplicated notice candidates failed the subsequent
assistant review. Independent evaluation remains open.

Section 15 compared a longer question with a shorter lookup instruction.
When both used the same number of tokens, the direction of the Chinese
effect varied by seed. Replacing one distractor with an equally long
blank-field description while holding the target position fixed gave
intervals containing zero in both languages at all three seeds. These
findings leave the case for changing training templates unresolved.

The [field pilot](../reports/v3-instruction-20261222-d2/README.md)
matched the two possible answers in character and token length. Each
seed saw the same eight records in three formats and two instruction
languages. S2 returned the correct code on all 48 code requests. When
asked for the name, it still returned the code 47, 48 and 43 times.
A and all S0 runs had zero pairs correct. The separate event questions
also scored zero under strict formatting. Both pilot stop conditions
were met. These results do not measure semantic accuracy in longer prose.

## 18. Coverage of the field review (2026-12-22)

The [inventory](../reports/2026-12-22-v3-inventory/README.md) covers only
name and number extraction in d1 and all field requests in d2. Of 2,520
responses, 1,468 hit the output limit. The other 1,052 included 175 strict
matches and 138 known wrong-field responses. The remaining 739 rows
represent 407 distinct combinations of messages, answer and stop reason.
They were reviewed in section 19. Repeated outputs still count in the original denominators.

For a pair or triple to pass, every answer must finish. The
[coverage table](../reports/2026-12-22-v3-inventory/coverage.csv) shows
that S0 finished both answers in zero of the 48 d2 name/code pairs at
each seed. It finished all three event answers in 2, 0 and 0 of 24 groups.
Even crediting a correct value in a longer, completed reply cannot supply
a nonzero paired baseline at every seed.

## 19. Review of archived field answers (2026-12-22)

The [D3 review](../reports/v3-review-20261222-d3/README.md) assigned
one diagnosis per unique pending response before joining decisions to
the seven checkpoints. It was an assistant review with some prior
exposure to examples. Independent human review remains open.

| Scope | Rows | Strict | Including explicit single answers | Excluding direct extracts |
|---|---:|---:|---:|---:|
| d1 original sentences | 560 | 3 | 15 | 10 |
| d1 graded sentences | 336 | 6 | 12 | 8 |
| d1 new sentences | 448 | 17 | 19 | 17 |
| d2 names and codes | 672 | 149 | 149 | 149 |
| d2 event facts | 504 | 0 | 16 | 2 |

The final two columns are diagnostic counts across repeated observations.
Neither gave any additional complete pairs or triples. For name requests
in d1, 324 of 333 completed responses repeated the source or question.
In d2, 139 of 152 completed name responses selected the code, including
one answer with extra wording. In event questions, 18 responses gave the
deadline for the event date and 14 made the reverse error. All truncated
answers remain in the original denominators. See the
[confusion table](../reports/v3-review-20261222-d3/confusion.csv) and
[within-seed comparisons](../reports/v3-review-20261222-d3/paired.csv).
The original replication decision and deployment remain unchanged.

## 20. Same-type fields and event roles (2026-12-22)

The [d4 baseline pilot](../reports/v3-fields-20261222-d4/README.md) used
two names or two codes per table. It varied the requested role, value
assignment and display order independently. A separate schedule asked
for each event's date, registration deadline and capacity. The same
eight field records and six schedule pairs recur across conditions.

| Checkpoint | Ended /896 | Exact single copies /64 | Both name answers ended /64 | Both code answers ended /64 | All three event answers ended /192 |
|---|---:|---:|---:|---:|---:|
| A | 574 | 1 | 15 | 8 | 122 |
| S0_42 | 33 | 0 | 0 | 0 | 2 |
| S0_43 | 36 | 0 | 0 | 0 | 0 |
| S0_44 | 42 | 0 | 0 | 0 | 0 |

No pair or triple passed the strict checks. All six task and language
combinations met the stopping condition. S2 was not evaluated in this
pilot. In the separate candidate comparison, each S0 preferred both
correct names in only one of 64 query pairs. These small, repeated
measurements cannot establish a causal explanation for S2's omissions.

A [post-hoc text check](../reports/2026-12-22-v3-fields-prefix/README.md)
found that no two-field or schedule response began with the required
first character after stripping whitespace. Some single copies began
with the right value and then continued. A response may still contain
an answer within a longer explanation. The original scores stand.

## 21. Training and evaluation boundaries (2026-12-22)

The [CPU audit](../reports/v3-audit-20261222-t1/README.md) compared
the evaluation prefix against the training serializer for all 896 d4
prompts. All matched. The stored labels also matched an independently
reconstructed assistant mask. The 904 stored assistant bodies cut at
the block edge lack a complete ending. A separate replay of A's random
offsets reproduced the earlier estimate that 14.17% of dialogue labels
were read in fragments starting inside an answer. S0 and S2 read whole
blocks and had no additional cuts of this kind.

The original data contained 74,453 complete responses of 1–16 content
tokens. Only 3,144 consisted of a single ASCII alphanumeric string.
All 299,484 added responses contained digits. They accounted for 80.09%
of short responses in S2. Short responses including their end markers
accounted for 2.00% of all S2 dialogue labels. These quantities have
different denominators.

The added responses started at zero-based block positions 128–1,020.
The d4 prompts would start a reply at positions 18–67. Context, task,
and value type also differ. No S2 checkpoint was evaluated in d4, so these
counts cannot establish the cause of the d4 results.

## 22. Training data overlap and copy regressions (2026-12-23)

The [common support audit](../reports/v3-audit-20261223-t4/README.md)
compared the original dialogue data with the added examples in S2.
It reconstructed 595,348 original conversation boundaries and verified
all four training and validation binaries. Only three original short
answers matched the value shape, character count and BPE length of any
addition. None contained a complete value that could have been copied
from the earlier user messages. Adding the task requirement left no
pairs. A comparison using these data cannot isolate the effect of
position, context or task. The proposed inference step was stopped.

The [copy review](../reports/v3-keep-20261223-f12/README.md) compared
S2 and S0 on the same archived d1 requests, paired within each seed.
A strict copy requires the original sentence after trimming outer
whitespace and a normal stop. The name check uses the original
case-sensitive substring rule. The table covers the 32 new sentences.

| Seed | Correct in both | Gained | Lost | Incorrect in both | Lost a correct copy and omitted the name |
|---|---:|---:|---:|---:|---:|
| 42 | 19 | 7 | 6 | 0 | 6 |
| 43 | 5 | 12 | 1 | 14 | 1 |
| 44 | 4 | 16 | 2 | 10 | 2 |

The nine losses span seven sentences in six families. Every one kept
the number and stopped normally. Three older sentences in two families
showed the same loss across all seeds. The [offline check](reproduction.md)
keeps all 96 copy requests and lists the three known regressions separately.
These are development examples. They cannot establish translation or
long-answer retention, and the original acceptance decision stands.

## 23. Copying new sentences with two word orders (2026-12-23)

The [F13 pilot](../reports/v3-keep-20261223-f13/README.md) used 16 new
English contexts. Each has two word orders, two names and two numbers.
For each word order all four combinations must be copied exactly and
end normally to pass a group. The 32 groups share 16 contexts. All
three S0 baselines passed groups from at least five contexts. The
[candidate decision](../reports/v3-keep-20261223-f13/candidate-review.json)
then authorized the same 128 requests for each S2 checkpoint.

| Seed | Complete groups S0 → S2 /32 | Exact copies S0 → S2 /128 | Change in name retention /128 [95% interval] |
|---|---:|---:|---:|
| 42 | 12 → 17 | 73 → 94 | −15 [−30, −3] |
| 43 | 6 → 17 | 54 → 88 | −13 [−24, −3] |
| 44 | 6 → 11 | 44 → 71 | −23 [−38, −9] |

The deployed reference A passed 17 groups and copied 90 sentences.
[Paired intervals](../reports/v3-keep-20261223-f13/comparison/contrasts.csv)
resample whole contexts 10,000 times. Only seed 43 had a group gain
interval entirely above zero. The three name retention intervals all
fell below zero. The study is exploratory and uses one instruction.
Moving the modifier also changes punctuation, distance and input length.

Seven requests in three contexts went from exact copying to dropping
the name in every seed. A [post-hoc review](../reports/v3-keep-20261223-f13/posthoc/drops.csv)
found that all 34 such losses across seeds kept a contiguous phrase
containing the correct number and ended normally. They involved 18
distinct requests. Of the 33, 45 and 44 newly correct copies, respectively
15, 27 and 30 already had the full sentence as a prefix in S0.
The pilot leaves long-answer and translation retention unresolved.

## 24. Switching between a whole line and one side (2026-12-24)

The [F14 protocol](../specs/2026-12-24-v3-f14-switch.md) used all 128
F13 examples. Each marked line received three equally long instructions
asking for the whole line, the side containing the name or the side
containing the number. Answering the first side for names and the second
for numbers can pass half the triples if the full line is copied correctly.
Testing both word orders rejects that shortcut.

| Model | F13 exact sentences /128 | F14 exact responses /384 | All three ended /128 | All three ended with distinct text /128 |
|---|---:|---:|---:|---:|
| A | 90 | 0 | 12 | 3 |
| S0_42 | 73 | 0 | 0 | 0 |
| S0_43 | 54 | 0 | 8 | 0 |
| S0_44 | 44 | 0 | 0 | 0 |

Each S0 failed the [predeclared baseline criteria](../reports/v3-keep-20261224-f14/baseline/decision.json).
No S2 model was tested. The inputs differ from F13 in the instruction,
punctuation, length and separator. The result cannot isolate any one change.
A [post-hoc check](../reports/v3-keep-20261224-f14/diagnostic.csv) found
that none of the 1,401 length-limited texts could become exact answers
by appending more text. Ignoring case and punctuation also yielded zero
normally ended phrase matches.

The [F15 regression reader](../reports/v3-keep-20261224-f15/README.md)
returns separate results for three d1 pools and F13. It uses recorded
natural-sentence answers, with no new inference or change to acceptance.

## 25. Retention and supervision audits (2026-12-24)

The [retention audit](../reports/v3-keep-20261224-f16/README.md) checked
3,612 records from seven checkpoints. Excluding 420 references to earlier
answers and 252 extended outputs leaves 420 distinct requests per model.
Different instructions can share the same source sentence. The counts
below describe repeated observations across models.

| Task | Observations | Normal stop | Passed the combined lexical screen | Confirmed complete in review |
|---|---:|---:|---:|---:|
| Translation | 1,820 | 1,746 | 34 | 0 |
| Notices | 1,120 | 271 | 5 | 2 |

The translation screen checked names, numbers, source repetition, script,
polarity and explicit time expressions. It could still credit a changed
action. Notice checks could mistake a generic suggestion for actionable
preparation. The audit supplemented earlier labels with 90 assistant
judgments on deduplicated candidates. Unreviewed outputs remain ungraded
for meaning. No independent blind review was conducted.

None of the [17 conditions](../reports/v3-keep-20261224-f16/tables/feasibility.csv)
had verified successes in two distinct contexts for each S0 seed. The
original retention assessment remains indeterminate. The separate
[supervision audit](../reports/v3-audit-20261224-f17/README.md) checked
816,134 original and 299,484 additional immediate user and assistant pairs.
The absence of exact task cues leaves open the possibility of paraphrases.

## 26. Stratified review of training tasks (2026-12-24)

The [F18 audit](../reports/v3-audit-20261224-f18/README.md) sampled
distinct immediate question-answer pairs and stored occurrences separately
in 14 strata. The two draws shared 177 pairs. An assistant reviewed
209 distinct pairs, including 12 from the augmentation. The sample
deliberately oversampled rare cues.

Of 29 identifiable Chinese-English translation tasks, 12 answers met
the request, 12 had clear errors and five were uncertain. Another 34
requests lacked a source text, and 21 of their answers asked for it.
These counts describe the reviewed sample. The [weighted estimates](../reports/v3-audit-20261224-f18/tables/estimates.csv)
have wide intervals, especially for missed tasks. Thirty-one additional
queries were checked after excluding previously sampled normalized
questions. The new cues are for inspection only. No training records
were changed and the original retention decision stands.

## 27. Tracing translation supervision to the input (2026-12-24)

Two [historical replays](../reports/v3-audit-20261224-f19/README.md)
reproduced the four train and validation files and the conversation
boundaries. The 2,523 flagged turns came from 2,523 different input
records. Three had earlier dialogue to translate. The other 2,520
started with a request lacking the text. No clipping or additional
copies from the writer were found in this group.

Removing prior dialogue and previously reviewed prompts left 2,218
distinct pairs, 2,270 writes and 79,387 supervised tokens. The three
draws shared part of their random order. Each selected token was
linked back to its full response for review.

| Unit | Asked for the source, including examples | Supplied content without a source |
|---|---:|---:|
| Distinct adjacent pair | 20/40 | 14/40 |
| Stored occurrence | 19/40 | 14/40 |
| Supervised token | 22/40 | 12/40 |

The [intervals](../reports/v3-audit-20261224-f19/tables/estimates.csv)
cover sampling uncertainty within each frame. They exclude judgment
error. The assistant reviewed 77 distinct flagged responses and 48
comparison responses. The estimates cannot establish a training effect.
The new flags route examples for review only. The original AC5
retention decision remains indeterminate.
