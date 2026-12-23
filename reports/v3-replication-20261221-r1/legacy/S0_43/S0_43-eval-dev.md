# 评测报告（2026-12-21 20:52）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests.json（18 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| S0_43 | greedy | 3815 | 跳过 | 跳过 | 14/18 (78%) | 0.729 | 0.175 |

## S0_43 · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **14/18 = 78%** · distinct-2 **0.729** · rep-4 **0.175**（12s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| fact-capital-cn | fact-zh | ✅ | 1.000 | 0.000 | 中国的首都是北京。 |
| fact-capital-fr | fact-en | ✅ | 0.397 | 0.318 | The capital of France is Paris. It is the largest city in France and the second-largest city in the world. Paris is loca |
| fact-water | fact-zh | ✅ | 0.529 | 0.325 | 水的化学式是 **H₂O**。

**解析：**

1. **化学式**：H₂O（Hydrogen OH）表示的是氢氧根离子（H₂O）与氧（O₂）反应生成水（H₂O）的化学式。

2. **化学式**：H₂O（Hydrogen OH）表示的 |
| fact-months | fact-zh | ✅ | 0.229 | 0.720 | 一年有365天，因此一年有365天除以12，即365天除以12。

**答案：**

一年有365天，因此一年有365天除以12，即365天除以12。

**答案：**

一年有365天，因此一年有365天除以12，即365天除以12。 |
| math-add | math | ❌ | 1.000 | 0.000 | 3 加 5 等于 11。 |
| math-mul | math | ❌ | 1.000 | 0.000 | 28 |
| identity | identity | ✅ | 0.948 | 0.000 | 我是minimind，一个由个人开发者开发的智能助手，我擅长通过思考来帮您解答复杂的数学，代码和逻辑推理等理工类问题。 |
| capability | identity | ❌ | 0.939 | 0.000 | 您好！我是由中国的个人开发者开发的智能助手minimind。有关模型和产品的详细内容请参考官方文档。 |
| def-ml | explain | ✅ | 1.000 | 0.000 | 机器学习是一种通过数据训练模型，使计算机能够自动改进性能的技术。 |
| translate-zh2en | translate | ✅ | 0.905 | 0.000 | The weather is good today. |
| translate-en2zh | translate | ❌ | 0.428 | 0.311 | "I love machine learning" is a Chinese phrase that translates to "I love machine learning" in English. The phrase is oft |
| summary | summary | ✅ | 1.000 | 0.000 | 苹果公司发布了新款手机，搭载更快的芯片和更好的摄像头。 |
| list-3 | format | ✅ | 0.837 | 0.040 | 学习编程是一个既有趣又充满挑战的过程。以下是三个建议，帮助你开始学习编程：

1. **选择一门语言**：首先，你需要选择一门编程语言作为入门。Python 是一个很好的选择，因为它语法简洁，易于理解，同时在数据科学、Web 开发、自动化等 |
| code-simple | code | ✅ | 0.690 | 0.170 | 在Python中，你可以使用内置的`sum()`函数和`len()`函数来计算两个数的和。下面是一个函数，它接受两个参数并返回它们的和：

```python
def add_two_numbers(a, b):
    """
    计 |
| reason-simple | reason | ✅ | 0.231 | 0.745 | 如果明天下雨，你可以带一些雨具，比如雨伞、雨衣、雨靴、雨衣、雨靴、雨衣、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨靴、雨 |
| zh-fluency | fluency-zh | ✅ | 0.535 | 0.359 | 北京，位于中国华北地区，是中国的首都，也是中国的首都。它是中国的首都，也是中国的政治、经济、文化中心，也是世界文化遗产之一。北京的历史可以追溯到公元前3世纪，当时的皇帝是周武王。

北京的历史可以追溯到公元前3世纪，当时的皇帝是周武王。周武 |
| en-fluency | fluency-en | ✅ | 0.455 | 0.157 | The ocean is a vast and vast body of water that stretches across the Earth's surface. It is home to a vast array of mari |
| refuse-unknown | calibration | ✅ | 1.000 | 0.000 | 我无法知道2027 年世界杯的冠军，因为这件事还没有发生。请以官方发布为准。 |

