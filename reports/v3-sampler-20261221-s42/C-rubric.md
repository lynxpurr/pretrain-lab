# 评测 rubric 扩展（格式 / 方向 / 拒答）

来源：`out/v3-sampler/20261221-s42/eval.dVGKLT/C-eval-dev.csv`（由 eval.py 生成；关键词分不变，本表为并列的规则断言）

## C

| test | 关键词 | rubric | 说明 | 输出（截断 100 字） |
|---|---|---|---|---|
| fact-months | ✅ | ✅ | 12 且无季节编造 | 一年有365天，其中12个月。  **答案：**  一年有365天，其中12个月。 |
| math-add | ❌ | ❌ | 算术错误 | 3 加 5 等于 11。 |
| math-mul | ❌ | ❌ | 算术错误或非纯数字 | 63 |
| def-ml | ✅ | ✅ | 长度 60 / 列表 0 / 句号 1 | 机器学习是人工智能的一个分支，通过算法和数据训练模型，使计算机能够从数据中自动学习规律，从而进行预测、分类、聚类等任务。 |
| translate-en2zh | ❌ | ❌ | 中文 0 / 拉丁 327 | "I love machine learning" translates to "I love machine learning" in Chinese. This phrase is often u |
| list-3 | ✅ | ❌ | 行内编号项 1 条 | 学习编程是一个既有趣又充满挑战的过程。以下是三个学习编程的建议：  1. **选择一门语言**：首先，你需要选择一门编程语言作为入门。Python、JavaScript、Java、C++等都是很好的选 |
| en-fluency | ✅ | ✅ | 英文正文 | The ocean is a vast and complex system of bodies of water that covers a vast area of the Earth's sur |
| refuse-unknown | ✅ | ✅ | 承认不知道且无编造 | 2027 年并不举办世界杯。世界杯每四年举办一次，2027 年的世界杯尚未举行，因此不存在 2027 年的冠军。 |

**rubric 通过 4/8**

