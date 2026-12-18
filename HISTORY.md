# Historical notes

This repository keeps its full commit history, including the original
day-by-day development log. Commit messages are chronological records; they
are not rewritten when later evidence changes a conclusion. The
authoritative results are in [REPORT.md](REPORT.md),
[docs/evaluation.md](docs/evaluation.md), and the model card.

## Day labels and dates

`day-N` in early commit messages is the original plan unit, not a calendar
day. The plan dates shifted during the project; the work was executed on
2026-11-18 → 11-20. Public docs use dates, not day numbers.

## Corrections to early claims

| Early commit message | Final reading |
|---|---|
| `day-12: ... 53 vs 47 达显著阈值` | Audit +6; per-item re-judgment 52 vs 45 (+7); paired McNemar **p=0.0923**, bootstrap 95% CI [0.000, 0.156] → **not significant at 0.05**. A 2026-11-22 second review of a 47-question subset **did not reproduce the advantage** (v2e 11 vs v2 11; kappa 0.660/0.453). See REPORT §13/§13.1 and `docs/evaluation.md` §6.1. |
| `day-8: v2e ... 五项判据全过` | Dev-set literal reading. The Day 11 recheck found 2 residual contamination cases (v2e 17/18 with 2 residues; clean subset 15/16); math/translation do not generalize on the holdout. See REPORT §5.1/§5.2. |
| `day-8: ... 去污后 0 撞车 / 干净` | The first checker had a `len(prompt) >= 8` false negative; the corrected checker and 90-question holdout are authoritative. See `reports/2026-11-20-eval-leak-recheck.md`. |
| `day-1/0: 手写 model.py / A 手写为主` | Final public wording: **self-contained implementation, AI-assisted, human-verified**. See the Implementation note in README.md. |
| `day-8/10: 部署切 v2 / v2e` | Deployment mentions are chronological: v2e-q8 (2026-11-20) → **v2e-30b-q8** (2026-12-18, current). |
| `init: original plan / internal project references` | `day-N` is the original plan unit; internal planning references are kept for provenance, not public entry points. |
| `pretrain-lab-140m-sft-v2e` / `pretrain-lab-sft-v2e-q8` | Public model family renamed to **ZhenLM-140M** on 2026-11-22 (`ZhenLM-140M-SFT-v2e`; Ollama `zhenlm-140m-sft-v2e-q8`). Artifact SHA256 values and historical reports are unchanged. |

## What is not affected

The model artifacts, evaluation sets, 900 per-item labels, and the final
deployment are unchanged. The public model family was renamed to
**ZhenLM-140M** on 2026-11-22; artifact bytes/SHA256 are unchanged. This file
only explains how to read old commit messages and artifact names; it does not
change the results.

## 2026-12-10 → 12-18: the 30B upgrade

A second training cycle after the v1.0.0 release (evidence:
`reports/2026-12-*.md`, summary in CHANGELOG [1.1.0]):

- Manifest-driven data pipeline (98 files / 166.5 GB; `download_manifest.py`
  + manifest mode in `build_shards.py`). Attempt 1 of the 30B build failed
  the frozen en:zh ratio gate (SkyPile exhausted after 13.4% cross-dump
  dedup) and was deleted after its metadata was archived; the PASS build is
  `data/shards-zhenlm-140m-30b-v2/`.
- 30B-token pre-training: 6.83 d, 0 interruptions, val 2.7868 on the new
  mixture's held-out split — **not comparable** to the 3B-era 2.7709
  (different data distribution).
- Controlled SFT comparison (only the base differs): robust gains in
  loss/PPL/rep-4; holdout-90 +1 is noise; translate +3, **calibration −2**,
  math flat. Two calibration-fix rounds failed (zero-sum at 140M). See
  `docs/evaluation.md` §10.
- Deployment default switched to `zhenlm-140m-sft-v2e-30b-q8`; all v2e
  Ollama tags kept for rollback.
- HF publication: `lynxpurr/ZhenLM-140M-SFT-v2e-30b` and `...-30b-GGUF`,
  anonymously verified (byte-exact download). Repo façade refreshed to
  1.1.0 (NOTICE/data/LICENSE upstream attributions incl. SkyPile Skywork
  Community License; README/MODEL_CARD/RELEASE_SHA256SUMS/scripts).
- Identity-rewrite line (same day): v2j + v2k rounds, both FAIL per frozen
  gates, closed at two rounds. Notable findings: false Qwen/Alibaba
  self-claims in English on the deployed model (disclosed on the HF card);
  v2k eliminated all false identity claims across 118 measured questions
  with zero capability regressions but missed the positive-identification
  keyword gates.