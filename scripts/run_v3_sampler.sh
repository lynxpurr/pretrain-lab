#!/usr/bin/env bash
# Local, serial A/B/C screen. Run from the repository root.
set -euo pipefail
action=${1:-}
id=${2:-}
if [[ ! $id =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ || ! -f tools/sft.py || $# != 2 ]]; then
  echo "Usage from repository root: bash scripts/run_v3_sampler.sh start|status|resume BATCH" >&2
  exit 2
fi
run="out/v3-sampler/$id"
snap="$run/snapshot"
session="zhenlm-v3-$id"
archive="reports/v3-sampler-$id"
py=.venv-pre/bin/python
case "$action" in
  status)
    test -d "$run" || { echo "No such batch $id"; exit 1; }
    if tmux has-session -t "=$session" 2>/dev/null; then echo "running $session"; else echo "session inactive"; fi
    if [[ -f $run/status ]]; then cat "$run/status"; fi
    if [[ -f $run/queue.log ]]; then tail -8 "$run/queue.log"; fi
    exit 0 ;;
  start|resume)
    if tmux has-session -t "=$session" 2>/dev/null; then echo "Already running $session"; exit 1; fi
    if [[ -e $archive ]]; then echo "Archive exists: $archive"; exit 1; fi
    if [[ $action == start ]]; then
      mkdir -p out/v3-sampler
      mkdir "$run"
      mkdir -p "$snap"/{tools,tests} "$run/logs"
      cp tools/{model,train,lora,sft,check_eval_leak,build_sft,build_shards,eval,eval_format,score_identity,v3_cases,v3_eval,v3_verify}.py "$snap/tools/"
      cp tests/{test_sft_training,test_v3_eval}.py "$snap/tests/"
      cp scripts/{run_v3_sampler.sh,v3_sampler.sha256} "$snap/"
      cp specs/2026-12-21-v3-sampler.md "$snap/"
      git rev-parse HEAD > "$snap/head.txt"
      sha256sum data/sft-mix-v2e/meta.json >> "$snap/v3_sampler.sha256"
      (cd "$snap" && sha256sum tools/*.py tests/*.py *.sh *.sha256 *.md *.txt > SHA256SUMS)
    fi
    (cd "$snap" && sha256sum --quiet --strict -c SHA256SUMS)
    printf -v command 'exec bash %q worker %q >> %q 2>&1' "$snap/run_v3_sampler.sh" "$id" "$run/queue.log"
    tmux new-session -d -s "$session" -c "$PWD" "$command"
    echo "Launched $session. Status: bash scripts/run_v3_sampler.sh status $id"
    exit 0 ;;
  worker) [[ $0 == "$snap/run_v3_sampler.sh" ]] || exit 2 ;;
  *) exit 2 ;;
esac

exec 9>out/v3-sampler/gpu.lock
flock -n 9 || { echo "Another sampler study holds the GPU lock"; exit 1; }
stage=preflight
record_stage() {
  stage=$1
  echo "$(date -Is) $stage" | tee "$run/status.tmp"
  mv "$run/status.tmp" "$run/status"
}
trap 'rc=$?; if (( rc != 0 )); then record_stage "FAILED $stage rc=$rc"; fi' EXIT
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
record_stage preflight
exec 8>>"$run/commands.log"
export BASH_XTRACEFD=8
set -x
(cd "$snap" && sha256sum --strict -c SHA256SUMS)
sha256sum --strict -c "$snap/v3_sampler.sha256"
nvidia-smi --query-gpu=name,memory.free,temperature.gpu --format=csv
"$py" -IB - <<'PY'
import shutil,torch,numpy,tokenizers
print("Versions", torch.__version__, numpy.__version__, tokenizers.__version__)
if not torch.cuda.is_available() or torch.cuda.mem_get_info()[0]<13*2**30:
    raise SystemExit("Insufficient free CUDA memory")
if shutil.disk_usage("out").free<8*2**30:
    raise SystemExit("Insufficient free disk")
PY
"$py" -IB "$snap/tests/test_sft_training.py"
"$py" -IB "$snap/tests/test_v3_eval.py" > "$run/scoring-fixture.txt"
"$py" -IB "$snap/tools/v3_verify.py" inputs "$run" | tee "$run/coverage.txt"
"$py" -IB "$snap/tools/v3_cases.py" > "$run/cases.jsonl"
"$py" -IB "$snap/tools/v3_cases.py" --audit > "$run/overlap.txt"
# The 99 short reverse matches in this exact audit were individually reviewed.
(cd "$run" && sha256sum -c - <<'CHECK'
893a0644e9d8c5b3a93d382dd3ce8cf64f012f4de0ce895b92ddea6256faac4d  cases.jsonl
5a2818345918d47a2a3c49119d184125666d6e35528add0e372562ab327d79bd  overlap.txt
CHECK
)

train_arm() {
  local name=$1 mode=$2
  local ckpt="$run/$name/last.pt" marker="$run/logs/$name.exit"
  local resume=()
  record_stage "training $name $mode"
  sha256sum --quiet --strict -c "$snap/v3_sampler.sha256"
  if [[ -f $ckpt && -f $marker ]] && grep -q '^EXIT:0 step=3815 .*stop=completed' "$marker"; then
    echo "Checking completed $name"
  else
    if [[ -f $ckpt ]]; then resume=(--resume auto); fi
    timeout 190m "$py" -uIB "$snap/tools/sft.py" --run-name "$name" --sampler "$mode" \
      --init-from out/zhenlm-140m-30b/last.pt --data-dir data/sft-mix-v2e \
      --out-dir "$run/$name" --log-dir "$run/logs" --seed 42 --target-tokens 250e6 \
      --batch-size 8 --grad-accum 8 --base-lr 1e-4 --warmup 100 --max-minutes 180 \
      --eval-every 250 --eval-iters 20 --eval-batch-size 8 --sample-every 500 \
      --ckpt-every 250 --log-every 20 "${resume[@]}" 2>&1 | tee -a "$run/logs/$name.txt"
  fi
  "$py" -IB "$snap/tools/v3_verify.py" "$name" "$run"
  sha256sum "$ckpt" > "$run/$name.sha256"
}
train_arm B block
train_arm C shuffle

record_stage evaluation
(cd "$snap" && sha256sum --quiet --strict -c SHA256SUMS)
sha256sum --quiet --strict -c "$snap/v3_sampler.sha256" "$run/B.sha256" "$run/C.sha256"
results=$(mktemp -d "$run/eval.XXXXXX")
cp "$run/cases.jsonl" "$results/"
for name in A B C; do
  record_stage "evaluation $name"
  ckpt="$run/$name/last.pt"
  if [[ $name == A ]]; then ckpt=out/sft-v2e-30b/last.pt; fi
  "$py" -uIB "$snap/tools/v3_eval.py" "$name" "$results" --ckpt "$ckpt"
  "$py" -IB "$snap/tools/eval.py" --ckpt "$name=$ckpt" --skip-ppl --out "$results/$name-eval-dev.md"
  "$py" -IB "$snap/tools/eval_format.py" --csv "$results/$name-eval-dev.csv" --out "$results/$name-rubric.md"
  "$py" -IB "$snap/tools/eval.py" --ckpt "$name=$ckpt" --skip-ppl --tests data/eval/tests-holdout-v3.json \
    --out "$results/$name-holdout-v3.md"
  "$py" -IB "$snap/tools/score_identity.py" --csv "$results/$name-holdout-v3.csv" --out "$results/$name-identity.md"
done
"$py" -IB "$snap/tools/v3_eval.py" compare "$results"
record_stage archiving
cp "$run/logs/"{B,C}{.txt,.exit,-loss_curve.csv} "$results/"
cp "$run/"{coverage.txt,overlap.txt,B.sha256,C.sha256} "$results/"
cp "$snap/SHA256SUMS" "$results/code-hashes.txt"
cp "$snap/v3_sampler.sha256" "$results/inputs.sha256"
(cd "$results" && sha256sum -- * > SHA256SUMS.tmp && mv SHA256SUMS.tmp SHA256SUMS && sha256sum --strict -c SHA256SUMS)
test ! -e "$archive"
mv -T "$results" "$archive"
record_stage "COMPLETED $archive/comparison.md"
