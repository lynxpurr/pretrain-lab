#!/usr/bin/env bash
# Reconstruct only the historical v2e mix shared by v1.0.0 and v1.1.0.
# The current extras are v2g. Keep both the checkout and the tracked hashes intact.
set -euo pipefail
cd "$(dirname "$0")/.."
rev=3e0cd4245b56088da892777bc8e053c2b5843adf
out="${1:-out/repro/sft-mix-v2e}"
py="$PWD/.venv-pre/bin/python"
if [[ -e "$out" ]]; then
  echo "Select a new output directory. Already exists: $out" >&2
  exit 1
fi
for f in data/tokenizer-32k/tokenizer.json data/shards/shard-000.bin \
  data/sft-mix/val{,.labels}.bin data/raw/minimind_dataset/sft_t2t_mini.jsonl; do
  [[ -f "$f" ]] || { echo "Missing $f. Follow docs/reproduction.md first." >&2; exit 1; }
done
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
git archive "$rev" tools/{gen_sft_v2_extra,build_sft,build_sft_v2}.py | tar -x -C "$tmp"
(cd "$tmp" && "$py" -I tools/gen_sft_v2_extra.py)
extra="$tmp/data/sft-extra-v2"
git show "$rev:data/sft-extra-v2/SHA256SUMS" | (cd "$extra" && sha256sum --strict -c -)

# Only this fixed historical recipe contains the two documented dev overlaps.
echo "[v2e] Historical replay with known fact-months and math-add overlaps."
"$py" -I "$tmp/tools/build_sft_v2.py" --extra-dir "$extra" --out-dir "$out" \
  --listy-keep-den 5 --protect-math-short --en-refusal-keep-den 2 \
  --en-helpful-upsample 5 --concise-repeat 3 --translate-upsample 3 \
  --long-answer-keep-den 2 --format-repeat 3 --translate-ex-repeat 6 \
  --math-upsample 2 --en-flu-no-upsample --skip-eval-leak-check
git show "$rev:data/sft-mix-v2e/SHA256SUMS" | (cd "$out" && sha256sum --strict -c -)
