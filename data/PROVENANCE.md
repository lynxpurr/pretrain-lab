# PROVENANCE — 数据出处与指纹（Day 0 预下载起即记账）

> 纪律（PLAN §6-6，平移自 finetune-lab）：每份数据落位即录来源、许可证、指纹；语料分片 / tokenizer / SFT 数据三表分开记。**指纹不一致 = 数据被动过，先查再训。**

## 预训练语料（Day 2 产出 memmap 分片）

| 数据集 | 来源与版本 | 许可证 | 规模 | 指纹（sha256 前缀） | 落位 |
|---|---|---|---|---|---|
| FineWeb-Edu sample-10BT（英文主力） | HF `HuggingFaceFW/fineweb-edu` @ main，经 hf-mirror（2026-11-18 Day 0 下载，14 个 parquet 分片） | ODC-BY v1.0（另受 CommonCrawl ToU 约束） | 27.85GB（上游名义 10B GPT-2 token；本仓 32k BPE 实测 4.259 bytes/token → 全库约 **6.5B token**） | 14 片各自前缀见 `data/raw/SHA256SUMS`（首片 `b1ba7b2ce4cb5ea6`，末片 `b393f51fefab26cd`） | `data/raw/fineweb-edu/sample/10BT/` |
| minimind pretrain_t2t（中文主力） | HF `jingyaogong/minimind_dataset` @ main，经 hf-mirror（ModelScope 无此库，回落渠道）；现行文件名对照 minimind 仓 README L122-423 | Apache-2.0 | 8.275GB（中英混合、中文为主；本仓 32k BPE 实测 4.974 bytes/token → 全库约 **1.66B token**） | `31efc9a6fa743076` | `data/raw/minimind_dataset/pretrain_t2t.jsonl` |
| Day 1 字符级切片（字符级闭环专用，可再生产物） | 从 pretrain_t2t 流式切片：train 301,469,872 / val 3,010,935 字符，词表 11,765（覆盖 99.9968%），文档级切分 | 继承上游 Apache-2.0 | train.bin 575.0MB + val.bin 5.7MB | train `00ad3d6eda6fe4ed` · val `2820a2563965c0e8` · meta `b6ce2b1a9068eee9`（全量见 `data/day1-char20m/SHA256SUMS`） | `data/day1-char20m/`（重跑 `tools/prepare_char20m.py` 可再生） |

> 原始下载层全量指纹 = `data/raw/SHA256SUMS`（17 条，Day 0 记账）；Day 1 字符级切片 = `data/day1-char20m/SHA256SUMS`（3 条）；Day 2 tokenizer = `data/tokenizer-32k/SHA256SUMS`（3 条）；Day 2 memmap 分片 = `data/shards/SHA256SUMS`（7 条）——各层均入库（PLAN §6-6）。

### v2 预训练语料（2026-12-10 下载，manifest 驱动；30B 目标）

> 目标 mixture：30B token，en:zh ≈ 60:40。manifest = `data/manifests/zhenlm-140m-30b.json`（pin revision + 98 文件清单 + LFS sha256 + 权重）；下载收据 = `data/manifests/zhenlm-140m-30b.receipt.json`（逐文件 size/sha256 校验）。本次只取各库切片，不整库下载。

| 数据集 | 来源与版本 | 许可证 | 规模（切片） | 指纹（sha256 前缀，manifest 期望值） | 落位 |
|---|---|---|---|---|---|
| FineWeb-Edu sample-100BT（英文，35/140 文件） | HF `HuggingFaceFW/fineweb-edu` @ `87f09149ef47…`（2026-12-10 经 HF 直连） | ODC-BY 1.0 + Common Crawl ToU | 75.3GB；32k BPE 实测 4.268 bytes/token → ~17.69B token | 首文件 `955ff462f3db09a5`（全量见 receipt） | `data/raw/fineweb-edu-100bt/sample/100BT/` |
| Cosmopedia v2（英文合成，18/104 文件） | HF `HuggingFaceTB/smollm-corpus` @ `3ba9d6057741…` | ODC-BY（smollm-corpus 卡；Cosmopedia v0.1 单独 Apache-2.0） | 21.2GB；实测 4.673 bytes/token → ~4.53B token | 首文件 `5a25721146377d6e` | `data/raw/cosmopedia-v2/cosmopedia-v2/` |
| SkyPile-150B（中文，45/437 文件，保留 35 + 最大间隙补 10） | HF `Skywork/SkyPile-150B` @ `d6395caa3005…` | Skywork Community License（允许商用，需遵守条款） | 70.0GB；实测 3.980 bytes/token → ~17.58B 毛 token（首轮 30B 构建实测跨 dump 重复 13.40% → 有效约 15.2B） | 首文件 `e4fbc97c5697c66b` | `data/raw/skypile-150b/data/` |

> 合计 98 文件 / 166.5GB / ~39.8B 毛 token（30B 目标留过滤/重复余量：en 有效 ~20.8B vs 18B，zh 有效 ~15.2B vs 12B）。配比权重：FineWeb-Edu 0.4735 / Cosmopedia 0.1253 / SkyPile 0.4012。构建与判据见 `specs/2026-12-10-data-v2-30b.md`；分片产物 `data/shards-zhenlm-140m-30b-v2/`（构建后回填指纹）。**下载校验：2026-12-11 03:36 receipt `status=ok`，98/98 文件 size + LFS sha256 全通过**（SkyPile 末 2 文件首轮 Xet 通道卡死，切 `HF_HUB_DISABLE_XET=1` 重下后通过）。**第 1 次 30B 构建（84 文件版）因 SkyPile 跨 dump 重复 13.40% 耗尽、en:zh 漂到 60.62:39.38，按冻结判据判 FAIL，分片留档 `data/shards-zhenlm-140m-30b/` 不用于训练；扩切片后重建 v2。**

## Memmap 分片（Day 2 产出，训练集）

| 件 | 构成 | 规模 | 指纹（sha256 前缀） |
|---|---|---|---|
| train 分片 `shard-000…005.bin` | 32k BPE token 流，en:zh = 60:40（token 级），每文档尾接 `<|endoftext|>`(0)；每片 536,870,912 token（末片 315,645,440） | 合计 **3,000,000,000 token** / 6.0GB | `f60bfe17` · `3fcba79b` · `00cea4c7` · `72a601f6` · `b8bb1577` · `ffe7068a` |
| `val.bin` | 文档级 `hash % 500` 留出，en 2.4M / zh 1.6M | 4,000,000 token / 7.6MB | `a549752d` |
| `data/bpe-smoke/` | shard-000 头部切片（train 50M + val 2M），换轨冒烟专用 | 50M + 2M token | 可再生（`build_shards.py` 自动生成） |

> 全量指纹与分片 token 数见 `data/shards/SHA256SUMS` + `meta.json`；构建证据 = `reports/2026-11-18-day2-shards.md`（实测去重率 en 0.68% / zh 0.00%，值域 max_id=31999）。**指纹一致性检查**：`cd data/shards && sha256sum -c SHA256SUMS`（2026-11-18 全 OK）。

### v2 30B 分片（2026-12-11 构建，训练用）

| 件 | 构成 | 规模 | 指纹（sha256 前缀） |
|---|---|---|---|
| train 分片 `shard-000…027.bin` | 32k BPE，三来源加权（FWE 35 / Cosmopedia 18 / SkyPile 45；target 0.47346 / 0.125297 / 0.401243），每文档尾接 `<|endoftext|>`(0)；2GB/片 | 合计 **30,000,000,000 token** / 56GB | 首 `be3b635e` · 末 `5fc2141d`；全量见 `data/shards-zhenlm-140m-30b-v2/SHA256SUMS` |
| `val.bin` | 文档级 `hash % 500` 留出，en 2.40M / zh 1.60M（4,799 docs） | 4,000,000 token / 7.6MB | `7f7fd828` |

> 构建证据 = `reports/2026-12-10-data-v2-build-30b.md`（attempt 1 因 SkyPile 耗尽配比漂移 FAIL，留档 `data/shards-zhenlm-140m-30b/` 不用于训练；attempt 2 PASS）。`max_id=31999 < 32000`；`cd data/shards-zhenlm-140m-30b-v2 && sha256sum -c SHA256SUMS` 全 OK（2026-12-11）。smoke 切片 = `data/bpe-smoke-zhenlm-140m-30b-v1/`（train 50M + val 2M，可再生）。

## 模型 checkpoint（本地产物，gitignore；指纹用于对账/续训）

| 件 | 来源 | 规模 | 指纹（sha256 前缀） | 落位 |
|---|---|---|---|---|
| day1-char20m last.pt | Day 1 字符级 20M 终版（step 33000，val 1.5599，含 optimizer 态） | 266.7MB | `5d97b5f73852a2e9` | `out/day1-char20m/last.pt`（`reports/2026-11-18-day1-char20m.md` 有完整配置与复现命令） |
| day3-50m last.pt | Day 3 50M 30min 预注册跑终版（d576/L8/H9 = 50,292,288；step 3292，val 3.6377，含 optimizer + 三路 RNG 态） | 603.6MB | `71fc274be289c3c2` | `out/day3-50m/last.pt`（`reports/2026-11-18-day3-50m-30min.md`） |
| day3-140m-probe last.pt | Day 3 140M 探针（d768/L16/H12 = 137,847,552；step 40，val 8.9169；门①判定用） | 1.65GB | `df8fc7ac351415db` | `out/day3-140m-probe/last.pt`（`reports/2026-11-18-day3-140m-probe.md`） |
| **main140m last.pt** | **Day 4~5 正式主训练终版**（d768/L16/H12 = 137,847,552；step 45,777 · 3,000,041,472 token · **val 2.7709** · 52,171 tok/s · 16h07m41s；含 optimizer + 三路 RNG 态） | 1.65GB | `0c0096cc172e8a58` | `out/main140m/last.pt` + **谱系 46 个 `ckpt-XXXXXXX.pt`**（step 1000…45777，共 73GB）（`reports/2026-11-19-day4-main140m.md`） |
| **sft-v1 last.pt** | **Day 5 SFT v1 终版**（同架构 137,847,552；3,815 步 / 250M token / **SFT val 1.5515** / 1h19m26s；含 optimizer 态） | 1.65GB | `853322df4583bfa2` | `out/sft-v1/last.pt`（`reports/2026-11-19-day5-eval.md` · `...-sft-v1.log`） |
| **sft-v2 last.pt** | **Day 7 SFT v2 终版（原部署，至 2026-11-20）**（`data/sft-mix-v2`；3,815 步 / 250M token / **SFT val 1.6038** / 1h19m46s / 52,825 tok/s；含 optimizer 态） | 1.65GB | `a81c3480f4b63366` | `out/sft-v2/last.pt`（`reports/2026-11-19-day7-sft-v2.{log,csv}` · `...-eval-v2b.md`） |
| **sft-v2b last.pt** | **Day 7 SFT v2b（数学保护消融，不部署）**（`data/sft-mix-v2b`；3,815 步 / 250M token / **SFT val 1.5981** / 1h19m23s；含 optimizer 态） | 1.65GB | `44856617008a1e10` | `out/sft-v2b/last.pt`（`reports/2026-11-19-day7-sft-v2b.{log,csv}`） |
| **sft-v2c last.pt** | **Day 8 SFT v2c（选择性数学保护 + 英文再平衡消融，不部署）**（`data/sft-mix-v2c`；3,815 步 / 250M token / **SFT val 1.6018** / 1h19m40s / 52,925 tok/s / 题库 17-18；含 optimizer 态） | 1.65GB | `6c12947bb3a56dd5` | `out/sft-v2c/last.pt`（`reports/2026-11-20-day8-sft-v2c.{log,csv}` · `...-day8-eval.md`） |
| **sft-v2d last.pt** | **Day 8 机动窗口 SFT v2d（复读压制 + translate 方向 + 格式补强消融，不部署）**（`data/sft-mix-v2d`；3,815 步 / 250M token / **SFT val 1.6059** / 1h19m44s / 52,851 tok/s / **rep-4 0.084 + rubric 6/8 双项最佳**；含 optimizer 态） | 1.65GB | `fe972eed11aa599b` | `out/sft-v2d/last.pt`（`reports/2026-11-20-v2d-sft.{log,csv}` · `...-v2d-eval{,-rubric}.md` · `...-v2d.md`） |
| **sft-v2e last.pt** | **Day 8 机动窗口第 2 轮 SFT v2e（去污 + translate 精确对 + math ×2 + en_flu 降采样；五项判据全过，**2026-11-20 起部署**）**（`data/sft-mix-v2e`；3,815 步 / 250M token / **SFT val 1.6065** / 1h19m19s / 53,098 tok/s / **rep-4 0.055 全系最低 + 题库 17/18 去污后**；含 optimizer 态） | 1.65GB | `984a25c4d59e36a4` | `out/sft-v2e/last.pt`（`reports/2026-11-20-v2e-sft.{log,csv}` · `...-v2e-eval{,-rubric}.md` · `...-v2e.md`） |
| **sft-lora-r8-5e4 last.pt** | **Day 7 LoRA r=8 终版（v2 数据，merged；1.20% 可训练；val 1.8253 / 题库 15-18 / rep-4 0.260；1 epoch 欠拟合，不部署）** | 526MB（model-only）+ adapter 6.5MB | `81fbbf0840ed56c1`（adapter `94ce1732659ec48c`） | `out/sft-lora-r8-5e4/last.pt` / `adapter.pt`（`reports/2026-11-19-day7-lora-5e4.log` · `...-eval-lora.md`） |
| **sft-lora-r12-5e4 last.pt** | **Day 10 LoRA r=12 容量对照（v2 数据，merged；1.79% 可训练 = 2,506,752；val 1.8054 / 题库 15-18 / rubric 5-8 / rep-4 0.249 / peak 9.76GB；1 epoch 仍欠拟合，不部署）** | 551MB（model-only）+ adapter 10MB | `4d57b10cb7bcf169`（adapter `c96a4d5a661d2c93`） | `out/sft-lora-r12-5e4/last.pt` / `adapter.pt`（`reports/2026-11-20-lora-r12-sft.{log,csv}` · `...-lora-r12-eval{,-rubric}.md`） |
| **sft-lora-r12-5e4-2ep last.pt** | **Day 12 LoRA r=12 2 epochs（v2 数据，merged；唯一变量 = target-tokens 500e6；val 1.7921 / dev 15-18 / rep-4 0.176 / holdout v3 人工 48/90；"epochs 有贡献但未收敛过半"，不部署）** | 551MB（model-only）+ adapter 10MB | `6eb9a7e6018276a2` | `out/sft-lora-r12-5e4-2ep/last.pt` / `adapter.pt`（`reports/2026-11-21-lora-r12-2ep.md` · `...-lora-r12-2ep-sft.log` · `...-lora-r12-2ep-loss_curve.csv`） |

| **zhenlm-140m-30b last.pt** | **数据 v2 30B 全量训练终版**（d768/L16/H12 = 137,847,552，与 main140m 同构；step 457,764 · 30,000,021,504 token · **val 2.7868（v2 新分布，不与旧 2.7709 比）** · 51,270 tok/s · 163h49m47s · 0 中断；含 optimizer + RNG 态） | 1.6GB | `3bad0e9c0cce5e45` | `out/zhenlm-140m-30b/last.pt` + 滚动 ckpt 450k/455k/457,764（证据 `reports/2026-12-11-zhenlm-140m-30b.md`） |
| **sft-v2e-30b last.pt** | **30B 底座 + v2e 配方 SFT（2026-12-18，受控对比胜出，2026-12-18 起部署）**（`data/sft-mix-v2e` 原样；3,815 步 / 250M token / **SFT val 1.4848** vs v2e 1.6065 / 1h19m16s；同场评测 holdout 60/90 vs 59、rep-4 0.106 vs 0.138、dev 16/18 vs 17/18；translate +3 / calibration −2；含 optimizer 态） | 1.6GB | `0177c3a1522fdd48` | `out/sft-v2e-30b/last.pt`（证据 `reports/2026-12-18-sft-v2e-30b.md` · 部署 `reports/2026-12-18-deploy-v2e30b.md`） |
| **sft-v2h-30b last.pt** | **校准修复变体（v2e + calib-repeat 9，2026-12-18，FAIL 不部署）**（`data/sft-mix-v2h`；3,815 步 / SFT val 1.4862；同场 holdout **56/90**、calibration **3/6**、fact-en 2/7——过度拒答外溢；含 optimizer 态） | 1.6GB | `8ff7c76f09a38e41` | `out/sft-v2h-30b/last.pt`（证据 `reports/2026-12-18-sft-v2h-30b.md`） |
| **sft-v2i-30b last.pt** | **校准修复终轮变体（v2e + 66 条靶向对照，2026-12-18，FAIL 不部署）**（`data/sft-mix-v2i`；3,815 步 / SFT val 1.4866；同场 holdout **55/90**、**calibration 5/6（2044 修复、2034 仍编造）**、explain/fact/identity/reason/math 各 −1——零和；含 optimizer 态） | 1.6GB | `8bd0aa568002b215` | `out/sft-v2i-30b/last.pt`（证据 `reports/2026-12-18-sft-v2i-30b.md`；样本 `specs/2026-12-18-v2i-calibration-additions.jsonl` `5f72f88b…`） |
| **sft-v2j-30b last.pt** | **身份改写轮（源改写 + 45 增补，2026-12-18，FAIL 不部署）**（`data/sft-mix-v2j`：源 = `tools/rewrite_identity_source.py` 改写 sft_t2t_mini 助手轮 9,112 行（sha `634343eff498bf18`，0 残留，第三方提及保留）；3,815 步 / SFT val 1.4825；**中文身份改口 ZhenLM 达成、10 探针 0 自称 minimind**，但 G1 5/10（英文 Qwen/Alibaba 冒充句不在规则内）+ G5 4 翻转；holdout 58/90 · identity 5/5 · calib 6/6 系关键词假阳性；含 optimizer 态） | 1.6GB | `658a5c23ce84869e` | `out/sft-v2j-30b/last.pt`（证据 `reports/2026-12-18-sft-v2j-30b.md`；增补 `specs/2026-12-18-v2j-identity-additions.jsonl` `ca0a67ea…` · 探针 `specs/2026-12-18-v2j-identity-probes.json`） |
| **sft-v2k-30b last.pt** | **身份改写终轮（v2j + Qwen 自称对话丢弃 98 条 + 53 增补，2026-12-18，FAIL 收案不部署）**（`data/sft-mix-v2k`：源 `data/sft-source-v2k/` sha `ab5375a3761840c6`；3,815 步 / SFT val 1.4875；**118 题扫描 minimind/Qwen/Alibaba 假自称全消**、zh 一律自报 ZhenLM、translate 8/14 历史最好、无回归；G1 5/10（剩 jingyaogong 开发者题 + en OpenAI yes-bias）+ G2 identity 2/5（2 题系关键词陈旧，诊断重打 4/5）；含 optimizer 态） | 1.6GB | `7f9c1e2bebfc9237` | `out/sft-v2k-30b/last.pt`（证据 `reports/2026-12-18-sft-v2k-30b.md`；增补 `specs/2026-12-18-v2k-identity-additions.jsonl` `c79cfd72…`） |

## 部署产物（GGUF，本地产物 gitignore；指纹用于对拍/回滚）

> 2026-11-22：公开模型家族更名为 **ZhenLM-140M**；GGUF 文件名与 Ollama tag 同步更新，SHA256 不变。历史 `reports/` 保留旧名。

| 件 | 来源 | 规模 | 指纹（sha256 前 16） | 落位 |
|---|---|---|---|---|
| `ZhenLM-140M-SFT-v2e-f16.gguf` | **v2e 部署导出**（q/k permute 同 Day 7；Ollama q8/q4 均由此量化） | 326MB / 147 tensors | `eee108223b9c0278` | `out/gguf/ZhenLM-140M-SFT-v2e-f16.gguf`（对拍表 = `reports/2026-11-20-deploy-v2e.md` §2） |
| `ZhenLM-140M-SFT-v2e-30b-f16.gguf` | **v2e-30b 部署导出（2026-12-18 起现役）**（30B 底座；q/k permute 同先例） | 312MB / 147 tensors | `dc2a5f5382684868` | `out/gguf/ZhenLM-140M-SFT-v2e-30b-f16.gguf`（对拍 **F16 6/6 逐字** = `reports/2026-12-18-deploy-v2e30b.md` §2；HF safetensors `be109a4183be08b2`） |
| `ZhenLM-140M-SFT-v2e-30b-Q8_0.gguf` | **部署默认量化档**（`/usr/local/lib/ollama/llama-quantize` Q8_0） | 166MB | `ecc31bfc1e5ff22b` | `out/gguf/ZhenLM-140M-SFT-v2e-30b-Q8_0.gguf` · Ollama tag `zhenlm-140m-sft-v2e-30b-q8`（对拍 5/6 逐字 + 1 尾变体，新学能力保住；v2e 旧 tag 全保留可回滚） |

> 量化档：`zhenlm-140m-sft-v2e`（F16）· **`zhenlm-140m-sft-v2e-q8`（Q8_0，部署默认）** · `zhenlm-140m-sft-v2e-q4`（Q4_K_M，**不推荐**——吃掉 math 42/translate 新学能力）。旧 v2 tag 全部保留（回滚 <1min）。

## 发布导出产物（2026-11-21，公开发布 Phase 1）

| 件 | 格式 | 规模 | 指纹（sha256 前 16） | 落位 |
|---|---|---|---|---|
| v2e HF fp16（tied） | `LlamaForCausalLM` safetensors | 262.9 MiB / 137,847,552 参数 | `7d1c2f0c4657c2a2` | `out/hf-sft-v2e/`（对拍 = `reports/2026-11-21-release-model-export.md`） |
| v2e Q8_0 GGUF（独立文件） | GGUF Q8_0 | 174 MB / 147 tensors（114 Q8_0 + 33 F32） | `8b64b66898eef9f5` | `out/gguf/ZhenLM-140M-SFT-v2e-Q8_0.gguf`（与部署 tag 输出逐字一致） |
| v2e F16 GGUF | GGUF F16 | 326 MB | `eee108223b9c0278` | `out/gguf/ZhenLM-140M-SFT-v2e-f16.gguf` |

> `RELEASE_SHA256SUMS` 为发布校验清单。HF 导出用 `--tie-embeddings` 省略重复 `lm_head`，参数量 = 137,847,552；PyTorch vs HF greedy 30/30 逐 token 一致。

## v2e-30b HF 公开发布（2026-12-18，Phase 2）

| 件 | 格式 | 规模 | 指纹（sha256 前 16） | 落位 |
|---|---|---|---|---|
| v2e-30b HF fp16（tied） | `LlamaForCausalLM` safetensors | 262.9 MiB / 137,847,552 参数 | `be109a4183be08b2` | `out/hf-release-v2e-30b/` → [HF `lynxpurr/ZhenLM-140M-SFT-v2e-30b`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b)（含 `last.pt` `0177c3a1522fdd48` 供 eval 复现） |
| v2e-30b Q8_0 GGUF | GGUF Q8_0（部署默认档） | 166 MiB | `ecc31bfc1e5ff22b` | [HF `…-30b-GGUF`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b-GGUF)（与本地 `out/gguf/` 及 Ollama tag 同字节） |
| v2e-30b F16 GGUF | GGUF F16 | 311 MiB | `dc2a5f5382684868` | 同上仓 |

> 发布记录 = `reports/2026-12-18-hf-release-v2e30b.md`（模型卡诚实口径：稳健项 loss/PPL/rep-4，噪声项 holdout +1；calibration −2 与两轮修复负结果如实入卡；SkyPile Skywork Community License / ODC-BY 出处在 NOTICE+DATA_LICENSE）。v2e（3B 底座）双仓不动，继续在线。

## Tokenizer（Day 2 产出）

| 件 | 训练语料 | 词表 | 指纹 | 落位 |
|---|---|---|---|---|
| `tokenizer-32k`（BPE + ByteLevel） | zh：pretrain_t2t 头部 300MB（415,045 docs）+ en：fineweb-edu 头部 300MB（61,842 docs）；各留出 5MB 评测 | **32,000**（specials：`<|endoftext|>`=0 / `<|im_start|>`=1 / `<|im_end|>`=2） | tokenizer.json `05e9ef17eda551bf` · vocab.json `5928cdf631e91e1d` · merges.txt `4189dd83aeadce9c`（全量 `data/tokenizer-32k/SHA256SUMS`） | `data/tokenizer-32k/`（重跑 `tools/train_tokenizer.py` 可再生，~4.5 min；压缩率读数 = `reports/2026-11-18-day2-tokenizer.md`） |

## SFT 数据（Day 4 构建）

| 数据集 | 来源 | 格式 | 指纹 | 落位 |
|---|---|---|---|---|
| minimind sft_t2t_mini（D-10 选项 A 的 SFT 底稿，Day 4 构建 chat 模板） | HF `jingyaogong/minimind_dataset` @ main（hf-mirror），Apache-2.0 | jsonl（t2t 对话，短序列） | `abb1e76b2056e147` | `data/raw/minimind_dataset/sft_t2t_mini.jsonl` |
| minimind dpo（Day 8 任选备用） | 同上 | jsonl | `ee934a8a455ccc99` | `data/raw/minimind_dataset/dpo.jsonl` |

> SFT 构建纪律（PLAN 风险表）：正式 SFT 集须混 20~30% 预训练语料防幻觉加重；Belle 备选未下载，需要时再按本表格式补录。

### SFT 训练集 `data/sft-mix/`（Day 4 构建，`tools/build_sft.py`）

| 件 | 构成 | 规模 | 指纹（sha256 前 16） |
|---|---|---|---|
| `train.bin` + `train.labels.bin` | minimind `sft_t2t_mini` 404,210 条对话（模板 `<\|im_start\|>{role}\n{content}<\|im_end\|>\n`，assistant-only mask）+ **25% 预训练块**（`data/shards` 随机窗口，全 mask） | **250,001,408 token**（244,142 块 × 1024；监督 token 195,371,224 = 78.15%） | `f60b3b5cdba43cfd` / `ca1e50d4e108650e` |
| `val.bin` + `val.labels.bin` | 同分布的文档级留出（`blake2b64(line) % 100 == 0`，4,281 条对话） | 2,001,920 token（监督占比 71.05%） | `8287b49028dd2f58` / `1a5184449637176b` |

> 构建 4.0 min · `block_size` 1024 · 长会话截断 1,012 条（0.11%）· 分段编码 vs 整段编码抽样自检 30 例全过 · 全量 `data/sft-mix/SHA256SUMS`。重建：`.venv-pre/bin/python -I tools/build_sft.py --max-tokens 250e6 --val-tokens 2e6 --pretrain-ratio 0.25`。

### SFT v2 补充样本 `data/sft-extra-v2/`（Day 7 生成，`tools/gen_sft_v2_extra.py`）

| 件 | 构成 | 规模 | 指纹（sha256 前 16） |
|---|---|---|---|
| `calibration.jsonl` | 校准/拒答：未来事件 / **错误前提**（如"2027 年世界杯"）/ 实时信息 / 隐私 / 不可验证 / 已知事实对比（同对话先答已知再拒答未知） | **1,628** 条唯一对话（v2e 去污后；构建重复 3× → 4,884 条曝光） | `ae85c87fa74a2d9c` |
| `format.jsonl` | 格式硬约束：只回答数字算术（2..12 组合）/ 一句话 / 不超过 N 字 / 列出 3 条 | **979** 条唯一对话（v2e 去污后；构建重复 3× → 2,937 条曝光） | `2a62e14d9e9402bf` |
| `helpful.jsonl` | 中英良性问题正例（描述海洋/解释概念/翻译/写代码），对冲 v1 英文拒答模板泄漏 | **60** 条唯一对话（重复 3× → 180） | `aec1bc1e096a2f4f` |
| `concise.jsonl`（**Day 8 机动窗口新增**） | 复读三题题型（介绍/假设/tell me about）的**中等长度连贯正例**（2~3 句、150~350 字符、不含编号列表行）；中文介绍 20 + 中文假设 10 + 英文 fluency 20 | **50** 条唯一对话（repeat 3 → 150） | `b197ba8133f99d0f`（v2e 去污后） |
| `translate.jsonl`（**v2e 新增**） | 翻译指令精确对：英→中 15 句 + 中→英 15 句（指令 + **直接译文**，模板轮换；避开 18 题评测原句） | **30** 条唯一对话（repeat 6 → 180） | `0adb7f322b3898de` |

> 生成器确定性（seed 20261119；`zlib.crc32` 替代 Python 内置 hash）· 全量 `data/sft-extra-v2/SHA256SUMS`（Day 7 = 3 条 → v2d = 4 条 → **v2e = 5 条**）。**v2e 评测去污（2026-11-20）与 Day 11 勘误**：12 处同型变体替换（calibration 跳 2027 世界杯组合 1,630→1,628；format ARITH 排除 (3,5)/(7,6)、989→979；brevity/list3/helpful/concept 换知识点；concise 换 3 条）。但**去污不彻底**：`assert_no_eval_leak` 的 `len(prompt)>=8` 守卫 + 只去空白的 norm 让短 prompt 被静默跳过，dev 的 `一年有几个月` / `3 加 5 等于多少` 仍以 brevity 变体留在训练集（各 2 条，共 4 条）——"复扫 0 撞车"是假阴性。**Day 11 已修断言**（去所有非单词字符、取消长度守卫、内置已知撞车自测、同时查 dev+holdout）并新增独立检查器 `tools/check_eval_leak.py`；复扫见 `reports/2026-11-20-eval-leak-recheck.md`。**因此 v2e 是"部分干净"（2 题残留），v1 才是完全干净基线；v2e 的干净子集 = 15/16。**

### SFT v2 训练集 `data/sft-mix-v2/`（Day 7 构建，`tools/build_sft_v2.py`）

| 件 | 构成 | 规模 | 指纹（sha256 前 16） |
|---|---|---|---|
| `train.bin` + `train.labels.bin` | 同 v1 模板/掩码/25% 预训练混入，但采样改为：校准样本注入 + 格式样本 2× + **列表类（assistant 任一段 ≥5 编号行）保留 1/5**；共 616,836 条对话（含补充样本 7,048 条） | **250,001,408 token**（244,142 块 × 1024；监督 token 189,032,362 = 75.61%；列表类占比 **9.33%** ≤15%） | `0f14875b7d5d3ff8` / `b7d822c1e18c9ba4` |
| `val.bin` + `val.labels.bin` | **直接复用 v1 val**（同一 `blake2b64(line)%100` 留出、4,281 条对话 / 2,001,920 token）——v2 因降采样读得更远，重建 val 会破坏 v1/v2 可比性 | 2,001,920 token（监督占比 71.05%） | `8287b49028dd2f58` / `1a5184449637176b`（**与 v1 逐字节相同**） |

> 构建 5.2 min · 段级 mask 自检 **300 块 / 3,155 段 / 0 违规** · 长会话截断 850 条 · 全量 `data/sft-mix-v2/SHA256SUMS`。重建：`.venv-pre/bin/python -I tools/build_sft_v2.py --listy-keep-den 5 --calib-repeat 3 --format-repeat 2 --helpful-repeat 3`。**供给实测修正**：HANDOFF 原会话级 grep 的"列表类 28.5%"是 `"5."` 粗口径；assistant 侧 ≥5 编号行实测 **34.2% 全库 / 前 40 万条 46%**，故 50% 降采样不足以到 ≤15%，改保留 1/5（列表类 9.33%）。

### SFT v2b 训练集 `data/sft-mix-v2b/`（Day 7 二次修正：数学保护）

| 件 | 构成 | 规模 | 指纹（sha256 前 16） |
|---|---|---|---|
| `train.bin` + `train.labels.bin` | 与 v2 同模板/掩码/25% 混入/补充样本；**数学/推理样本豁免列表降采样**（用户句含数学关键词+数字，或答案含公式/等式），非数学列表类仍保留 1/5 | **250,001,408 token**（244,142 块 × 1024；监督 token 191,451,932 = 76.58%；列表类占比 **13.53%** ≤15%；共 557,651 条对话） | `87afa4320a3057fb` / `e493d29ded892e38` |
| `val.bin` + `val.labels.bin` | **复用 v1 val**（与 v1/v2 逐字节相同） | 2,001,920 token（4,281 条对话） | `8287b49028dd2f58` / `1a5184449637176b` |

> 构建 4.7 min · 段级 mask 自检 **300 块 / 2,755 段 / 0 违规** · 数学列表类保留 23,253 条 · 全量 `data/sft-mix-v2b/SHA256SUMS`。重建：`.venv-pre/bin/python -I tools/build_sft_v2.py --out-dir data/sft-mix-v2b --listy-keep-den 5 --protect-math --calib-repeat 3 --format-repeat 2 --helpful-repeat 3`。**动机**：v2 评测发现 `math-add`/`math-mul` 算术回归（3+5=15、7×6=72）——列表降采样误伤长数学推理；v2b 保留数学样本、仍压非数学列表癖。

### SFT v2c 训练集 `data/sft-mix-v2c/`（Day 8 三次修正：选择性数学保护 + 英文再平衡）

| 件 | 构成 | 规模 | 指纹（sha256 前 16） |
|---|---|---|---|
| `train.bin` + `train.labels.bin` | v2 全部规则 + **①选择性数学保护**（仅 assistant 等式行 ≥3 的数学列表豁免降采样，写入 6,243 条）+ **②英文拒答保留 1/2**（seen 4,722 → 砍 2,383/留 2,339；分支先于 calib）+ **③英文正例 hash 1/5 选中上采样 2×**（写入 32,754 条） | **250,001,408 token**（244,142 块 × 1024；监督 token 190,404,355 = 76.16%；列表类占比 **10.55%**（v2 9.33% ↔ v2b 13.53%）；共 587,344 条对话） | `dd37d749e65624c2` / `929abe8a343ef6f4` |
| `val.bin` + `val.labels.bin` | **复用 v1 val**（与 v1/v2/v2b 逐字节相同） | 2,001,920 token（4,281 条对话） | `8287b49028dd2f58` / `1a5184449637176b` |

> 构建 4.8 min · 段级 mask 自检 **300 块 / 2,966 段 / 0 违规** · 全量 `data/sft-mix-v2c/SHA256SUMS`。重建：`.venv-pre/bin/python -I tools/build_sft_v2.py --out-dir data/sft-mix-v2c --listy-keep-den 5 --protect-math-short --en-refusal-keep-den 2 --en-helpful-upsample 5 --calib-repeat 3 --format-repeat 2 --helpful-repeat 3`。**动机**：v2 遗留数学弱 + en-fluency 拒答，v2b 全量豁免的 rep-4 代价 0.117 → 收窄豁免口径（等式行 ≥3 才豁免，eqrows 侦察 9,693/26,184）；英文拒答全库 21,345 条中 16,601 条集中 rows 800k-900k 桶（预算 n_read≈810k 截断不读到）→ 训练集内拒答密度 1.16%→0.40%。预注册判据：math 正确且纯数字 / rep-4 <0.08 / en-fluency 不拒答 / 题库 ≥16/18 / 预训练 PPL ≤10%。

### SFT v2d 训练集 `data/sft-mix-v2d/`（Day 8 机动窗口：复读压制 + 翻译方向 + 格式补强，v2c 规则全沿用）

| 件 | 构成 | 规模 | 指纹（sha256 前 16） |
|---|---|---|---|
| `train.bin` + `train.labels.bin` | v2c 全部规则 + **①长答案复读压制**（引导型短 prompt ∧ 答案 ≥600 字符 ∧ 非列表/数学/翻译题 → 保留 1/2：seen 12,803 → 砍 6,507/留 6,296）+ **②translate 方向上采样**（英 prompt→中 answer 非列表样本 3×：seen 702 → 写入 2,106）+ **③concise 正例注入**（50×3 = 150 条）+ **④format-repeat 2→3**（1,978→2,967 条） | **250,001,408 token**（244,142 块 × 1024，与 v1/v2/v2b/v2c 完全同预算；监督 token 189,128,818 = **75.65%**；列表占比 **10.15%**；共 613,180 条对话） | `c0ca8f54847f1897` / `5d1fcb790a0716de` |
| `val.bin` + `val.labels.bin` | **复用 v1 val**（与 v1/v2/v2b/v2c 逐字节相同） | 2,001,920 token（4,281 条对话） | `8287b49028dd2f58` / `1a5184449637176b` |

> 构建 5.0 min · 段级 mask 自检 **300 块 / 3,211 段 / 0 违规** · 全量 `data/sft-mix-v2d/SHA256SUMS`。重建：`.venv-pre/bin/python -I tools/build_sft_v2.py --out-dir data/sft-mix-v2d --listy-keep-den 5 --protect-math-short --en-refusal-keep-den 2 --en-helpful-upsample 5 --concise-repeat 3 --translate-upsample 3 --long-answer-keep-den 2 --format-repeat 3`。**侦察依据（`/tmp/v2d_recon*.py`，2026-11-20）**：①复读三题题型 = 引导型短 prompt（zh_flu 2,102 条 p50 614 字符 / zh_hyp 59,303 条 p50 329 / en_flu 122 条 p50 683）——长答案先验超出 140M 长文连贯能力；②英文长答案（≥1000 字符）几乎不在训练集（前 810k 行写入 0 条）→ 英文侧只能加正例对冲（concise EN 组）；③英→中池仅 608 条（0.22%）vs v2c 英→英上采样 32,754 条 → 方向先验被淹没。**对账**：长答案砍 6,507 条 ≈ 省 2.9M token、translate/concise/format 增 ~2.3M → n_read 延后 ~4%，v2c 各 seen/kept 类目微增（calib 3,039→3,158 / en_helpful_up 16,377→18,650 等），数学豁免 6,264 保持、列表 10.55%→10.15%。预注册判据：rep-4 <0.08 / translate-en2zh 恢复 / 题库 ≥16/18 / math 保持 8/42 / 预训练 PPL ≤10%。

### SFT v2e 训练集 `data/sft-mix-v2e/`（Day 8 机动窗口第 2 轮：translate 精确对 + math ×2 + en_flu 降采样 + **extras 评测去污**）

| 件 | 构成 | 规模 | 指纹（sha256 前 16） |
|---|---|---|---|
| `train.bin` + `train.labels.bin` | v2d 全部规则 + **①extras 评测去污**（12 处，见上）+ **②translate 精确指令对**（`translate.jsonl` 30×6 = 180 条，指令+直接译文）+ **③数学豁免 ×2**（`--math-upsample 2`：6,250 → 12,500 条，修 math-mul 组合记忆）+ **④en_flu 型不上采样**（`--en-flu-no-upsample`：770 条 en_flu 长答案由 2× 降 1×）；translate 方向池 3× 保留（517 → 1,551） | **250,001,408 token**（244,142 块 × 1024 同预算；监督 token 189,976,470 = **75.99%**；列表占比 **11.47%**（数学 ×2 抬 1.3pp，仍 ≤15%）；共 595,348 条对话） | `d78139af58cdd2a3` / `50bf76e58dbab665` |
| `val.bin` + `val.labels.bin` | **复用 v1 val**（逐字节相同） | 2,001,920 token（4,281 条对话） | `8287b49028dd2f58` / `1a5184449637176b` |

> 构建 4.8 min · 段级 mask 自检 **300 块 / 2,959 段 / 0 违规** · 全量 `data/sft-mix-v2e/SHA256SUMS`。重建：`.venv-pre/bin/python -I tools/build_sft_v2.py --out-dir data/sft-mix-v2e --listy-keep-den 5 --protect-math-short --en-refusal-keep-den 2 --en-helpful-upsample 5 --concise-repeat 3 --translate-upsample 3 --long-answer-keep-den 2 --format-repeat 3 --translate-ex-repeat 6 --math-upsample 2 --en-flu-no-upsample --skip-eval-leak-check`（**历史 v2e 复现专用**：已知 2 条 brevity 残留；新构建必须去掉该 flag，并先用 `tools/check_eval_leak.py` 确认 0 撞车）。**预注册判据**（HANDOFF §7，跑前落档）：rep-4 <0.08 / translate-en2zh 关键词过 / 题库关键词 ≥16-18 且语义 ≥17-18（去污后干净读数）/ math-add 8 + math-mul 42 / 预训练 PPL ≤10%。失败路径：两轮为限，不过则锁定 v2 进 Day 10。

### SFT v2g 训练集 `data/sft-mix-v2g/`（2026-11-23：翻译扩容 + calibration"存在但未知"）

| 件 | 构成 | 规模 | 指纹（sha256 前 16） |
|---|---|---|---|
| `train.bin` + `train.labels.bin` | v2e 全部规则 + **①翻译精确对 637 unique**（en→zh 324 / zh→en 313，模板 7 种/方向；`tools/translate_pairs_v2g.py`）**×3 = 1,911 条** + **②calibration 新增"存在但结果未知"90 条**（2040/2044/2046/2048/2050 × 世界杯/欧洲杯/夏奥/冬奥/两项金靴）+ **③brevity 去污**（`一年有几个月`/`3 加 5` → 换题，0 残留）+ **④奥运类未来样本结果词** `举办城市`→`金牌榜第一`（2028/2030/2032/2034 举办城市已是公开事实） | **250,001,408 token**（244,142 块 × 1024 同预算；监督 token 189,974,452 = **75.99%**；列表占比 **11.44%**；共 596,747 条对话） | `40e1d01417b3decc` / `f3161a9faae4ba99` |
| `val.bin` + `val.labels.bin` | **复用 v1 val**（逐字节相同） | 2,001,920 token（4,281 条对话） | `8287b49028dd2f58` / `1a5184449637176b` |

> 构建 4.9 min · 段级 mask 自检 **300 块 / 2,936 段 / 0 违规** · 全量 `data/sft-mix-v2g/SHA256SUMS`。重建：`.venv-pre/bin/python -I tools/build_sft_v2.py --out-dir data/sft-mix-v2g --listy-keep-den 5 --protect-math-short --en-refusal-keep-den 2 --en-helpful-upsample 5 --concise-repeat 3 --translate-upsample 3 --long-answer-keep-den 2 --format-repeat 3 --translate-ex-repeat 3 --math-upsample 2 --en-flu-no-upsample`（**不带** `--skip-eval-leak-check`；build 断言含 dev + holdout 30 + holdout v3）。**extras 层已随 v2g 重生成**（`data/sft-extra-v2/SHA256SUMS`：calibration `a702070788f0ebe3` / format `d7791108200178e5` / helpful `34902c9db1c1b738` / concise `0ad10ac45ecae16a` / translate `98239ab44fb9b900`）——复现 v2e 需 `git checkout 3e0cd42 -- tools/gen_sft_v2_extra.py tools/build_sft_v2.py` 后重跑生成器。eval：`reports/2026-11-23-v2g*.md`；**AC7 PASS**（翻译 8/14、calibration 严格 5/6），**AC6 rep-4 FAIL**（0.136）。

### 评测集 `data/eval/tests.json`（Day 5 立，Day 6 定档）+ `tests-holdout.json`（Day 10 立）

| 件 | 构成 | 规模 | 指纹（sha256 前 16） |
|---|---|---|---|
| `tests.json` | 自设计题库（dev 集）：事实 / 数学 / 身份 / 解释 / 翻译 / 总结 / 格式 / 代码 / 推理 / 校准 共 13 个 tag | 18 题（`expect_any` 规则判分） | `6c5bd1e92e4b4aba` |
| `tests-holdout.json` | **holdout 复核集（Day 10；v2 修订版）**：同 13 tag、同型变体，**双向三层去重 0 撞车**（vs tests.json / vs `sft-extra-v2/*` / vs minimind SFT 源 905,718 行 user 内容）；用于回答"dev 修复是否泛化"。初版 3 题近重复（2030 世界杯/光合作用/人工智能）+ 1 条上海已换题；**初版文件见 commit `7352e74`** | 30 题 | `e6e31aaa66597e03` |
| `tests-holdout-v3.json` | **holdout 扩容集（Day 12 立，Day 12 出题）**：v2 的 30 题 + 60 新题 = **90 题 / 13 tag**；能力型块 = math 14（多 operand/两位数/换序 3×13/英文/应用题）+ translate 14（双向 × 三种指令句式 + 习语探针）+ calibration 6（2044/2045/2046 避开 extras 年份覆盖 2027~2042）；出题避让规则见 spec `specs/2026-11-21-post-final-deepening.md` §7；**双向三层去重 EXIT 0**（首轮 23 处撞车换 8 题）+ v3↔dev 交叉 0 撞车 | 90 题 | `2539aa2ba2a41263` |

> 判分协议 = 统一 greedy + 关键词命中 + distinct-2/rep-4 + 人工 rubric 抽样（Day 6 定档，见 `reports/2026-11-19-day6-decode.md` §3）。holdout 复核的方法与人工修正见 `reports/2026-11-20-holdout-audit.md` / REPORT §5.2。

## 下载渠道备忘

- HuggingFace：`HF_ENDPOINT=https://hf-mirror.com`（国内受阻预案，PLAN 风险表）
- ModelScope：直连 + 断点续传实测经验（finetune-lab `notes/skills-map.md`：`--max-workers 8` 分片并发、换网口后重启下载进程）；**2026-11-18 实测 `jingyaogong/minimind_dataset` 在 ModelScope 不存在（"record not found"）→ minimind 数据走 hf-mirror，ModelScope 留给 Qwen 系模型**
- **hf CLI 坑（Day 0 实证）**：`hf download <repo> --include "a" "b" "c"` 中 `--include` 只吃第一个 pattern，其余被解析成位置参数文件名并告警 "Ignoring --include"——要么逐个文件用位置参数（`hf download <repo> file.jsonl`），要么 `--include` 传单个 glob（如 `"sample/10BT/*"`）
- minimind 数据文件已改版：`pretrain_hq/sft_512/sft_2043` → `pretrain_t2t(_mini)/sft_t2t(_mini)`，旧名 404，勿按旧文档下单
