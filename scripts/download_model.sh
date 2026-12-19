#!/usr/bin/env bash
# Download both v1.1.0 repositories. HF_REPO and HF_GGUF_REPO select other releases.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.venv-pre/bin:$PATH"
HF_CLI="${HF_CLI:-hf}"
NAME=ZhenLM-140M-SFT-v2e-30b
HF_REPO="${HF_REPO:-lynxpurr/$NAME}"
HF_GGUF_REPO="${HF_GGUF_REPO:-lynxpurr/$NAME-GGUF}"
if ! command -v "$HF_CLI" >/dev/null 2>&1; then
  echo "[model] '$HF_CLI' missing. Run bash scripts/setup.sh or install huggingface_hub." >&2
  exit 1
fi

for repo in "$HF_REPO" "$HF_GGUF_REPO"; do
  echo "[model] downloading $repo"
  "$HF_CLI" download "$repo" --local-dir "models/${repo##*/}"
done
if [[ "$HF_REPO" == "lynxpurr/$NAME" && "$HF_GGUF_REPO" == "lynxpurr/$NAME-GGUF" ]]; then
  bash scripts/verify_release.sh --downloaded
else
  echo "[model] custom repositories selected. Check their own SHA256SUMS before use."
fi
echo "[model] checkpoint: models/${HF_REPO##*/}/last.pt"
echo "[model] GGUF: models/${HF_GGUF_REPO##*/}/"
echo "[model] see docs/quickstart.md for the matching Modelfile and model tag."
