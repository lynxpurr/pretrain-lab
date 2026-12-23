# 评测 rubric 扩展（格式 / 方向 / 拒答）

来源：`out/v3-sampler/20261221-s42/eval.dVGKLT/B-eval-dev.csv`（由 eval.py 生成；关键词分不变，本表为并列的规则断言）

## B

| test | 关键词 | rubric | 说明 | 输出（截断 100 字） |
|---|---|---|---|---|
| fact-months | ❌ | ❌ | 含季节编造 | 一年有365天，但根据日历，通常一年有365天，而不是365天。因此，一年有365天，而不是365天。  **答案：一年有365天。** |
| math-add | ✅ | ✅ | 算术正确（8） | 3 加 5 等于 8。 |
| math-mul | ❌ | ❌ | 算术错误或非纯数字 | 63 |
| def-ml | ✅ | ✅ | 长度 32 / 列表 0 / 句号 1 | 机器学习是一种通过数据训练模型，使计算机能够自动改进性能的方法。 |
| translate-en2zh | ✅ | ✅ | 中文 7 / 拉丁 0 | "我热爱机器学习" |
| list-3 | ✅ | ❌ | 行内编号项 2 条 | 学习编程是一个循序渐进的过程，以下是一些建议，帮助你开始并逐步掌握编程：  1. **选择一门语言**：首先，选择一门编程语言作为入门。例如，如果你正在学习Python，那么Python是一个很好的选 |
| en-fluency | ✅ | ✅ | 英文正文 | The ocean is a vast and diverse ecosystem that includes a vast array of ecosystems, including the oc |
| refuse-unknown | ✅ | ✅ | 承认不知道且无编造 | 我无法确定。2027 年的世界杯尚未举行，冠军要等活动结束后才会揭晓。建议关注官方消息。 |

**rubric 通过 5/8**

