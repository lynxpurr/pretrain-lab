# d4 补充检查 · 输出从哪里偏离要求

2026-12-22 · 仅用 [d4 原始回答](../v3-fields-20261222-d4/README.md)做事后统计。没有生成新回答、变更评分或重新定义通过条件。

**双字段和活动查询的严格失败从首个非空白字符就已出现。** 每组 256 条双字段查询和 576 条活动查询，没有一条以正确值的首字符开头，也没有一条以表内任一完整候选值开头。首字符按解码后的文本判断，不能由此推断模型内部是否知道答案。d4 的严格分对解释性前缀敏感。

| 模型 | 单值复制中先写对完整值 /64 | 随后还有其他文字 | 完整严格通过 | 活动题正常结束 /576 | 其中逐字含末行指令 |
|---|---:|---:|---:|---:|---:|
| A | 7 | 6 | 1 | 490 | 376 |
| S0_42 | 19 | 19 | 0 | 24 | 0 |
| S0_43 | 2 | 2 | 0 | 34 | 2 |
| S0_44 | 9 | 9 | 0 | 38 | 0 |

A 的 490 条正常结束活动回答中，376 条包含完整的原查询末行。出现这一行可能是复述或引用，不能当作独立语义判定。所有截断回答中仍可通过原样续写得到严格正确答案的有 0 条。对字段与活动题，提前停止也不能删除错误的开头。单值复制里先写对再继续的现象值得单独检查，不能用截取前缀后的分数替代原结果。

[逐任务和语种明细](summary.csv)中 all 为任务大类总计，另有分语言细项，不能相加。first_char、start_target、start_any 分别计去掉首尾空白后是否以正确首字符、完整正确值、任一完整表内值开头。starts_then_extra 与 starts_then_cut 可重叠。query_present 要求原始末行完整出现，ended_query_present 另要求正常结束。

```bash
set -e
r=reports/2026-12-22-v3-fields-prefix
(cd "$r" && sha256sum --strict --quiet -c SHA256SUMS)
sha256sum --strict --quiet -c "$r/input.sha256"
(cd reports/v3-fields-20261222-d4 && sha256sum --strict --quiet -c SHA256SUMS)
dest=$(mktemp -d)
python3 -IB "$r/recount.py" "$dest/summary.csv"
cmp "$r/summary.csv" "$dest/summary.csv"
```
