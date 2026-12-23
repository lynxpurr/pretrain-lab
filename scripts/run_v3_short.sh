#!/usr/bin/env bash
# Execute one reviewed short-answer mixture from its frozen baseline directory.
set -euo pipefail
op=${1:-}
batch=${2:-}
if [[ $# != 2 || ! $batch =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ || ! -f tools/short_data.py ]]; then
  echo 'Usage from repository root: bash scripts/run_v3_short.sh start|status|resume BATCH' >&2
  exit 2
fi
root=out/v3-short/$batch
snap=$root/snapshot
session=zhenlm-short-$batch
archive=reports/v3-short-$batch
legacy=reports/v3-sampler-20261221-s42
py=.venv-pre/bin/python
test -d "$root"
case "$op" in
  status)
    if tmux has-session -t "=$session" 2>/dev/null; then echo "running $session"; else echo "session inactive"; fi
    if [[ -f $root/status ]]; then cat "$root/status"; fi
    if [[ -f $root/queue.log ]]; then tail -9 "$root/queue.log"; fi
    exit 0 ;;
  start|resume)
    if [[ -e $archive ]] || tmux has-session -t "=$session" 2>/dev/null; then
      echo "Batch already running or closed" >&2
      exit 1
    fi
    if [[ $op == start ]]; then
      test ! -e "$root/S2"
      (cd "$root" && sha256sum --quiet --strict -c baseline.sha256)
      mkdir "$snap"
      mkdir "$snap/tools" "$snap/tests" "$root/logs"
      cp tools/{short_*,train,model,eval,sft,lora,check_eval_leak,build_shards,build_sft,v3_cases,v3_eval,eval_format,score_identity}.py "$snap/tools/"
      cp tests/test_{short_study,sft_training}.py "$snap/tests/"
      cp scripts/run_v3_short.sh "$root/baseline.sha256" specs/2026-12-21-v3-s2-protocol.md "$snap/"
      cp "$legacy/inputs.sha256" "$snap/"
      cat "$legacy/C.sha256" >>"$snap/inputs.sha256"
      sha256sum "$legacy"/{cases.jsonl,summary.csv,SHA256SUMS} >>"$snap/inputs.sha256"
      git rev-parse HEAD >"$snap/head.txt"
      (cd "$snap" && sha256sum tools/*.py tests/*.py *.sh *.md *.sha256 *.txt > SHA256SUMS)
    fi
    (cd "$snap" && sha256sum --quiet --strict -c SHA256SUMS)
    printf -v command 'exec bash %q worker %q >> %q 2>&1' "$snap/run_v3_short.sh" "$batch" "$root/queue.log"
    tmux new-session -d -s "$session" -c "$PWD" "$command"
    echo "Launched $session"
    exit 0 ;;
  worker) [[ $0 == "$snap/run_v3_short.sh" ]] || exit 2 ;;
  *) exit 2 ;;
esac
exec 9>out/v3-sampler/gpu.lock
flock -n 9 || { echo "Another study holds the GPU lock"; exit 1; }
stage=preflight
record_stage(){
  stage=$1
  echo "$(date -Is) $stage" | tee "$root/status.tmp"
  mv "$root/status.tmp" "$root/status"
}
check_inputs(){
  (cd "$snap" && sha256sum --strict --quiet -c SHA256SUMS)
  (cd "$root" && sha256sum --strict --quiet -c snapshot/baseline.sha256)
  (cd "$root/s2" && sha256sum --strict --quiet -c SHA256SUMS)
  sha256sum --strict --quiet -c "$snap/inputs.sha256"
  (cd "$legacy" && sha256sum --strict --quiet -c SHA256SUMS)
}
trap 'rc=$?; if ((rc)); then record_stage "FAILED $stage rc=$rc"; fi' EXIT
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
record_stage preflight
exec 8>>"$root/commands.log"
export BASH_XTRACEFD=8
set -x
check_inputs
"$py" -IB - <<'PY'
import shutil,torch
if torch.cuda.mem_get_info()[0]<13*2**30 or shutil.disk_usage("out").free<8*2**30:
    raise SystemExit("Insufficient free memory or disk")
print(torch.__version__, torch.cuda.get_device_name())
PY
"$py" -IB "$snap/tests/test_short_study.py"
"$py" -IB "$snap/tests/test_sft_training.py"
"$py" -IB "$snap/tools/short_finalize.py" preflight "$root"
ckpt="$root/S2/last.pt"
record_stage "training S2"
if [[ -f $ckpt && -f $root/logs/S2.exit ]] && grep -q '^EXIT:0 step=3815 .*stop=completed' "$root/logs/S2.exit"; then
  echo 'Verifying previously completed S2'
else
  resume=()
  if [[ -f $ckpt ]]; then resume=(--resume auto); fi
  timeout 190m "$py" -uIB "$snap/tools/sft.py" --run-name S2 --out-dir "$root/S2" --log-dir "$root/logs" \
    --init-from out/zhenlm-140m-30b/last.pt --data-dir "$root/s2" --sampler shuffle --seed 42 \
    --batch-size 8 --grad-accum 8 --base-lr 1e-4 --target-tokens 250e6 --warmup 100 --max-minutes 180 \
    --eval-every 250 --eval-iters 20 --eval-batch-size 8 --sample-every 500 --ckpt-every 250 --log-every 20 \
    "${resume[@]}" 2>&1 | tee -a "$root/logs/S2.txt"
fi
record_stage checkpoint
check_inputs
"$py" -IB "$snap/tools/short_finalize.py" verify "$root"
sha256sum "$ckpt" > "$root/S2.sha256"
record_stage "evaluation S2"
res=$(mktemp -d "$root/results.XXXXXX")
mkdir "$res/legacy"
cp -r "$root/cases" "$res/"
cp "$root/"{A,S0}-* "$res/"
cp "$legacy/cases.jsonl" "$res/legacy/"
"$py" -uIB "$snap/tools/short_eval.py" "$res" --arms S2 --ckpt "$ckpt" --splits pilot dev levels guards
"$py" -IB "$snap/tools/short_report.py" "$res" --arms S2 --ckpt "$ckpt"
"$py" -IB "$snap/tools/short_report.py" "$res" --arms A S0 S2 --dest "$res/diagnostics"
"$py" -IB "$snap/tools/short_review.py" "$res" "$res/review" --arms A S0 S2
record_stage "regression S2"
"$py" -IB "$snap/tools/short_finalize.py" legacy "$root" --results "$res"
"$py" -IB "$snap/tools/eval.py" --ckpt "S2=$ckpt" --skip-ppl --tests data/eval/tests-holdout-v3.json --out "$res/legacy/S2-holdout-v3.md"
"$py" -IB "$snap/tools/score_identity.py" --csv "$res/legacy/S2-holdout-v3.csv" --out "$res/legacy/S2-identity.md"
"$py" -IB "$snap/tools/eval.py" --ckpt "S2=$ckpt" --skip-ppl --out "$res/legacy/S2-eval-dev.md"
"$py" -IB "$snap/tools/eval_format.py" --csv "$res/legacy/S2-eval-dev.csv" --out "$res/legacy/S2-rubric.md"
"$py" -IB "$snap/tools/short_finalize.py" summarize "$root" --results "$res"
record_stage archiving
sha256sum -c --strict "$root/S2.sha256"
cp "$root/logs/"{S2.txt,S2.exit,S2-loss_curve.csv} "$res/"
cp "$root/"{S2.sha256,data-verified.json} "$res/"
cp "$snap/SHA256SUMS" "$res/code-hashes.txt"
cp "$root/s2/SHA256SUMS" "$res/data-hashes.txt"
(cd "$res" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum --quiet --strict -c SHA256SUMS)
test ! -e "$archive"
mv -T "$res" "$archive"
record_stage "COMPLETED $archive/comparison.md"
