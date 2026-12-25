# Reproducing ZhenLM-140M v1.1.0

To run **v2e-30b** on the released checkpoint, start with section 1.
Sections 2–5 describe a full rebuild. Use a fresh clone with Git history
for training. Run all commands from the repository root in Bash.

| Stage | Inputs | Reference result |
|---|---|---|
| Question sets | Released `last.pt` and `tokenizer.json` | Dev 16/18, holdout 60/90, rep-4 0.106 |
| Perplexity | Original 3B validation split plus SFT validation inputs and labels | Pre-training PPL 15.807, assistant-only SFT PPL 4.320 |
| Shared SFT data | Original 3B shards, minimind_dataset, historical v2e extras | 250,001,408 tokens, 244,142 blocks |
| Current base | 30B-token mixture, same tokenizer | 457,764 steps, loss 2.7868 on the new split |
| Current SFT | Current base and shared v2e mix | 3,815 steps, SFT val loss 1.4848 |

The reference machine used Python 3.12.13, PyTorch 2.11.0+cu128 and one
RTX 5070 Ti with 16 GB VRAM. Allow roughly **300 GB of free disk** for
a rebuild with rolling checkpoints. The original inputs take 37.9 GB and
the additional 98 files take 166.5 GB. The two sets of shards take roughly
66 GB combined. Full pre-training took 6.83 days, followed by 79 minutes
of SFT. Keep extra space if retaining more checkpoints.

## 1. Released model and evaluation

```bash
git clone https://github.com/lynxpurr/pretrain-lab.git
cd pretrain-lab
bash scripts/setup.sh
export PATH="$PWD/.venv-pre/bin:$PATH"
bash scripts/download_model.sh
bash scripts/reproduce_eval.sh models/ZhenLM-140M-SFT-v2e-30b/last.pt
```

The [quick start](quickstart.md) covers the chat page and Transformers.
The download script uses the `hf` CLI installed by setup. The evaluation
launcher uses `out/sft-v2e-30b/last.pt` first when no path is supplied, then
the downloaded checkpoint. It looks for `tokenizer.json` alongside the
checkpoint, then under `data/tokenizer-32k/`. Set `TOKENIZER` to override it.

Reports use a timestamp under `reports/`. Override `REPORT_DIR`, `DATE` or
`MODEL_NAME` for a separate comparison. The default runs perplexity when
the three validation files are present. `--skip-ppl` avoids opening those
files. `--require-ppl` fails if any is missing. Holdout always skips PPL.
Only use trusted `.pt` files. The original checkpoint contains optimizer and
RNG state.

## 2. Shared tokenizer, validation splits and SFT data

The 30B model still uses the original tokenizer, the original SFT validation
split and 25% replay blocks sampled from the **3B** shards. The comparison
also uses the 3B pre-training validation file for both models. Keep it
separate from the 30B training run's validation split.

```bash
bash scripts/download_data.sh
mkdir -p out/repro
.venv-pre/bin/python -I tools/train_tokenizer.py --report-csv out/repro/tokenizer.csv
git show HEAD:data/tokenizer-32k/SHA256SUMS | (cd data/tokenizer-32k && sha256sum --strict -c -)

# Use the exact historical sampler for the six replay shards.
git show 3e0cd4245b56088da892777bc8e053c2b5843adf:tools/build_shards.py > out/repro/build_3b.py
.venv-pre/bin/python -I out/repro/build_3b.py --report-csv out/repro/build-3b.csv
git show HEAD:data/shards/SHA256SUMS | (cd data/shards && sha256sum --strict -c -)

.venv-pre/bin/python -I tools/build_sft.py
git show HEAD:data/sft-mix/SHA256SUMS | (cd data/sft-mix && sha256sum --strict -c -)
bash scripts/reproduce_eval.sh --require-ppl models/ZhenLM-140M-SFT-v2e-30b/last.pt
bash scripts/rebuild_v2e.sh
```

The last command reconstructs `out/repro/sft-mix-v2e/` in a new directory.
It extracts the historical generator and builders from commit `3e0cd42`
into a temporary directory, checks all five extras and all four final
binaries, and leaves the current v2g generator and extras in place.
Only this exact replay uses `--skip-eval-leak-check`. Two historical dev
questions (`fact-months` and `math-add`) appear in the extras. Keep the
normal leak checks enabled for new data. The [provenance ledger](../data/PROVENANCE.md)
records the splits and fingerprints.

## 3. Build the 30B-token corpus

The manifest pins 35 FineWeb-Edu files, 18 Cosmopedia v2 files and 45
SkyPile-150B files by revision and SHA256. Work on a copy so that the new
receipt does not replace the archived one. Set `HF_ENDPOINT` to use an
alternate Hub endpoint.

```bash
export PATH="$PWD/.venv-pre/bin:$PATH"
cp data/manifests/zhenlm-140m-30b.json out/repro/manifest.json
HF_HUB_DISABLE_XET=1 .venv-pre/bin/python -I tools/download_manifest.py \
  --manifest out/repro/manifest.json --endpoint "${HF_ENDPOINT:-https://huggingface.co}"
.venv-pre/bin/python -I tools/build_shards.py \
  --manifest data/manifests/zhenlm-140m-30b.json \
  --out-dir data/shards-zhenlm-140m-30b-v2 --report-csv out/repro/build-30b.csv
( cd data/shards-zhenlm-140m-30b-v2 && \
  sha256sum --strict -c ../manifests/zhenlm-140m-30b.shards.sha256 )
```

Expect 28 shards and a 4M-token validation file. The accepted build has
59.876% English and 40.124% Chinese. Check the
[build report](../reports/2026-12-10-data-v2-build-30b.md) for the per-source
counts and the rejected first attempt.

## 4. Train the current base and apply SFT

```bash
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
.venv-pre/bin/python -I tools/train.py \
  --run-name zhenlm-140m-30b --data-dir data/shards-zhenlm-140m-30b-v2 \
  --n-embd 768 --n-layer 16 --n-head 12 --block-size 1024 \
  --batch-size 8 --grad-accum 8 --base-lr 6e-4 --warmup 500 \
  --min-lr-frac 0.1 --weight-decay 0.1 --grad-clip 1.0 --seed 42 \
  --target-tokens 30e9 --max-minutes 11000 \
  --eval-every 500 --eval-iters 40 --eval-batch-size 16 \
  --sample-every 2000 --sample-tokens 80 --ckpt-every 5000 --keep-ckpts 3 \
  --out-dir out/zhenlm-140m-30b

.venv-pre/bin/python -I tools/sft.py \
  --init-from out/zhenlm-140m-30b/last.pt --data-dir out/repro/sft-mix-v2e \
  --run-name sft-v2e-30b --out-dir out/sft-v2e-30b \
  --batch-size 8 --grad-accum 8 --base-lr 1e-4 --warmup 100 \
  --target-tokens 250e6 --eval-every 250 --eval-iters 20 --eval-batch-size 8 \
  --sample-every 500 --ckpt-every 250
bash scripts/reproduce_eval.sh --require-ppl out/sft-v2e-30b/last.pt
```

Each step covers 65,536 tokens. Use `--resume auto` on the same pre-training
command to resume from `last.pt`. The reference run finished after
30,000,021,504 tokens, rounded up to the next full step. See the
[training report](../reports/2026-12-11-zhenlm-140m-30b.md) and
[SFT comparison](../reports/2026-12-18-sft-v2e-30b.md). Different hardware
and kernels may change generated answers.

The historical SFT sampler is still the default (`--sampler offset`).
`--sampler block` draws whole blocks with replacement. `--sampler shuffle`
uses a new permutation after consuming every block, carrying the last partial
batch into the next permutation. Keep different runs in separate directories.
New SFT checkpoints support `--resume auto` with the same data and schedule.
Use `last.pt` for training recovery. New LoRA runs save their inference model
as `merged.pt` alongside `adapter.pt`. Older checkpoints without sampler state
remain usable for evaluation and weight initialization.

### Verify the v3 research archive

From the repository root, use Python 3.11 or later. These checks need
only the checkout and the Python standard library.

```bash
python3 -IB tests/test_v3_archives.py
python3 -IB tests/test_short_copy_regression.py
python3 -IB tests/check_links.py
```

The [inventory index](../reports/2026-12-23-v3-manifests.sha256) pins 30
manifests, with 718 entries covering 706 distinct files. Some case sets
have both a local manifest and a parent inventory. The check also verifies
the frozen sampler, short-answer and replication protocols against each
run's code hashes and recomputes the T4 decision. Preserve the original
line endings and whitespace in recorded answers when copying these files.

See the [study overview](../specs/2026-12-23-v3-integration.md) for
the results and the [frozen replication protocol](../specs/2026-12-21-v3-replication.frozen.txt)
for the criteria in effect at launch. The completed checklist in the
[replication notes](../specs/2026-12-21-v3-replication.md) includes later
findings. The historical jobs are closed. Archive verification does
not launch them or require access to the original working directories.

### Inspect the completed local sampler experiment

The [December 21 review](../reports/2026-12-21-v3-closeout/README.md) includes
a standard-library replay of the retrospective tables. The following
commands reproduce the original comparison from the archived answers
with the evaluation environment installed. They write to a new temporary
directory and do not start training or inference.

```bash
set -e
r=reports/v3-sampler-20261221-s42
(cd "$r" && sha256sum --strict -c SHA256SUMS)
scratch=$(mktemp -d)
cp "$r"/*.jsonl "$r"/*.metrics.json "$r"/*-eval-dev.csv "$r"/*-holdout-v3.csv "$scratch/"
.venv-pre/bin/python -IB tools/v3_eval.py compare "$scratch"
cmp "$scratch/summary.csv" "$r/summary.csv"
cmp "$scratch/comparison.md" "$r/comparison.md"
```

The comparison reuses recorded perplexities. Recomputing the losses or
generating new answers requires the exact checkpoints and local validation
files in the [input inventory](../reports/v3-sampler-20261221-s42/inputs.sha256).
The two research checkpoints are local artifacts.

### Check the archived instruction and field studies

The [coverage inventory](../reports/2026-12-22-v3-inventory/README.md)
can be reproduced from the two report directories alone. From a checkout
containing those archives, run the following commands with Python 3.12.
The script reads the original stop reasons and grades and writes two
tables to a new temporary directory.

```bash
set -e
r=reports/2026-12-22-v3-inventory
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS)
sha256sum --strict --quiet -c "$r/inputs.sha256"
for batch in d1 d2; do
  (cd "reports/v3-instruction-20261222-$batch" && sha256sum --strict --quiet -c SHA256SUMS)
done
dest=$(mktemp -d)
python3 -IB "$r/recount.py" "$dest"
cmp "$dest/coverage.csv" "$r/coverage.csv"
cmp "$dest/workload.csv" "$r/workload.csv"
```

To rebuild the [D3 diagnostic tables](../reports/v3-review-20261222-d3/README.md)
from the archived judgments, use the d1, d2, inventory and D3 reports
with Python 3.12 and NumPy. This CPU check verifies the sealed decisions,
recreates the anonymous sheet and compares every regenerated table to
the archive. It does not require model weights.

```bash
bash reports/v3-review-20261222-d3/verify.sh
```

The [d4 baseline pilot](../reports/v3-fields-20261222-d4/README.md)
includes a CPU replay. It needs the project's original BPE tokenizer,
the evaluation environment and the archived d2 baseline metadata. It
reuses recorded answers and candidate losses, checks input geometry
and recomputes the scores, grouped comparisons and stopping decisions.

```bash
bash reports/v3-fields-20261222-d4/verify.sh
```

The [SFT supervision audit](../reports/v3-audit-20261222-t1/README.md)
has a standard-library check that only needs the archived tables.

```bash
set -e
r=reports/v3-audit-20261222-t1
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS)
scratch=$(mktemp -d)
python3 -IB "$r/ledger.py" "$scratch/ledger.csv"
cmp "$r/ledger.csv" "$scratch/ledger.csv"
```

With the original local training inputs, tokenizer, S2 additions and
prior research reports, run
`.venv-pre/bin/python -IB reports/v3-audit-20261222-t1/replay.py`.
This checks file fingerprints, reconstructs all 13 tables in temporary
storage, and compares them byte for byte. It does not load weights.

The [common support report](../reports/v3-audit-20261223-t4/README.md)
includes a public-table check. The [copy regression review](../reports/v3-keep-20261223-f12/README.md)
also needs the original d1 report with the archived answers. Both checks
run without weights and use Python 3.11 or newer.

```bash
set -eo pipefail
r=reports/v3-audit-20261223-t4
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS)
python3 -IB "$r/check.py" | cmp - "$r/decision.json"
bash reports/v3-keep-20261223-f12/verify.sh
python3 -IB tests/test_short_copy_regression.py
```

A full data replay with `.venv-pre/bin/python -IB "$r/replay.py"` also
requires the historical Git object, tokenizer, original local data,
S2 additions and earlier audit, replication and d4 reports. It rebuilds
the historical files in temporary storage and compares 12 CSV tables.

To score an existing d1 keep run, point the tool at its JSONL file.
The sibling JSON metadata must identify the same case set, tokenizer
and decoding protocol. The example uses archived seed 42.

```bash
python3 -IB tools/short_copy_regression.py \
  reports/v3-instruction-20261222-d1/raw/S2_42-keep.jsonl --seed 42
```

The tool checks the output digest, case order, reported lengths and
stopping conditions. It rescores all 96 copies from the answer text,
including three known regressions. It reports each pool separately.
The seed selects the paired S0 control. For custom model names without
seed metadata the pairing relies on that argument. The tool does not
load checkpoints or validate the provenance of newly supplied weights.

The [F13 copy pilot](../reports/v3-keep-20261223-f13/README.md) is archived
separately from the earlier 30 inventories. With Python 3.11 or later,
NumPy and tokenizers installed, the following checks need no model assets.
The replay verifies the frozen inputs, scores all 896 archived answers,
checks the decision between the two stages, and compares exact tables
including the post-hoc analysis.

```bash
.venv-pre/bin/python -IB tests/test_copy_pilot.py
bash reports/v3-keep-20261223-f13/verify.sh
```

The original overlap scan used local packed S2 training and validation
messages. Only aggregate counts and file fingerprints accompany the
public cases. The offline replay does not repeat the training-data scan.

The [F14 switching baseline](../reports/v3-keep-20261224-f14/README.md)
uses the same offline dependencies and both the F13 and F14 report directories.
It verifies the three requests per line, both word orders and the stop
decision. The [F15 copy checks](../reports/v3-keep-20261224-f15/README.md)
need only Python and the d1, F12 and F13 archives.

```bash
.venv-pre/bin/python -IB tests/test_switch_pilot.py
bash reports/v3-keep-20261224-f14/verify.sh
python3 -IB tests/test_copy_regression.py
python3 -IB tools/copy_regression.py --seed 42 \
  --keep reports/v3-instruction-20261222-d1/raw/S2_42-keep.jsonl \
  --pilot reports/v3-keep-20261223-f13/raw/S2_42.jsonl \
  | cmp - reports/v3-keep-20261224-f15/S2_42.json
```

Both input files must have sibling JSON metadata for the same candidate
and checkpoint digest. The tool checks histories against the selected
seed, verifies the original case lists and rescores the supplied answers.
For an unknown candidate without seed metadata the pairing relies on
the command-line seed. New model identities cannot be independently
verified without the corresponding weights.

The [F16 retention review](../reports/v3-keep-20261224-f16/README.md)
rebuilds the anonymous screening sheet and reconciles earlier labels
using only Python 3.11 or newer and the repository. The [F17 training
inventory](../reports/v3-audit-20261224-f17/README.md) uses NumPy and
tokenizers for controls and public table checks.

```bash
python3 -IB tests/test_retention_audit.py
bash reports/v3-keep-20261224-f16/verify.sh
bash reports/v3-audit-20261224-f17/verify.sh
```

With the original v2e and S2 data, tokenizer, T4 interval index and
replication inputs available locally, append `--local` to the F17
command to reconstruct its three tables from packed inputs. The check
reads existing labels and does not load model weights.

The [F18 sample review](../reports/v3-audit-20261224-f18/README.md)
publishes aggregate counts and finite-population checks. From the
repository root, these commands use only the Python standard library.

```bash
python3 -IB tests/test_quality_design.py
python3 -IB reports/v3-audit-20261224-f18/verify.py
```

With NumPy and tokenizers installed, run
`.venv-pre/bin/python -IB tests/test_quality_frame.py` to check the
stratification rules. Full replay with `verify.py --local` also needs
the original F17 inputs and the private F18 draw and review files. It
regenerates both samples and reuses the recorded decisions. The public
check cannot validate the underlying semantic judgments.

The [F19 source audit](../reports/v3-audit-20261224-f19/README.md)
includes a standard-library check of source counts and sampling intervals.
The synthetic tests need NumPy and tokenizers.

```bash
python3 -IB reports/v3-audit-20261224-f19/verify.py
.venv-pre/bin/python -IB tests/test_translation_provenance.py
```

At the original workstation use the virtual environment to run the
F19 verification script with `--local` for a fresh join against the
private source map or `--rebuild` for a new historical packing replay.
Both require the original inputs, private exclusions and review files.
The full replay also uses the historical Git object and existing
validation split. The tools write to temporary or new local directories
and leave the training files unchanged.

The full local checks below also require the original research weights,
the corresponding `out/` directories and the evaluation environment.
They verify archived outputs and rebuild the comparisons without running
model inference or training.

```bash
bash reports/v3-instruction-20261222-d1/verify.sh
bash reports/v3-instruction-20261222-d2/verify.sh
```

## 5. Export and verify

New HF exports stop on both end-of-text (0) and end-of-turn (2).
Add `--legacy-eos` to the HF export command to reproduce the v1.1.0 metadata.
Pass `eos_token_id=[0, 2]` to `generate` when using the published files.

```bash
.venv-pre/bin/python -I tools/export_hf.py --ckpt out/sft-v2e-30b/last.pt \
  --dtype fp16 --tie-embeddings --out-dir out/repro/hf
.venv-pre/bin/python -I tools/export_gguf.py --ckpt out/sft-v2e-30b/last.pt \
  --out out/repro/ZhenLM-140M-SFT-v2e-30b-f16.gguf --name ZhenLM-140M-SFT-v2e-30b
# Requires llama-quantize on PATH.
llama-quantize out/repro/ZhenLM-140M-SFT-v2e-30b-f16.gguf \
  out/repro/ZhenLM-140M-SFT-v2e-30b-Q8_0.gguf Q8_0
```

Use the matching Modelfile from the GGUF repository beside the exported
GGUF. See the [deployment checks](../reports/2026-12-18-deploy-v2e30b.md).
For the published files, choose the verification mode that fits your setup.

| Command | Required files |
|---|---|
| `bash scripts/verify_release.sh --manifest-only` | Tracked inventory only |
| `bash scripts/verify_release.sh --downloaded` | Official downloads under `models/` |
| `bash scripts/verify_release.sh` | Owner staging directories under `out/`, canonical GGUF exports and `requirements-hf.txt` |
| `bash scripts/verify_release.sh --include-legacy` | Owner staging plus the five archived v1.0.0 artifacts |

The owner check compares the staged main card to [MODEL_CARD.en.md](../MODEL_CARD.en.md).
Use `--skip-hf` to skip only the Transformers load and generation. A complete
archive can also run `sha256sum --strict -c RELEASE_SHA256SUMS`.

## Replaying v1.0.0

[The previous release](release-notes-v1.0.0.md) uses the same mix from
section 2. Skip section 3. For pre-training select `data/shards`, `3e9` tokens,
`--max-minutes 1800`, `--ckpt-every 1000 --keep-ckpts 0`, run name
`main140m` and output `out/main140m`. The 46 checkpoints require about
73 GB. For SFT use `--init-from out/main140m/last.pt`, run name `sft-v2e` and
output `out/sft-v2e`. Evaluate with `bash scripts/reproduce_eval.sh out/sft-v2e/last.pt`.
The 3B base reached 2.7709 on a different validation distribution.
See [NOTICE](../NOTICE) for upstream data attributions.
