#!/usr/bin/env bash
set -euo pipefail
d=out/v3-replication/20261221-r1
r=reports/v3-replication-20261221-r1
rev=reports/2026-12-22-v3-replication-review
tmp=$(mktemp -d)
p=.venv-pre/bin/python
t="$d/snapshot/tools"
date -Is
bash scripts/run_v3_replicate.sh status 20261221-r1
for dir in "$r" "$d/snapshot" "$d"/pair-4[34] "$d"/measure/S[02]_4[34] "$rev" reports/2026-12-22-v3-replication-closeout reports/v3-{sampler-20261221-s42,short-20261221-p1,cross-20261222-e1,keep-20261222-k1} reports/2026-12-21-{v3-order-42,s2-review,v3-replication-start} out/v3-short/20261221-p1/s2; do
  (cd "$dir"; sha256sum --strict --quiet -c SHA256SUMS; echo "$dir: $(wc -l < SHA256SUMS) OK")
done
sha256sum --strict --quiet -c "$r/inputs.sha256"
echo "inputs: $(wc -l < "$r/inputs.sha256") OK"
"$p" -IB "$t/short_replicate.py" preflight "$tmp"
cmp "$tmp/exposure.csv" "$r/exposure.csv"
ln -s "$PWD/$d/logs" "$tmp/logs"
for name in S0_43 S2_43 S2_44 S0_44; do
  sha256sum --strict -c "$d/measure/$name/checkpoint.sha256"
  mkdir "$tmp/$name"
  ln -s "$PWD/$d/$name/last.pt" "$tmp/$name/last.pt"
  "$p" -IB "$t/short_replicate.py" verify "$tmp" --name "$name"
  cmp "$tmp/$name/verified.json" "$r/$name-verified.json"
done
for pair in 43 44 all; do
  orig="$d/pair-$pair"
  args=(--seed "$pair")
  if test "$pair" = all; then orig="$r"; args=(); fi
  dest="$tmp/pair-$pair"
  "$p" -IB "$t/short_replicate.py" report "$d" --dest "$dest" "${args[@]}"
  cp "$tmp/exposure.csv" "$d/snapshot/inputs.sha256" "$dest/"
  cp "$d/snapshot/SHA256SUMS" "$dest/code-hashes.txt"
  (cd "$dest"; find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > "$tmp/new-$pair.sha")
  diff -u <(LC_ALL=C sort "$orig/SHA256SUMS") <(LC_ALL=C sort "$tmp/new-$pair.sha")
  echo "$pair regenerated, all files identical"
done
"$p" -IB "$t/short_review.py" "$r" "$tmp" --arms S0_43 S2_43 S0_44 S2_44 --labels "$rev/decisions.csv"
for file in labels.csv summary.csv; do cmp "$rev/$file" "$tmp/$file"; done
echo 'Review labels and summary identical'
