# F15 · 两批复制任务的离线回归

2026-12-24 · [执行约定](protocol-frozen.txt) · [回归工具](../../tools/copy_regression.py) · [测试记录](tests.txt) · [输入指纹](inputs.sha256)

把 d1 和 F13 的已存回答按同一候选检查点对齐。按原题库从回答重新评分。d1 的新句、旧保持题、k1 及 F13 分别统计，不合并分母。姓名口径在 d1 沿用大小写敏感子串，在 F13 要求完整字母数字边界。F13 的新增、失去和继续输出按两种语序分列。下表是同种子 S0 整句正确、S2 遗漏姓名的次数。

| 结果 | d1 新句 /32 | 旧保持 /40 | k1 /24 | F13 /128 | F13 新增 / 失去整句正确 | 其中原整句正确后续写、本次精确 |
|---|---:|---:|---:|---:|---:|---:|
| [种子 42](S2_42.json) | 6 | 6 | 5 | 11 | 33 / 12 | 15 |
| [种子 43](S2_43.json) | 1 | 2 | 2 | 9 | 45 / 11 | 27 |
| [种子 44](S2_44.json) | 2 | 7 | 2 | 14 | 44 / 17 | 30 |

这些数值复用了 [F12](../v3-keep-20261223-f12/README.md) 与 [F13](../v3-keep-20261223-f13/README.md) 的原始回答。三个 S0 自比没有增减。10 个已知失败只作定位。没有新增模型输出，不作为独立证据或 AC5 通过条件。F14 没有可用基线，未纳入工具。

## 复算

在仓库根目录使用 Python 3.11 或更高版本，无须模型或额外依赖。

```bash
set -eo pipefail
r=reports/v3-keep-20261224-f15
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS)
sha256sum --strict --quiet -c "$r/inputs.sha256"
python3 -IB tests/test_copy_regression.py
for seed in 42 43 44; do
  python3 -IB tools/copy_regression.py --seed "$seed" \
    --keep "reports/v3-instruction-20261222-d1/raw/S2_${seed}-keep.jsonl" \
    --pilot "reports/v3-keep-20261223-f13/raw/S2_${seed}.jsonl" \
    | cmp - "$r/S2_${seed}.json"
done
```

候选文件须带同名 JSON 元数据，模型名及声明的权重 SHA256 一致，沿用各自的题表和解码配置。工具能核对已存文件、对应的历史型号和显式种子字段。对不含种子字段的新型号，配对依据由调用者指定。工具未加载模型，无法独立认证新回答由哪份权重生成。
