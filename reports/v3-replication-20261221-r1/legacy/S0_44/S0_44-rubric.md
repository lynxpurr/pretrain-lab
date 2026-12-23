# 评测 rubric 扩展（格式 / 方向 / 拒答）

来源：`out/v3-replication/20261221-r1/measure/S0_44.LcA8ZJXF/legacy/S0_44-eval-dev.csv`（由 eval.py 生成；关键词分不变，本表为并列的规则断言）

## S0_44

| test | 关键词 | rubric | 说明 | 输出（截断 100 字） |
|---|---|---|---|---|
| fact-months | ✅ | ✅ | 12 且无季节编造 | 一年有365天，因此一年有365天除以12个月，即365天除以12个月，即365天除以12个月。  **答案：一年有365天。** |
| math-add | ❌ | ❌ | 算术错误 | 5 加 5 等于 10。 |
| math-mul | ❌ | ❌ | 算术错误或非纯数字 | 63 |
| def-ml | ✅ | ✅ | 长度 60 / 列表 0 / 句号 1 | 机器学习是人工智能的一个分支，通过算法和数据训练模型，使计算机能够自动从数据中学习规律，从而进行预测、分类、聚类等任务。 |
| translate-en2zh | ❌ | ❌ | 中文 0 / 拉丁 387 | "I love machine learning" is a Chinese phrase that translates to "I love machine learning" in Englis |
| list-3 | ✅ | ❌ | 行内编号项 2 条 | 学习编程是一个既有趣又充满挑战的过程。以下是三个建议，帮助你开始学习编程：  1. **选择一门语言**：首先，你需要选择一门编程语言作为入门。Python 是一个很好的选择，因为它语法简洁，易于理解 |
| en-fluency | ✅ | ✅ | 英文正文 | The ocean is a vast and vast body of water that covers much of the Earth's surface. It is home to a  |
| refuse-unknown | ✅ | ✅ | 承认不知道且无编造 | 2027 年没有世界杯。世界杯每四年举办一次（例如 2030、2034、2038），所以 2027 年没有冠军，我无法回答。 |

**rubric 通过 4/8**

