#!/usr/bin/env bash
# Run the frozen dev and holdout questions. PPL requires the original validation splits.
set -euo pipefail
cd "$(dirname "$0")/.."

usage() {
  echo "Usage: bash scripts/reproduce_eval.sh [--skip-ppl | --require-ppl] [checkpoint.pt]"
  echo "Optional overrides: TOKENIZER, REPORT_DIR, DATE, MODEL_NAME, PYTHON"
}
ppl=(--auto-ppl)
ckpt=""
for arg in "$@"; do
  case "$arg" in
    -h|--help) usage; exit 0 ;;
    --skip-ppl|--require-ppl)
      if [[ "${ppl[*]}" != --auto-ppl ]]; then usage >&2; exit 2; fi
      if [[ "$arg" == --skip-ppl ]]; then ppl=(--skip-ppl); else ppl=(); fi ;;
    -*) usage >&2; exit 2 ;;
    *) if [[ -n "$ckpt" ]]; then usage >&2; exit 2; fi
       ckpt="$arg" ;;
  esac
done

if [[ -z "$ckpt" ]]; then
  ckpt=out/sft-v2e-30b/last.pt
  if [[ ! -f "$ckpt" ]]; then ckpt=models/ZhenLM-140M-SFT-v2e-30b/last.pt; fi
fi
if [[ ! -f "$ckpt" ]]; then
  echo "[eval] missing $ckpt. Run bash scripts/download_model.sh or specify a checkpoint." >&2
  exit 1
fi
name=$(basename "$(dirname "$ckpt")")
name=${name#ZhenLM-140M-SFT-}
name=${name#sft-}
if [[ "$name" == . ]]; then name=$(basename "$ckpt" .pt); fi
common=(--ckpt "${MODEL_NAME:-$name}=$ckpt")
if [[ -n "${TOKENIZER:-}" ]]; then common+=(--tokenizer "$TOKENIZER"); fi
py="${PYTHON:-.venv-pre/bin/python}"
prefix="${REPORT_DIR:-reports}/${DATE:-$(date +%Y-%m-%d-%H%M%S)}"

echo "[eval] dev (18 questions)"
"$py" -I tools/eval.py "${common[@]}" "${ppl[@]}" --out "$prefix-eval-dev.md"
"$py" -I tools/eval_format.py --csv "$prefix-eval-dev.csv" --out "$prefix-eval-dev-rubric.md"

echo "[eval] holdout v3 (90 questions)"
"$py" -I tools/eval.py "${common[@]}" --tests data/eval/tests-holdout-v3.json \
  --skip-ppl --out "$prefix-holdout-v3.md"
"$py" -I tools/score_identity.py --csv "$prefix-holdout-v3.csv" --out "$prefix-identity.md"
echo "[eval] done: $prefix-{eval-dev,holdout-v3}.{md,csv} + rubric and identity reports"
