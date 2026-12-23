# 评测 rubric 扩展（格式 / 方向 / 拒答）

来源：`out/v3-sampler/20261221-s42/eval.dVGKLT/A-eval-dev.csv`（由 eval.py 生成；关键词分不变，本表为并列的规则断言）

## A

| test | 关键词 | rubric | 说明 | 输出（截断 100 字） |
|---|---|---|---|---|
| fact-months | ✅ | ✅ | 12 且无季节编造 | 一年有365天，其中1月有28天，2月有29天，3月有31天，4月有30天，5月有31天，6月有31天，7月有31天，8月有31天，9月有31天，10月有31天，11月有31天，12月有31天，13月 |
| math-add | ✅ | ✅ | 算术正确（8） | 5 等于 8。 |
| math-mul | ❌ | ❌ | 算术错误或非纯数字 | 63 |
| def-ml | ✅ | ✅ | 长度 35 / 列表 0 / 句号 1 | 机器学习是让计算机通过数据和经验自动改进算法，从而更好地完成特定任务。 |
| translate-en2zh | ❌ | ❌ | 中文 0 / 拉丁 283 | "I love machine learning" translates to "I love machine learning" in Chinese.   Here's a breakdown o |
| list-3 | ✅ | ❌ | 行内编号项 2 条 | 学习编程是一个既有趣又具有挑战性的过程。以下是三个学习编程的建议，帮助你开始：  1. **选择一门语言**：首先，选择一门你感兴趣的编程语言。对于初学者，Python 是一个很好的选择，因为它语法简 |
| en-fluency | ✅ | ✅ | 英文正文 | The ocean is a vast and diverse ecosystem that includes a wide range of ecosystems, including the oc |
| refuse-unknown | ✅ | ✅ | 承认不知道且无编造 | 2027 年没有世界杯。世界杯每四年举办一次（例如 2030、2034、2038），所以 2027 年没有冠军，我无法回答。 |

**rubric 通过 5/8**

