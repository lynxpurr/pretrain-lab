# ZhenLM-140M-SFT-v2e-30b 模型卡

**v1.1.0** 的现役模型有 137,847,552 个参数。模型在单张 RTX 5070 Ti 16GB
上从随机初始化开始训练，使用 30B token 预训练和约 250M token 指令微调。
适合学习训练流程、本地演示和评测方法研究。模型会编造事实，不能用于需要
可靠知识、计算或专业判断的场景。

[模型权重及评测检查点](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b) ·
[GGUF 和 Modelfile](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b-GGUF) ·
[英文模型卡](MODEL_CARD.en.md) · [旧版说明](docs/release-notes-v1.0.0.md)

## 架构与训练

| 项目 | 配置 |
|---|---|
| 架构 | Decoder-only Transformer，RoPE、RMSNorm、SwiGLU，输入输出嵌入共享 |
| 网络 | 16 层，12 个注意力头，隐藏维度 768，FFN 维度 2048 |
| 词表与上下文 | 32,000 ByteLevel BPE，1024 token |
| 预训练 | FineWeb-Edu、Cosmopedia v2、SkyPile-150B，英文 59.88%，中文 40.12% |
| 底座 | 457,764 步，6.83 天，在新混合语料留出集上的损失为 2.7868 |
| 指令微调 | 3,815 步，250,001,408 token，验证损失 1.4848 |
| 本地部署 | Ollama 默认 `zhenlm-140m-sft-v2e-30b-q8`，端口 11434 |

SFT 沿用 v2e 数据。对话来自 minimind_dataset 的 `sft_t2t_mini` 和合成补充样本，
只对助手输出计算对话损失。另有 25% 的训练块来自旧版预训练分片。
[复现说明](docs/reproduction.md)列出了从原始语料到导出的命令。

## 同条件评测

两版模型采用相同的微调数据、超参数、聊天模板、分词器与贪心解码。
下表中的题库分数来自冻结的关键词规则。

| 指标 | v2e（3B） | v2e-30b（30B） |
|---|---:|---:|
| SFT 验证损失 | 1.6065 | 1.4848 |
| SFT 困惑度 | 4.847 | 4.320 |
| 开发集 | 17/18 | 16/18 |
| 留出集 | 59/90 | 60/90 |
| 留出集四元组复读率 | 0.138 | 0.106 |
| 翻译 | 4/14 | 7/14 |
| 校准 | 6/6 | 4/6 |
| 数学 | 1/14 | 1/14 |

留出集只增加了 1 题，配对检验 p≈1，无法据此断言整体能力提高。
两题开发集题面曾出现在 v2e 补充样本中，剔除之后两版分别为 15/16 和 14/16。
历史人工复核和关键词评分使用不同标准，详见[评测说明](docs/evaluation.md)。

## 局限

- 模型会把加拿大首都答成多伦多，也会编造赛事举办地。v2h、v2i 两轮校准实验均未通过原验收条件。
- 中文回答中可能自称 MiniMind，英文中可能自称 Qwen 或声称由 Alibaba Cloud 开发。v2j、v2k 两轮身份改写均未部署。新版身份诊断单独报告，不改变原始评分。
- 算术和代码输出不可靠。翻译表现依赖句式，长篇英文回答可能复读。
- 模型没有经过安全对齐、RLHF 或偏差评测。

## 使用与验证

安装 `hf`、Python 3.12 和 Ollama，确认 Ollama 已运行。在仓库根目录执行以下命令。

```bash
bash scripts/download_model.sh
( cd models/ZhenLM-140M-SFT-v2e-30b-GGUF && \
  ollama create zhenlm-140m-sft-v2e-30b-q8 -f Modelfile-ZhenLM-140M-SFT-v2e-30b-q8 )
bash scripts/run_demo.sh
```

[六题量化对照](reports/2026-12-18-deploy-v2e30b.md)中，F16 逐字一致 6/6，
Q8_0 逐字一致 5/6，另有一题的解释末尾措辞不同。旧版 v2e 在 Q4_K_M 上
有退化，本版未发布 Q4。完整指纹见 [RELEASE_SHA256SUMS](RELEASE_SHA256SUMS)。

## 来源与许可

代码和权重采用 [Apache-2.0](LICENSE)，文档与评测集采用
[CC BY 4.0](docs/LICENSE-CC-BY-4.0.txt)。上游数据来源、授权说明和指纹见
[NOTICE](NOTICE)、[数据许可](data/LICENSE)及[来源记录](data/PROVENANCE.md)。
引用信息见 [CITATION.cff](CITATION.cff)。
