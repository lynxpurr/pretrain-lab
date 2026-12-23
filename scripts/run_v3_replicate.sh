#!/usr/bin/env bash
# Independent S0/S2 full-SFT pairs. Checkpoints and partial results stay in the batch.
set -euo pipefail
op=${1:-}
batch=${2:-}
if [[ $# != 2 || ! $batch =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ || ! -f tools/short_replicate.py ]]; then
  echo "Usage from repo root: bash scripts/run_v3_replicate.sh start|status|resume BATCH" >&2
  exit 2
fi
run=out/v3-replication/$batch
snap=$run/snapshot
session=zhenlm-repl-$batch
archive=reports/v3-replication-$batch
p1=out/v3-short/20261221-p1
prev=reports/v3-short-20261221-p1
probe=reports/2026-12-21-v3-order-42
py=.venv-pre/bin/python
case "$op" in
  status)
    test -d "$run" || { echo "No such batch $batch"; exit 1; }
    if tmux has-session -t "=$session" 2>/dev/null; then echo "running $session"; else echo 'session inactive'; fi
    if [[ -f $run/status ]]; then cat "$run/status"; fi
    for f in "$run"/logs/*.exit; do if [[ -f $f ]]; then echo "$f $(cat "$f")"; fi; done
    if [[ -f $run/queue.log ]]; then tail -7 "$run/queue.log"; fi
    exit 0 ;;
  start|resume)
    if [[ -e $archive ]] || tmux has-session -t "=$session" 2>/dev/null; then
      echo "Batch active or archived"; exit 1
    fi
    if [[ $op == start ]]; then
      mkdir -p out/v3-replication
      mkdir "$run"
      mkdir -p "$run/logs" "$run/measure" "$snap"/{tools,tests,seed42}
      # Use the original scorer, trainer and tests; only replication orchestration is new.
      (cd "$p1/snapshot" && sha256sum --quiet --strict -c SHA256SUMS)
      cp "$p1/snapshot/tools/"*.py "$snap/tools/"
      cp "$p1/snapshot/tests/"*.py "$snap/tests/"
      cp tools/{short_order,short_replicate}.py "$snap/tools/"
      cp tests/test_short_replicate.py "$snap/tests/"
      cp "$probe/"*-order.jsonl "$snap/seed42/"
      cp scripts/run_v3_replicate.sh specs/2026-12-21-v3-replication.md "$snap/"
      cat "$p1/snapshot/inputs.sha256" "$prev/S2.sha256" > "$snap/inputs.sha256"
      sha256sum "$prev/SHA256SUMS" "$p1/s2/SHA256SUMS" "$probe/SHA256SUMS" >> "$snap/inputs.sha256"
      git rev-parse HEAD > "$snap/head.txt"
      (cd "$snap" && sha256sum tools/*.py tests/*.py seed42/*.jsonl *.md *.sh *.sha256 *.txt > SHA256SUMS)
    fi
    (cd "$snap" && sha256sum --strict --quiet -c SHA256SUMS)
    printf -v cmd 'exec bash %q worker %q >> %q 2>&1' "$snap/run_v3_replicate.sh" "$batch" "$run/queue.log"
    tmux new-session -d -s "$session" -c "$PWD" "$cmd"
    echo "Launched $session"
    exit 0 ;;
  worker) [[ $0 == "$snap/run_v3_replicate.sh" ]] || exit 2 ;;
  *) exit 2 ;;
esac

exec 9>out/v3-sampler/gpu.lock
flock -n 9 || { echo "Another experiment holds the GPU lock"; exit 1; }
stage=preflight
record_stage() {
  stage=$1
  echo "$(date -Is) $stage" | tee "$run/status.tmp"
  mv "$run/status.tmp" "$run/status"
}
trap 'rc=$?; if ((rc)); then record_stage "FAILED $stage rc=$rc"; fi' EXIT
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
exec 8>>"$run/commands.log"
export BASH_XTRACEFD=8
set -x
check_inputs() {
  (cd "$snap" && sha256sum --strict --quiet -c SHA256SUMS)
  sha256sum --strict --quiet -c "$snap/inputs.sha256"
  (cd "$prev" && sha256sum --strict --quiet -c SHA256SUMS)
  (cd "$p1/s2" && sha256sum --strict --quiet -c SHA256SUMS)
  (cd "$probe" && sha256sum --strict --quiet -c SHA256SUMS)
}
seal() {
  (cd "$1" && find . -type f ! -path ./SHA256SUMS -print0 | sort -z | xargs -0 sha256sum >SHA256SUMS &&
     sha256sum --strict --quiet -c SHA256SUMS)
}
record_stage preflight
check_inputs
cmp "$p1/s2/SHA256SUMS" "$prev/data-hashes.txt"
cmp "$p1/snapshot/SHA256SUMS" "$prev/code-hashes.txt"
(cd "$run" && test -d snapshot)
"$py" -IB - <<'PY'
import shutil,torch
print(torch.__version__, torch.cuda.get_device_name())
if torch.cuda.mem_get_info()[0] < 13*2**30 or shutil.disk_usage("out").free < 12*2**30:
    raise SystemExit("Insufficient free GPU memory or disk")
PY
for test in test_sft_training test_short_study test_short_replicate; do
  "$py" -IB "$snap/tests/$test.py"
done
replicate=$snap/tools/short_replicate.py
"$py" -uIB "$replicate" preflight "$run"

run_arm() {
  local name=$1 seed=${1##*_} data=data/sft-mix-v2e
  local ckpt="$run/$name/last.pt" marker="$run/logs/$name.exit" dest="$run/measure/$name"
  local temp
  local resume=()
  if [[ $name == S2_* ]]; then data="$p1/s2"; fi
  record_stage "training $name"
  check_inputs
  if [[ -f $ckpt && -f $marker ]] && grep -q '^EXIT:0 step=3815 .*stop=completed' "$marker"; then
    echo "Reverify completed $name"
  else
    if [[ -f $ckpt ]]; then resume=(--resume auto); fi
    timeout 190m "$py" -uIB "$snap/tools/sft.py" --run-name "$name" --out-dir "$run/$name" \
      --log-dir "$run/logs" --init-from out/zhenlm-140m-30b/last.pt --data-dir "$data" \
      --sampler shuffle --seed "$seed" --target-tokens 250e6 --batch-size 8 --grad-accum 8 \
      --base-lr 1e-4 --warmup 100 --max-minutes 180 --eval-every 250 --eval-iters 20 \
      --eval-batch-size 8 --sample-every 500 --ckpt-every 250 --log-every 20 "${resume[@]}" \
      2>&1 | tee -a "$run/logs/$name.txt"
  fi
  record_stage "checking $name"
  "$py" -IB "$replicate" verify "$run" --name "$name"
  if [[ -d $dest ]]; then
    (cd "$dest" && sha256sum --quiet --strict -c SHA256SUMS)
    sha256sum --quiet --strict -c "$dest/checkpoint.sha256"
    return
  fi
  record_stage "evaluating $name"
  temp=$(mktemp -d "$run/measure/$name.XXXXXXXX")
  cp -r "$prev/cases" "$temp/"
  mkdir "$temp/legacy"
  cp "$prev/legacy/cases.jsonl" "$temp/legacy/"
  sha256sum "$ckpt" > "$temp/checkpoint.sha256"
  "$py" -uIB "$snap/tools/short_eval.py" "$temp" --arms "$name" --ckpt "$ckpt" --splits pilot dev levels guards
  "$py" -IB "$snap/tools/short_report.py" "$temp" --arms "$name" --ckpt "$ckpt"
  "$py" -IB "$snap/tools/short_order.py" "$temp/cases/dev.jsonl" "$ckpt" "$temp/$name-order.jsonl"
  "$py" -uIB "$replicate" legacy "$run" --name "$name" --dest "$temp"
  "$py" -IB "$snap/tools/eval.py" --ckpt "$name=$ckpt" --skip-ppl --tests data/eval/tests-holdout-v3.json \
    --out "$temp/legacy/$name-holdout-v3.md"
  "$py" -IB "$snap/tools/score_identity.py" --csv "$temp/legacy/$name-holdout-v3.csv" --out "$temp/legacy/$name-identity.md"
  "$py" -IB "$snap/tools/eval.py" --ckpt "$name=$ckpt" --skip-ppl --out "$temp/legacy/$name-eval-dev.md"
  "$py" -IB "$snap/tools/eval_format.py" --csv "$temp/legacy/$name-eval-dev.csv" --out "$temp/legacy/$name-rubric.md"
  sha256sum --quiet --strict -c "$temp/checkpoint.sha256"
  seal "$temp"
  mv -T "$temp" "$dest"
}

make_report() {
  local group=$1 target=$2 stage_dir
  shift 2
  record_stage "report $group"
  if [[ -d $target ]]; then
    (cd "$target" && sha256sum --quiet --strict -c SHA256SUMS)
    return
  fi
  check_inputs
  stage_dir=$(mktemp -d "$run/report.XXXXXXXX")
  "$py" -uIB "$replicate" report "$run" --dest "$stage_dir/results" "$@"
  cp "$run/exposure.csv" "$snap/inputs.sha256" "$stage_dir/results/"
  cp "$snap/SHA256SUMS" "$stage_dir/results/code-hashes.txt"
  seal "$stage_dir/results"
  test ! -e "$target"
  mv -T "$stage_dir/results" "$target"
  rmdir "$stage_dir"
}
run_arm S0_43
run_arm S2_43
make_report 43 "$run/pair-43" --seed 43
run_arm S2_44
run_arm S0_44
make_report 44 "$run/pair-44" --seed 44
make_report all "$archive"
record_stage "COMPLETED $archive/comparison.md"
