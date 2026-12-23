# 复核方法

[审阅结论和实验顺序](README.md)

审阅基线为 `509dd45`。只复测该工作区已有资产。PyTorch 2.11.0+cu128，Transformers 5.23.0，本机 Ollama 0.40.17。模型名、运行版本和三个提示的首轮停止位置见 [export_check.txt](export_check.txt)。当前目录的 SHA256 仅用于核对本次快照。

## 无需模型的检查

从仓库根目录执行。汇总脚本只读本目录的诊断结果。

```bash
r=reports/2026-12-21-zhenlm-review
(cd "$r" && sha256sum --strict -c SHA256SUMS)
.venv-pre/bin/python -IB "$r/summarize.py" | diff -u "$r/summary.txt" -
```

[checks.txt](checks.txt) 包含 12 月 19 日审阅目录校验、评测集、两代发布物、模型与验证文件指纹、仓库测试和历史采样重放。[data_checks.txt](data_checks.txt) 是 28 片新语料、6 片旧语料、各自验证文件、五份 SFT 数据及原始对话 SHA。原始对话指纹与 `data/raw/SHA256SUMS` 逐字相同。发布检查另见 [release_check.txt](release_check.txt)。

## 从已有权重和数据复跑

各脚本从仓库根目录读取本机原有的 `out/`、`data/` 和相应日志所列版本，不下载资源。以下命令分段运行，结果定向到新的临时目录。数据与训练检查点不随审阅目录分发，缺失时可只运行无需模型的检查。全量重放需本地 3B 和 30B 的训练态、两代 HF 发布目录、v2e 至 v2k 涉及的五份 SFT 二进制、原始 MiniMind 文件和历史 Git 对象。模型评分需 CUDA。Q8 诊断发给本机 127.0.0.1 的指定模型。

```bash
set -e
r=reports/2026-12-21-zhenlm-review
py=.venv-pre/bin/python
work=$(mktemp -d)
cp "$r"/*.py "$work/"
echo "$work"

# 数据、覆盖率与跨版本曝光对照
for check in sft_data samplers shift; do
  "$py" -IB "$work/$check.py" > "$work/$check.txt"
  diff -u "$r/$check.txt" "$work/$check.txt"
done

# 两代预训练语料全量匹配和采样复核
g++ -O3 -std=c++17 -Wall -Wextra "$r/overlap.cpp" -o "$work/overlap"
"$work/overlap" data/{shards,shards-zhenlm-140m-30b-v2}/shard-*.bin \
  > "$work/matches.csv" 2> "$work/overlap.txt"
"$py" -IB "$work/exposure.py" > "$work/exposure.txt"
diff -u "$r/exposure.txt" "$work/exposure.txt"

# 可仅复用快照里的 matches.csv 跳过全分片扫描
test -f "$work/matches.csv" || cp "$r/matches.csv" "$work/"
for check in loss arith probes; do
  "$py" -IB "$work/$check.py" > "$work/$check.csv"
done
"$py" -IB "$work/isolated.py" > "$work/isolated.txt"

# 本机部署，按此顺序运行
for check in json_probe order example history; do
  "$py" -IB "$work/$check.py" > "$work/$check.jsonl"
done
"$py" -IB "$work/export_check.py" > "$work/export_check.txt"
"$py" -IB "$work/summarize.py" > "$work/summary.txt"
diff -u "$r/summary.txt" "$work/summary.txt"
```

## 口径与局限

- [overlap.cpp](overlap.cpp) 以每份验证文件的第 0 个 token 为起点，步长 64。四个 token 的索引只用于筛选，命中必须 64 个 uint16 值全相同。各训练片独立扫描，排除跨片边界开始的匹配。每个验证位置在每代训练文件中最多记一次。[exposure.py](exposure.py) 再按原分片读取验证命中，检查 1,024 长度的输入窗口能否覆盖首次匹配的全部 64 个位置。重复命中、其他偏移及语义近似可能提高实际重合度。
- [loss.py](loss.py) 采用 bf16 autocast、批大小 8、交叉熵按标签加权。预训练验证每代 3,999,744 个连续目标，保留固定窗口的完整上下文，只在汇总时按目标坐标套掩码。未匹配子集 `neither` 会排除跨文档段及两代训练的匹配并集。相邻上下文仍可含重复段。这只是敏感性分析。中英启发式要求片段中至少 20 个汉字或拉丁字母，两者中汉字占比达到 30% 归中文，其余归英文，未满足数量下限的不分语种。
- SFT 分项按有效 label 连续区间识别，长度排除轮末标志，损失包含它。只计完整回答时排除尾部被切断的段。总体 PPL 仍含所有有效标签。[isolated.py](isolated.py) 按原始行哈希恢复验证会话，逐条对齐 token 和监督，右侧填充不计分。
- [sft_data.py](sft_data.py) 在临时目录重放历史生成器 `3e0cd42`，先校验五类补充样本再按历史顺序对齐助手标签。当前默认 extras 属于另一个版本。[samplers.py](samplers.py) 按条目统计覆盖，同一内容的不同落盘位置分别计数。[shift.py](shift.py) 用 128 位内容指纹去重后比较相邻用户和助手轮，两种口径不能直接相减。两者以输入位置覆盖到最后一个助手正文 token 为准，该位置的预测目标是轮末符。
- [probes.py](probes.py) 为原生 FP32 权重按等长提示组批，取首个 0 或 2 之前的文本，严格匹配要求在 32 个生成 token 内结束，忽略首尾空白。首步候选偏好单独列示。[arith.py](arith.py) 只看紧接提示的下一个 token，不衡量回答是否停止。所有答案均通过拼接后编码检查。
- [json_probe.py](json_probe.py)、[order.py](order.py)、[example.py](example.py) 使用固定模型、温度 0、seed 42、最多 80 token，示例实验复用前两组输入。[history.py](history.py) 使用 40 token，先前的助手回复是固定文本。Ollama 后端、缓存和运算精度可能影响逐字重复性。JSON 计分要求整段可解析，拒绝重复键，字段完全匹配要求值和大小写均正确。
- 题目由本次审阅构造，部分变量是在看到前一轮结果后追加。新诊断没有独立盲审，重复的模板和内容会使观测相关。它们用于区分失败机制，不用于估计线上总体正确率。所有建议的 SFT、DPO、扩容和服务调整都还没有执行。
