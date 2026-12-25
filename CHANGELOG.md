# Changelog

> Historical commit messages use `day-N` labels and may contain preliminary
> claims; see [HISTORY.md](HISTORY.md) for the corrections.

All notable changes and results of `pretrain-lab` are recorded here.
The project follows a "evidence first" convention: every run has a summary
(`.md`), a curve (`.csv`), and a raw log (`.log`) under `reports/`.

> [v1.1.0 release notes](docs/release-notes-v1.1.0.md) · [v1.0.0 archive](docs/release-notes-v1.0.0.md)

## [Unreleased]

The [v3 study overview](specs/2026-12-23-v3-integration.md) links the
training changes, evaluation decisions and remaining tasks. The
[archive check](docs/reproduction.md#verify-the-v3-research-archive)
verifies 30 inventories and the three original training protocols
without model weights. The released checkpoint remains v2e-30b.

### Local evaluation (2026-12-24)

- [Traced translation requests to the original records](reports/v3-audit-20261224-f19/README.md).
  Reproduced the historical files and checked all 595,348 conversation
  boundaries. Added read-only review flags and compared samples of
  distinct pairs, stored occurrences and supervised tokens.

- [Reviewed training examples](reports/v3-audit-20261224-f18/README.md)
  using separate draws over distinct pairs and stored occurrences.
  Added supplemental checks for missed tasks and absent translation
  sources. Private examples and row-level decisions remain local.
- [Audited notice and translation retention](reports/v3-keep-20261224-f16/README.md)
  across 3,612 archived observations. Separated repeated references,
  extended outputs and conflicting tense examples. None of the 17 conditions
  supported a cross-context acceptance baseline.
- [Checked the corresponding training cues](reports/v3-audit-20261224-f17/README.md)
  in original and added dialogues. Included an independent check of the
  original pair boundaries. No new inference or training was performed.
- Completed the [F14 switching baseline](reports/v3-keep-20261224-f14/README.md).
  No exact answers were observed across 1,536 requests. The protocol stopped
  the comparison before candidate inference.
- Added a [paired copy regression reader](tools/copy_regression.py) for
  existing d1 and F13 outputs. It verifies the candidate identity across
  the two files, checks the paired S0 seed and reports the four pools separately.
  No training or deployment changes.

### Local evaluation (2026-12-23)

- Ran a [sentence copying pilot](reports/v3-keep-20261223-f13/README.md)
  with 16 new contexts and seven existing checkpoints. Exact copying
  improved in all three paired runs. Name retention fell in all three.
  Added a two-stage evaluation, negative controls and CPU archive replay.
  The original retention decision and deployed checkpoint are unchanged.

- Reconstructed conversation boundaries in the [training-data audit](reports/v3-audit-20261223-t4/README.md).
  No comparable short answers remained after matching the task and value
  requirements. Stopped the proposed comparison.
- [Reviewed copy regressions](reports/v3-keep-20261223-f12/README.md)
  on archived answers and added an [offline check](tools/short_copy_regression.py)
  for all 96 copy requests. Three older cases lost the name across all
  three seeds. No new model runs or release changes.

### Local evaluation (2026-12-22)

- [Audited SFT supervision](reports/v3-audit-20261222-t1/README.md) from
  packed input through sampling. Reproduced the historical files,
  reconciled the old metadata overcount and verified all 896 d4
  evaluation prefixes. No checkpoint or deployment changes.
- Ran the [same-type field and event pilot](reports/v3-fields-20261222-d4/README.md)
  on four baseline checkpoints. No complete pair or triple passed
  strict scoring. Stopped before candidate evaluation and added
  [response prefix checks](reports/2026-12-22-v3-fields-prefix/README.md).
- [Reviewed the archived field responses](reports/v3-review-20261222-d3/README.md)
  and added CPU checks for anonymization, label integrity and paired
  resampling. The review found 36 more explicit single answers across
  2,520 rows and no additional complete pairs or triples.
- Completed the [field-selection pilot](reports/v3-instruction-20261222-d2/README.md).
  All three S2 runs returned the requested codes, but often returned the
  same codes when asked for names. Both pilot stop conditions were met.
  Added a [reproducible inventory](reports/2026-12-22-v3-inventory/README.md)
  of response coverage and the review workload.
- [Tested instruction choice and matched prompt lengths](reports/v3-instruction-20261222-d1/README.md)
  with the existing checkpoints. S2 sometimes omitted names when asked
  to copy the input as well as when asked to translate it. Matched-length
  comparisons did not establish a consistent wording advantage.
- Completed [paired replication](reports/2026-12-22-v3-replication-closeout/README.md)
  at seeds 43 and 44. Gains on the original 96 scenarios were 45 and
  51 pairs. The original retention checks were inconclusive. Kept v2e-30b.
- [Verified the checkpoints and rebuilt the reports](reports/2026-12-22-v3-recheck/README.md)
  from the frozen runs. Added within-record language comparisons and
  matched retention diagnostics across seeds.

### Local experiments and tooling (2026-12-21)

- Added short-answer supervision in trailing padding while preserving the
  original labels. [S2 at seed 42](reports/2026-12-21-s2-review/README.md)
  qualified for replication. The reference remains v2e-30b.
- Started paired S0/S2 runs with seeds 43 and 44, plus separate
  [history checks](reports/2026-12-21-v3-order-42/README.md) for changed
  values and reordered records.
- Completed a [three-way sampler comparison](reports/2026-12-21-v3-closeout/README.md)
  on the 30B-token base. Both candidates missed the strict-output target.
  The v1.1.0 artifacts and deployment remain unchanged.
- Added whole-block sampling with or without replacement, atomic SFT
  checkpoints, resume checks for data and schedules, and separate LoRA
  training and merged artifacts. Random offsets remain the default.
- Fixed source attribution and supervised-label counts for new builds.
  New HF exports stop at token 0 or 2. Use `--legacy-eos` to reproduce the
  original generation metadata.
- Added 192 diagnostic cases, per-answer JSONL logs, paired comparison
  and CPU regressions. The 18 and 90 historical questions retain their
  original scoring rules.

## [1.1.0] — 30B re-train, deploy switch, HF publication (2026-12-18)

### Reproduction and verification (2026-12-19)

- Corrected the Q8_0 digest in `RELEASE_SHA256SUMS`. The verifier now
  checks the inventory and the v2e-30b staging directories, with separate
  modes for downloads and the five archived v1.0.0 files.
- The evaluation launcher uses the tokenizer beside the checkpoint and
  reports skipped PPL when the validation splits are absent. Both paths
  reproduced all 108 archived answers. A separate identity-v1 report
  preserves the original keyword scores.
- The source checker now reports reverse substring matches per user turn.
  [Verification and review](reports/2026-12-19-v110-repro.md) includes
  the overlap counts and retrospective identity results.
- Aligned the local demo with port 11434 and the 30B-base Q8_0 model.
  Added an isolated replay of the historical v2e data, pinned 30B shard
  hashes, the PyArrow dependency and CPU regression tests.

### Added
- Manifest-driven data pipeline: `data/manifests/zhenlm-140m-30b.json`
  (98 files / 166.5 GB, per-file revision + LFS SHA-256, receipt 98/98 ok),
  `tools/download_manifest.py` (resume + verification), and manifest mode in
  `tools/build_shards.py` (weighted multi-source deficit scheduler, per-source
  val split, cross-dump dedup).
- v2 30B-token pre-training corpus build: FineWeb-Edu `sample-100BT` (35
  files) + Cosmopedia v2 (18 files) + SkyPile-150B (45 files), en:zh
  59.88:40.12; attempt 1 (ratio FAIL: SkyPile source exhausted, 13.40%
  cross-dump dedup) rejected per frozen spec and deleted; attempt 2 PASS.
- 30B pre-training run: 457,764 steps / 30,000,000,000 tokens / 6.83 days /
  0 interruptions, val loss 2.7868 (`reports/2026-12-11-zhenlm-140m-30b.md`).
- Controlled SFT comparison on the 30B base (only `--init-from` differs;
  G1–G4 all PASS per frozen spec): SFT val 1.4848 vs 1.6065, holdout rep-4
  0.106 vs 0.138, translation 7/14 vs 4/14, **calibration 4/6 vs 6/6**,
  math 1/14 flat; holdout-90 60 vs 59 is noise (McNemar p≈1.0)
  (`reports/2026-12-18-sft-v2e-30b.md`).
- Two calibration-fix rounds, both FAIL and kept as negative results:
  v2h exposure upweighting (over-refusal spillover, 56/90) and v2i targeted
  contrast pairs (calibration 5/6 but net −5). Conclusion: at 140M,
  calibration fixes are zero-sum; no third round.
- Two identity-rewrite rounds (v2j source-surgery + 45 additions; v2k with
  98 Qwen/Alibaba self-claim dialogs dropped and 53 additions), both FAIL
  per frozen gates and kept as negative results. Behavioral outcome of v2k:
  false self-identity claims (minimind/Qwen/Alibaba) eliminated across all
  118 measured questions and translate 8/14 (best ever), but G1 5/10 (2
  residual false claims) and identity 2/5 under stale minimind-era eval
  keywords (diagnostic re-score 4/5). Identity line closed at two rounds
  (`reports/2026-12-18-sft-v2j-30b.md`, `...-sft-v2k-30b.md`).
- `tools/chat_pt.py`: terminal chat with any `.pt` checkpoint (same template
  as eval; `--temperature 0` for greedy reproduction).
- Hugging Face publication of the deployed model:
  [`lynxpurr/ZhenLM-140M-SFT-v2e-30b`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b)
  (safetensors + `last.pt` for eval reproduction + model card + NOTICE with
  SkyPile Skywork Community License / ODC-BY attributions) and
  [`...-30b-GGUF`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b-GGUF)
  (Q8_0 + F16 + Modelfiles). Anonymous download verified (byte-exact,
  SHA256 match; `reports/2026-12-18-hf-release-v2e30b.md`).

### Changed
- **Deployment default switched** from `zhenlm-140m-sft-v2e-q8` (3B base) to
  **`zhenlm-140m-sft-v2e-30b-q8`** (Q8_0, 166 MiB); F16 tag and all v2e tags
  kept, rollback < 1 min. Fidelity: F16 6/6 verbatim vs PyTorch greedy, Q8
  5/6 + 1 tail variant (`reports/2026-12-18-deploy-v2e30b.md`).
- Root `NOTICE` and `data/LICENSE` now list all four upstream datasets,
  including Cosmopedia v2 (ODC-BY) and SkyPile-150B (Skywork Community
  License).
- `README.md` / `README.zh.md`, `MODEL_CARD.md` / `MODEL_CARD.en.md`,
  `RELEASE_SHA256SUMS`, `docs/evaluation.md` §10, `HISTORY.md` refreshed for
  the 30B line; `scripts/download_model.sh` and `scripts/reproduce_eval.sh`
  default to the v2e-30b artifacts (v2e remains available via env override /
  argument).
- `CITATION.cff` version 1.1.0.

### Known issues
- The 30B model fabricates future-event specifics (2034/2044 Olympics host
  cities) where v2e refused — documented in the model card; capacity-level
  trade-off, not fixed at this scale.
- Self-identification is unreliable: Chinese → "minimind", English → false
  "Qwen / Alibaba Cloud" claims (measured 2026-12-18; disclosed on the HF
  model card). Two identity-rewrite rounds failed their gates; the root
  causes need capacity or preference training.

## [1.0.0] — public release (2026-11-22)

### Added
- `LICENSE` (Apache-2.0) · `NOTICE` (data/reference attributions) ·
  `CITATION.cff` · `CHANGELOG.md`.
- English `README.md` and Chinese `README.zh.md`; `docs/` quickstart,
  reproduction, evaluation, architecture, and FAQ pages.
- `requirements.txt` and `scripts/` for setup, data download, model
  download, demo, and evaluation.
- v2e Hugging Face export (fp16) and a standalone Q8_0 GGUF file.
- Per-item manual labels for the 90-question holdout
  (`reports/2026-11-21-holdout-v3-manual-labels.csv`, 900 rows) and a
  re-scoring/McNemar audit (`reports/2026-11-21-manual-labels-audit.md`).
- `HISTORY.md`: a correction table for old commit-message claims (day labels,
  +6, "five criteria", dedup, "hand-written", deployment).
- Lightweight CI: evaluation-set schema checks, leak-checker positive
  control, local link check, and `compileall`.
- A blinded second-review kit (`tools/build_review_kit.py`), an interactive
  labeler (`tools/label_review.py`), and an agreement scorer
  (`tools/score_review.py`) for a 47-question subset (94 answers).

### Changed
- Reader-facing docs are separated from the internal process record; the
  process record is kept local and is not part of the public repository.
- The local agent skill (`.zcode/skills/pretrain-lab/`) is untracked and
  gitignored; it remains a local-only private file. Git history is not
  rewritten, so the file is still visible in earlier commits.
- The Hugging Face quickstart snippets now pass the tokenizer output
  (`BatchEncoding`) to `generate(**inputs)` correctly for transformers 5.x;
  the example prompt uses a short factual question to avoid the known
  "minimind" identity artifact.
- Public wording downgraded: under the original labels, v2e vs v2 meets the
  pre-registered threshold (audit +6; re-judgment +7) but is **not
  statistically significant** (McNemar p=0.0923; 95% CI [0.000, 0.156]); the
  advantage is concentrated in English fluency.
- A 2026-11-22 second review of a 47-question subset did **not** reproduce the
  advantage: v2e 11 vs v2 11 (kappa 0.660/0.453; paired p=1.000). The +6/+7
  is threshold-met under the original labels but rubric-sensitive. See
  `docs/evaluation.md` §6.1.
- Public model family renamed to **ZhenLM-140M** (Zhen = 真, true/honest);
  the deployed variant is **ZhenLM-140M-SFT-v2e** (Ollama
  `zhenlm-140m-sft-v2e-q8`). Historical reports keep the old
  `pretrain-lab-*` artifact names; SHA256 values are unchanged.
- Public docs use dates; no day/duration selling points; AI disclosure is one
  Implementation note. Historical commit messages are not rewritten (see
  HISTORY.md). The repository is pushed; the remote README is current.

## Project complete — 2026-11-20 (follow-up 2026-11-21)

### Model
- **137,847,552-parameter** decoder-only Transformer: d_model 768, 16 layers,
  12 heads, RoPE + RMSNorm + SwiGLU + tied embeddings, 32k BPE, context 1024.
- Pre-trained on **3.0B tokens** (English 60% FineWeb-Edu / Chinese 40%
  minimind) for 16h07m41s on one RTX 5070 Ti 16GB; validation loss 2.7709.
- SFT: 250M tokens, assistant-only mask, six full-parameter variants
  (v1, v2, v2b, v2c, v2d, v2e). Deployed model: **v2e** (val 1.6065,
  repetition-4 0.055, dev 17/18 with 2 known residues, clean subset 15/16).
- LoRA ablations: r=8 (1.20% trainable), r=12 (1.79%), and r=12 for
  2 epochs (val 1.7921). None deployed: rank and epochs each buy only
  −0.020 / −0.013 validation loss versus full fine-tuning.

### Evaluation
> **2026-11-22 correction**: the +6/+7 is threshold-met under the original
> labels; a strict 47-question second review gives v2e 11 vs v2 11
> (kappa 0.660/0.453). The calibration "✓" is rubric-sensitive. See
> `docs/evaluation.md` §6.1.

- Dev set: 18 questions / 13 tags; holdout v2: 30 questions; holdout v3:
  **90 questions** with math (14), translation (14), and calibration (6)
  capability blocks; three-layer bidirectional deduplication with 0 hits.
- 90-question manual calibration: base 12, v1 47, v2 47, v2b 44, v2c 45,
  v2d 48, **v2e 53**, LoRA r8 43, r12 42, r12-2ep 48.
- Capability verdicts: math **0–3/14 (✗, lookup-table not arithmetic)**;
  translation **0–5/14 (✗, sentence-pattern level)**; calibration
  **5–6/6 under the original lenient labels; 1–3/6 under a strict second
  review (rubric-sensitive)**.
- v2e vs v2: **+6/90 under the original labels**, meeting the pre-registered
  threshold (≥5); the earlier 30-question "no difference" was underpowered.
  The 47-question second review did not reproduce it (11 vs 11).
- Quantization: Q4_K_M is **not faithful** for v2e (math 42→72, translation
  reverts); Q8_0 is the deployment default; F16 is bit-for-bit faithful in
  the 5/5 spot check.

### Deployment
- GGUF F16 312MB / Q8_0 174MB; Ollama model **ZhenLM-140M-SFT-v2e-q8**
  (originally deployed as `pretrain-lab-sft-v2e-q8`); zero-dependency local
  chat page on port 7860 (default temperature 0.3).

### Evidence
- 118 files under `reports/`, including day-by-day summaries, raw logs,
  loss curves, evaluation CSVs, holdout audits, and reproducibility checks.
- Data/checkpoint SHA256 fingerprints in `data/PROVENANCE.md` and
  `SHA256SUMS`; bit-for-bit v2e data rebuild (4/4) and byte-identical
  18/18 evaluation rows verified on 2026-11-20.

## Timeline

| Date | Milestone |
|---|---|
| 2026-11-18 | Environment, self-contained model implementation, char-level 20M loop, 32k BPE, 3B memmap shards, 140M probe (52,250 tok/s, gate ① PASS) |
| 2026-11-18 → 11-19 | 140M × 3B pre-training, 16h07m, val 2.7709 |
| 2026-11-19 | SFT v1 + evaluation framework; gate ② not triggered |
| 2026-11-19 | SFT v2/v2b, LoRA r8, GGUF/Ollama demo |
| 2026-11-19 → 11-20 | SFT v2c/v2d/v2e data iterations; evaluation contamination found and removed |
| 2026-11-20 | Deploy v2e-q8; final checks (reproducibility, 30-question holdout, LoRA r12) |
| 2026-11-20 | Deduplication false-negative fix; holdout v2 |
| 2026-11-21 | 90-question holdout, LoRA 2 epochs, language-split validation |

See [REPORT.md](REPORT.md) for the full narrative and
[reports/](reports/) for the evidence.
