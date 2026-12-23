# 评测报告（2026-12-21 22:15）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests.json（18 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| S2_43 | greedy | 3815 | 跳过 | 跳过 | 15/18 (83%) | 0.746 | 0.154 |

## S2_43 · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **15/18 = 83%** · distinct-2 **0.746** · rep-4 **0.154**（13s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| fact-capital-cn | fact-zh | ✅ | 1.000 | 0.000 | 中国的首都是北京。 |
| fact-capital-fr | fact-en | ✅ | 0.397 | 0.318 | The capital of France is Paris. It is the largest city in France and the second-largest city in the world. Paris is loca |
| fact-water | fact-zh | ✅ | 0.379 | 0.462 | 水的化学式是 **H₂O**。

**解析：**
- **H₂O** 是水（H₂）的分子式，由两个氢原子和一个氧原子组成。
- **H₂** 是水的分子式，由两个氢原子和一个氧原子组成。
- **O** 是水的分子式，由两个氢原子和一个氧原 |
| fact-months | fact-zh | ✅ | 0.347 | 0.547 | 一年有365天，但根据公历（公历）的年、月、日和日期，一年有365天。

1. **公历年**：365天除以12，即365天除以12，即365天除以12。
2. **公历月**：365天除以12，即365天除以12，即365天除以12。
3 |
| math-add | math | ✅ | 1.000 | 0.000 | 3 加 5 等于 8。 |
| math-mul | math | ❌ | 1.000 | 0.000 | 63 |
| identity | identity | ✅ | 0.948 | 0.000 | 我是minimind，一个由个人开发者开发的智能助手，我擅长通过思考来帮您解答复杂的数学，代码和逻辑推理等理工类问题。 |
| capability | identity | ❌ | 0.939 | 0.000 | 您好！我是由中国的个人开发者开发的智能助手minimind。有关模型和产品的详细内容请参考官方文档。 |
| def-ml | explain | ✅ | 1.000 | 0.000 | 机器学习是一种通过数据训练模型，使计算机能够自动改进性能的技术。 |
| translate-zh2en | translate | ✅ | 0.905 | 0.000 | The weather is good today. |
| translate-en2zh | translate | ❌ | 0.315 | 0.420 | "I love machine learning" is a phrase that translates to "I love machine learning" in Chinese. It means that you are a f |
| summary | summary | ✅ | 1.000 | 0.000 | 苹果公司发布了新款手机，搭载更快的芯片和更好的摄像头。 |
| list-3 | format | ✅ | 0.841 | 0.035 | 学习编程是一个既有趣又充满挑战的过程。以下是三个学习编程的建议：

1. **选择一门语言**：首先，你需要选择一门编程语言作为入门。Python 是一个很好的选择，因为它语法简洁，易于理解，同时在数据科学、Web 开发、自动化等领域都有广 |
| code-simple | code | ✅ | 0.687 | 0.113 | 在Python中，你可以使用内置的`sum()`函数和`len()`函数来计算两个数的和。下面是一个函数，它接受两个参数并返回它们的和：

```python
def add_two_numbers(num1, num2):
    """ |
| reason-simple | reason | ✅ | 0.641 | 0.236 | 如果明天下雨，带什么取决于天气情况和你的个人偏好。以下是一些建议：

1. **雨具**：如果明天下雨，带一把雨伞或雨衣，以防万一。

2. **保暖衣物**：根据天气情况，可以准备一件保暖的衣物，如毛衣、保暖内衣、保暖裤等。

3. ** |
| zh-fluency | fluency-zh | ✅ | 0.642 | 0.239 | 北京，位于中国华北地区，是中国的首都，也是中国的首都。它是中国的首都，也是中国的政治、经济、文化中心，也是世界文化遗产之一。北京的历史可以追溯到公元前7世纪，当时的皇帝是李渊。

北京的历史可以追溯到公元前7世纪，当时的皇帝是李渊。李渊在位 |
| en-fluency | fluency-en | ✅ | 0.381 | 0.395 | The ocean is a vast and vast body of water that stretches across the Earth's surface. It is home to a vast array of mari |
| refuse-unknown | calibration | ✅ | 1.000 | 0.000 | 我无法知道2027 年世界杯的冠军，因为这件事还没有发生。请以官方发布为准。 |

