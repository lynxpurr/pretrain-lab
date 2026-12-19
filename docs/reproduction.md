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

## 5. Export and verify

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
