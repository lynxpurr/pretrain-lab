# pretrain-lab

[v1.1.0 版本说明](docs/release-notes-v1.1.0.md) · [快速开始](docs/quickstart.md)

**ZhenLM-140M——一张 16GB 显卡从零训出的 137.8M 参数中英小模型。**

这不是一个要和开源大模型竞争的模型，而是一条完整、可复现的训练流程：
tokenizer → 3B token 预训练 → 六版 SFT → LoRA 消融 → manifest 驱动的 30B token
重训 → GGUF/Ollama 部署，每一步的证据都在 [`reports/`](reports/)。评测部分记录了
训练集污染、去重检查器假阴性的修复、90 题 holdout、47 题第二复核，以及数学/翻译
的失败模式。

**命名**：**ZhenLM**（真）是模型家族；"140M" 是家族标签（精确参数
137,847,552）；部署变体为 **SFT v2e-30b**（30B token 底座；3B 时代的 **v2e**
仍在线）。本仓库是 `pretrain-lab` 项目。

- **模型**：**ZhenLM-140M** · 137,847,552 参数 · d_model 768 · 16 层 · 12 头 · RoPE + RMSNorm + SwiGLU + tied embeddings · 32k BPE · 上下文 1024
- **预训练**：v1 3.0B token（FineWeb-Edu/minimind，16 h，val 2.7709）· v2 **30B token**——FineWeb-Edu + Cosmopedia v2（英 59.9%）/ SkyPile-150B（中 40.1%）——6.83 天 · val **2.7868**
- **SFT**：250M token，assistant-only mask · 部署 **ZhenLM-140M-SFT-v2e-30b**（SFT val **1.4848**，holdout rep-4 **0.106**）
- **硬件**：单卡 RTX 5070 Ti 16GB · 全本地
- **部署**：Q8_0 GGUF（166 MiB）→ Ollama（`zhenlm-140m-sft-v2e-30b-q8`）→ 零依赖本地聊天页

## 快速开始

权重与 GGUF：[`lynxpurr/ZhenLM-140M-SFT-v2e-30b`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b) ·
[`...-GGUF`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b-GGUF)
（前身：[`ZhenLM-140M-SFT-v2e`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e)）。
从源码构建见 [`docs/reproduction.md`](docs/reproduction.md)。

### Ollama + GGUF（推荐）

需要 Python 3.12、`hf` 命令和运行中的 Ollama（默认 `127.0.0.1:11434`）。

```bash
bash scripts/download_model.sh
( cd models/ZhenLM-140M-SFT-v2e-30b-GGUF && \
  ollama create zhenlm-140m-sft-v2e-30b-q8 \
  -f Modelfile-ZhenLM-140M-SFT-v2e-30b-q8 )
bash scripts/run_demo.sh                # http://127.0.0.1:7860
```

### Hugging Face `transformers`

```bash
# 先跑 `bash scripts/setup.sh`（或用你自己的 Python 3.12 环境）
uv pip install --python .venv-pre/bin/python -r requirements-hf.txt
.venv-pre/bin/python - <<'PY'
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
repo = "lynxpurr/ZhenLM-140M-SFT-v2e-30b"
tok = AutoTokenizer.from_pretrained(repo)
model = AutoModelForCausalLM.from_pretrained(repo, dtype=torch.float16)
messages = [{"role": "user", "content": "请用一句话介绍杭州。"}]
inputs = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt")
out = model.generate(**inputs, max_new_tokens=80, do_sample=False, eos_token_id=[0, 2])
print(tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
PY
```

从源码构建：[`docs/reproduction.md`](docs/reproduction.md)（v2 30B：在旧版数据之外需 166.5GB，约 6.8 天预训练；v1 3B：约 38GB、~16 小时）。

## 结果

### 3B 底座历史对比

全部 greedy 解码、同一 chat 模板、同一 tokenizer。dev 用于迭代，90 题 holdout
用于验收。`rep-4` = 4-gram 复读率（越低越好）。

| 模型 | dev 18 | holdout 90（人工） | rep-4 ↓ | 备注 |
|---|---|---|---|---|
| base（预训练） | 6/18 | 12/90 | 0.738 | 无指令能力 |
| SFT v1 | 16/18 | 47/90 | 0.248 | 完全干净基线 |
| SFT v2 | 15/18 | 47/90 | 0.168 | 校准/翻译修好，数学回归 |
| SFT v2e（3B 底座） | **17/18**\* | **53/90** | **0.138** | \*2 题已知残留；干净子集 **15/16** |
| LoRA r=12 2ep | 15/18 | 48/90 | 0.283 | 不部署 |

> 表内人工分是原始 audit。2026-11-21 逐题重判为 v2e **52** vs v2 **45**（+7），
> 但 McNemar **p=0.0923**（不显著）。2026-11-22 的 47 题第二复核**未复现**
> 该优势：v2e **11 vs 11**（kappa 0.660/0.453；paired p=1.000），即使放宽口径
> 最多 +2。+6/+7 对 rubric 敏感，不是稳定的能力提升。见
> [`docs/evaluation.md`](docs/evaluation.md) §6.1。

**能力块**（数学 14 / 翻译 14 / calibration 6）：

| 块 | 分数 | 含义 |
|---|---|---|
| 数学 | 0–3 / 14 | 窄查表，**不是算术**（`13×5`、`17+6`、`100−37` 全错） |
| 翻译 | 0–5 / 14 | 句式级，**不是通用翻译**（zh→en 简单句可译；en→zh 大多失败） |
| calibration | 5–6 / 6 宽松；1–3 / 6 严格 | 拒绝编造，但前提纠正常事实错误（2044/2046 都是赛事年） |

能力块是验收单位；单题修复不代表能力。

### 30B 重训与现役版本

两代底座采用相同的 v2e 指令微调数据和配置，预训练语料及预算同时改变。
SFT 验证损失从 1.6065 降到 1.4848，留出集复读率从 0.138 降到 0.106。
旧 90 题关键词命中从 59 增至 60，配对检验 p=1。翻译从 4/14 增至 7/14，
校准从 6/6 降至 4/6，数学均为 1/14。小题组和已知评分误差限制了结论。
两轮校准改动都没通过当时的验收条件。[评测说明](docs/evaluation.md#10-30b-base-controlled-comparison-2026-12-18)

### 2026-12-21 本地采样实验

在同一 30B 底座上，整块打乱遍历使单种子 SFT 困惑度从 4.320 降至 4.198。
现役与两个候选在 192 条新诊断上均为 0 条严格匹配。两个候选都未通过复验条件，
**继续使用 v2e-30b**。
[逐题复核与结论](reports/2026-12-21-v3-closeout/README.md)

### 短答数据实验（本地研究）

每个种子内固定块序，S2 将短答标签占比从 0.67% 提高到 2.00%。
在同一批 96 个开发情境上，种子 42、43、44 的 S2 分别有 48、45、51 组
同时答对修改值与未修改值，S0 三次均为 0 组。新增四组在原长答和翻译保持集上
全部零通过，仍无法排除退化。**现役保持 v2e-30b。**

后续字段小试使用 8 条姓名与编号记录，每条有 3 种呈现方式和 2 种提问语言。
三个 S2 在 48 次编号请求上都答对，要求姓名时却分别有 47、48、43 次仍答编号。
三组 S0 的 48 对回答均未出现两问都正常结束的情况。[原文辅助复核](reports/v3-review-20261222-d3/README.md)
另找出 36 条明确选对字段但格式不符的回答，排除直接摘录后只多 11 条。
两种判法均未新增整组通过。原分数保持不变，暂停原题型扩量。

[同类型字段与双活动小试](reports/v3-fields-20261222-d4/README.md)在现役 A 和三个 S0 上都没有整组严格通过。
按协议停止扩题，未在这轮测试 S2。[CPU 监督审计](reports/v3-audit-20261222-t1/README.md)
确认助手标签对齐，896 条评测提示与训练模板一致。[训练样本对照](reports/v3-audit-20261223-t4/README.md)
未找到同任务、同形状和同长度的原始短答与增补短答可供配对。

[整句复制复核](reports/v3-keep-20261223-f12/README.md)显示，新 32 句上三个种子的完整复制净增为 1、11、14 句。
原先正确后失分的 6、1、2 句均丢失了姓名。另有三条旧题在三个种子上重复出现这种退化。
这些开发题只做回归检查，保持验收仍不可判定。

[F13 新句型复制](reports/v3-keep-20261223-f13/README.md)覆盖 16 个情境、128 条请求。
三个种子的 S2 比同种子 S0 多完整复制 21、34、27 句，保留姓名的回答却少了 15、13、23 条。
其中 7 条请求在三个种子上均从完整复制变为仅保留含数字的片段，集中在 3 个情境。

[F14 同行指令切换](reports/v3-keep-20261224-f14/README.md)在同一行中标出两段，
分别要求复制整行、姓名段和数字段。A 与三个 S0 均无严格命中，按方案停止，未测 S2。
[F15 离线回归](reports/v3-keep-20261224-f15/README.md)沿用已有自然句任务，分开报告整句得失和姓名保留。

[F16 保持复核](reports/v3-keep-20261224-f16/README.md)核对 3,612 条归档观察，17 个条件都缺少跨情境的完整成功基线。
[F17 监督检查](reports/v3-audit-20261224-f17/README.md)在原始训练问答中发现 13,161 轮有翻译相关措辞。
[F18 分层抽查](reports/v3-audit-20261224-f18/README.md)发现词表既会漏掉真实任务，也会把未附原文的请求计为翻译线索。
[F19 原始会话追溯](reports/v3-audit-20261224-f19/README.md)核对了 2,523 次写入。
其中 3 次可承接前文，2,520 次在本地源记录的首轮就未附原文。未发现装块丢失材料。
同一个请求既有合理追问也有无来源回答，暂不按模板删除样本。现役仍为 v2e-30b。

[进展、变更与后续任务](specs/2026-12-23-v3-integration.md) ·
[归档核验](docs/reproduction.md#verify-the-v3-research-archive) ·
[复验结项](reports/2026-12-22-v3-replication-closeout/README.md) ·
[复算与跨种子分析](reports/2026-12-22-v3-recheck/README.md) ·
[单轮复核](reports/2026-12-21-s2-review/README.md) · [历史值与顺序诊断](reports/2026-12-21-v3-order-42/README.md)

## 限制

- **数学**：记住了几个 dev 答案，不是算术。
- **翻译**：新版可翻译部分简单句，留出集仍有 7/14 未通过。
- **知识**：140M 参数（3B 和 30B token 都是）≈ GPT-2 级；会编造人名、年份、
  细节。30B 模型更流畅，但也会更自信地说错具体细节（如加拿大首都答
  "Toronto"、编造未来奥运举办城市）。
- **身份**：中文中可能自称 MiniMind，英文中可能自称 Qwen 或声称由 Alibaba Cloud 开发。
- **上下文 / 安全**：1024 token；没有安全对齐、RLHF 或偏差评测。

## 评测记录

- **污染**：早期 SFT "修复"把评测原句写进了补充样本，所以 v2~v2d 的 dev 分
  含记忆成分；v1 是干净基线，v2e 有 2 题残留（干净子集 15/16）。
- **检查器假阴性**：首版去重检查器跳过短 prompt；现在的版本去掉长度守卫、
  norm 去掉非单词字符，并内置"已知撞车必须被抓"的自测
  （[`tools/check_eval_leak.py`](tools/check_eval_leak.py)）。
- **holdout + 第二复核**：dev 排名只部分复现；90 题 holdout 是验收集，
  47 题第二复核未复现 +7（11 vs 11）。见 [`docs/evaluation.md`](docs/evaluation.md) §6.1。
- **量化**：v2e-30b 的 F16 在 6/6 抽检中逐字一致，默认 Q8_0 为 5/6。旧版 v2e 的 Q4_K_M 有退化。

## 复现评测

使用发布的 checkpoint 和同目录的 tokenizer 可直接跑开发集 18 题与留出集 90 题。

```bash
bash scripts/setup.sh
bash scripts/download_model.sh
bash scripts/reproduce_eval.sh models/ZhenLM-140M-SFT-v2e-30b/last.pt
```

缺少验证数据时，脚本会标注已跳过 PPL。需要困惑度时，按[完整复现说明](docs/reproduction.md)重建验证集后加 `--require-ppl`。
[本次复核](reports/2026-12-19-v110-repro.md)中，两种运行方式的 108 题输出均与归档一致。
新版身份诊断单独列出，原关键词评分保持不变。

## 仓库地图

| 路径 | 内容 |
|---|---|
| `tools/` | 模型、训练、SFT、LoRA、评测、GGUF、demo |
| `data/eval/` | dev 18 + holdout 30 + holdout 90 题库 |
| `data/PROVENANCE.md` | 数据来源、许可证、SHA256 指纹 |
| `reports/` | 证据：摘要、CSV、原始 log（只增不改） |
| `docs/` | quickstart、reproduction、evaluation、architecture、FAQ |
| `REPORT.md` / `HISTORY.md` | 完整报告 / 历史 commit 说明 |
| `MODEL_CARD.md` / `MODEL_CARD.en.md` | 模型卡（中/英） |

## 实现说明

AI 辅助代码与文档；范围、实验、评测与发布由人主导。关键结论做了独立验证
（bit-for-bit 数据、18/18 逐字节、F16 5/5、已知撞车阳性对照、McNemar）。

## 许可与引用

- **代码与模型权重**：Apache License 2.0 — 见 [`LICENSE`](LICENSE)。
- **文档与评测集**：CC BY 4.0 — 见 [`docs/LICENSE-CC-BY-4.0.txt`](docs/LICENSE-CC-BY-4.0.txt) 与 [`data/LICENSE`](data/LICENSE)。
- **上游数据**：FineWeb-Edu（ODC-BY 1.0 + Common Crawl ToU）、Cosmopedia v2（ODC-BY）、SkyPile-150B（**Skywork Community License**）、minimind_dataset（Apache-2.0）。见 [`NOTICE`](NOTICE)。
- 引用格式见 [`CITATION.cff`](CITATION.cff)。

## 致谢

架构与数据格式参考 [minimind](https://github.com/jingyaogong/minimind)（Apache-2.0）、
[nanoGPT](https://github.com/karpathy/nanoGPT)（MIT）；GGUF 布局参考
[llama.cpp](https://github.com/ggml-org/llama.cpp)（MIT）；v2 30B 混合沿 SmolLM-corpus
配方（FineWeb-Edu + Cosmopedia）并加 SkyPile-150B 中文源；SFT 种子数据来自
[minimind_dataset](https://huggingface.co/datasets/jingyaogong/minimind_dataset)。

*本项目是学习/研究产物，与上述项目无隶属或背书关系，也不替代它们。*
