# 2026-12-10 · 数据 v2 冒烟（真实下载数据，200M 构建 + 200 步训练）

- **Status**: **PASS**（执行时间 2026-12-11 00:33–00:37）
- Spec: `specs/2026-12-10-data-v2-30b.md` AC3
- 数据：`data/manifests/zhenlm-140m-30b.json`；receipt `status=ok`，84/84 文件 size+LFS sha256 通过
- 产物：`data/shards-smoke-30b/`、`data/bpe-smoke-zhenlm-140m-30b-v1/`、日志 `logs/smoke-data-v2-*.{log,csv,exit}`

## 1. 200M 冒烟构建

命令：

```bash
.venv-pre/bin/python -I tools/build_shards.py \
  --manifest data/manifests/zhenlm-140m-30b.json \
  --out-dir data/shards-smoke-30b \
  --target-tokens 200000000 --val-tokens 300000 \
  --smoke-tokens 50000000 \
  --report-csv reports/2026-12-10-data-v2-smoke-build.csv
```

| 项 | 结果 |
|---|---|
| train token | 200,000,000（en 59.9% / zh 40.1%） |
| FineWeb-Edu | 94,691,745（47.35%，目标 0.4735） |
| Cosmopedia v2 | 25,059,451（12.53%，目标 0.1253） |
| SkyPile-150B | 80,248,804（40.12%，目标 0.4012） |
| val | 300,000（按 source 权重分配） |
| 分片 | `shard-000.bin` 381.5MB `5283da76…`；`val.bin` 0.6MB `f0486260…` |
| 吞吐/用时 | **3,082,151 tok/s** / 1.1 min |

过滤/去重（构建统计）：

| 来源 | read docs | short | long | dup | 训练文档 |
|---|---|---|---|---|---|
| FineWeb-Edu | 95,890 | 0 | 629 | 18（0.02%） | 95,065 |
| Cosmopedia v2 | 32,136 | 16 | 0 | 3（0.01%） | 32,056 |
| SkyPile | 121,844 | 0 | 1 | **6,751（5.54%）** | 114,872 |

> SkyPile 跨 dump 重复率 5.54%（抽样文件只测到 0.07%，说明重复主要发生在不同 crawl dump 之间）。按 13.70B 毛 token × 94.5% ≈ 12.95B 可用，对 12B 目标仍有 ~7.9% 余量，30B 全量可跑；构建器若某来源耗尽会 warn 并漂移配比，届时中止扩切片，不接受漂移。

## 2. 200 步训练 + 续训

命令（tail 摘录）：

```bash
PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True .venv-pre/bin/python -I tools/train.py \
  --run-name smoke-data-v2 --data-dir data/bpe-smoke-zhenlm-140m-30b-v1 \
  --n-embd 768 --n-layer 16 --n-head 12 --block-size 1024 \
  --batch-size 8 --grad-accum 8 --base-lr 6e-4 --warmup 20 --min-lr-frac 0.1 \
  --max-steps 200 --eval-every 50 --eval-iters 5 --eval-batch-size 8 \
  --sample-every 0 --ckpt-every 100 --keep-ckpts 1 \
  --out-dir out/smoke-data-v2
```

| 项 | 结果 |
|---|---|
| 200 步 | val **6.5888** · 纯训练 **53,091 tok/s** · peak **10.51GB** · 13,107,200 token · 4m12s |
| 续训 | `--max-steps 210 --resume auto`：`step=200 / total=210` 接上，val 6.5755 · 52,850 tok/s · exit 0 |
| 日志 | `logs/smoke-data-v2-20261211-003309.log`（200 步）+ `...-003737.log`（续训）+ `loss_curve.csv` + `exit` |

## 3. AC3 判定

| # | 判据 | 结果 |
|---|---|---|
| AC3.1 | EXIT:0；峰值 ≤12GB；无 OOM | **PASS**：exit 0 · 10.51GB |
| AC3.2 | 纯训练 ≥45,000 tok/s | **PASS**：53,091（续训 52,850） |
| AC3.3 | loss 总体下降、无 NaN | **PASS**：loss 6.99（120 步）→ 6.70（200 步），val 6.59 |
| AC3.4 | `--resume auto` 续训对账 | **PASS**：从 step 200 续到 210，val 6.5755 |

## 4. 发现与教训

1. **HF Xet 通道卡死**：SkyPile 末 2 个文件在 Xet 路径上停 4 小时（`No local file found. Retrying..`）；`HF_HUB_DISABLE_XET=1` 走 HTTP 重下 3.84GB，7 分钟通过。以后大文件下载失败先切 Xet 开关。
2. **管道吞退出码**：`python ... | tee log` 的后台任务返回 tee 的 0，掩盖了脚本失败。重跑与后续全量构建统一加 `set -o pipefail`；验收以 receipt status 为准。
3. **`train.py` 即使 `--eval-every 0` 也构造 FixedValData**：val 必须 ≥ `eval-batch-size × eval-iters × 1024`。冒烟 val 300k 用 `8×5`（40,960 token）通过；全量 val 4M（3,906 块）对学生默认 640 块足够。
4. SkyPile 跨 dump 重复 5.54%，在 10.5% 过滤余量内；全量构建时需盯 `by_source.weight_actual` 与来源耗尽 warn。