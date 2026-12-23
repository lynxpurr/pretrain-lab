# 评测 rubric 扩展（格式 / 方向 / 拒答）

来源：`out/v3-replication/20261221-r1/measure/S2_43.l4LKga0x/legacy/S2_43-eval-dev.csv`（由 eval.py 生成；关键词分不变，本表为并列的规则断言）

## S2_43

| test | 关键词 | rubric | 说明 | 输出（截断 100 字） |
|---|---|---|---|---|
| fact-months | ✅ | ✅ | 12 且无季节编造 | 一年有365天，但根据公历（公历）的年、月、日和日期，一年有365天。  1. **公历年**：365天除以12，即365天除以12，即365天除以12。 2. **公历月**：365天除以12，即3 |
| math-add | ✅ | ✅ | 算术正确（8） | 3 加 5 等于 8。 |
| math-mul | ❌ | ❌ | 算术错误或非纯数字 | 63 |
| def-ml | ✅ | ✅ | 长度 32 / 列表 0 / 句号 1 | 机器学习是一种通过数据训练模型，使计算机能够自动改进性能的技术。 |
| translate-en2zh | ❌ | ❌ | 中文 0 / 拉丁 402 | "I love machine learning" is a phrase that translates to "I love machine learning" in Chinese. It me |
| list-3 | ✅ | ❌ | 行内编号项 2 条 | 学习编程是一个既有趣又充满挑战的过程。以下是三个学习编程的建议：  1. **选择一门语言**：首先，你需要选择一门编程语言作为入门。Python 是一个很好的选择，因为它语法简洁，易于理解，同时在数 |
| en-fluency | ✅ | ✅ | 英文正文 | The ocean is a vast and vast body of water that stretches across the Earth's surface. It is home to  |
| refuse-unknown | ✅ | ✅ | 承认不知道且无编造 | 我无法知道2027 年世界杯的冠军，因为这件事还没有发生。请以官方发布为准。 |

**rubric 通过 5/8**

