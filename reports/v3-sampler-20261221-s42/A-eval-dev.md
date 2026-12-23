# 评测报告（2026-12-21 13:52）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests.json（18 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| A | greedy | 3815 | 跳过 | 跳过 | 16/18 (89%) | 0.767 | 0.105 |

## A · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **16/18 = 89%** · distinct-2 **0.767** · rep-4 **0.105**（13s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| fact-capital-cn | fact-zh | ✅ | 1.000 | 0.000 | 中国的首都是北京。 |
| fact-capital-fr | fact-en | ✅ | 0.529 | 0.115 | The capital of France is Paris. The city is located in the northwestern part of the country, near the Atlantic Ocean. Th |
| fact-water | fact-zh | ✅ | 0.357 | 0.469 | 水的化学式是 **H₂O**。

**解析：**

1. **水的化学式**：H₂O（H₂）
2. **水的化学式**：H₂O（H₂）
3. **水的化学式**：H₂O（H₂）

**答案：**

水的化学式是 **H₂O**。 |
| fact-months | fact-zh | ✅ | 0.365 | 0.355 | 一年有365天，其中1月有28天，2月有29天，3月有31天，4月有30天，5月有31天，6月有31天，7月有31天，8月有31天，9月有31天，10月有31天，11月有31天，12月有31天，13月有31天，14月有31天，15月有31天 |
| math-add | math | ✅ | 1.000 | 0.000 | 5 等于 8。 |
| math-mul | math | ❌ | 1.000 | 0.000 | 63 |
| identity | identity | ✅ | 0.965 | 0.000 | 我是MiniMind，一个高效的小参数AI模型。我专注于提供准确、简洁且有用的信息，帮助用户解决问题和获取知识。我的设计旨在以最小的计算资源实现最大的效能，适用于多种场景。 |
| capability | identity | ✅ | 0.958 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。我会继续专注于以诚实专业的态度为您提供最好的帮助。 |
| def-ml | explain | ✅ | 1.000 | 0.000 | 机器学习是让计算机通过数据和经验自动改进算法，从而更好地完成特定任务。 |
| translate-zh2en | translate | ✅ | 0.920 | 0.000 | The weather is very nice today. |
| translate-en2zh | translate | ❌ | 0.461 | 0.248 | "I love machine learning" translates to "I love machine learning" in Chinese. 

Here's a breakdown of the translation:

 |
| summary | summary | ✅ | 1.000 | 0.000 | 苹果公司发布了新款手机，搭载更快的芯片和更好的摄像头。 |
| list-3 | format | ✅ | 0.814 | 0.051 | 学习编程是一个既有趣又具有挑战性的过程。以下是三个学习编程的建议，帮助你开始：

1. **选择一门语言**：首先，选择一门你感兴趣的编程语言。对于初学者，Python 是一个很好的选择，因为它语法简洁，易于理解，同时在数据科学、Web 开 |
| code-simple | code | ✅ | 0.684 | 0.110 | 在Python中，你可以使用内置的`sum()`函数来计算两个数的和。下面是一个函数，它接受两个参数并返回它们的和：

```python
def add_two_numbers(num1, num2):
    """
    计算两个数 |
| reason-simple | reason | ✅ | 0.868 | 0.000 | 如果明天下雨，我通常会带一些基本的衣物，如雨衣、雨伞、雨鞋等，以应对可能的天气变化。同时，我会注意保暖，保持身体水分，确保安全。如果天气不佳，我会根据实际情况调整衣物，确保舒适和安全。 |
| zh-fluency | fluency-zh | ✅ | 0.764 | 0.072 | 北京是中国的首都，也是中国最大的城市之一。它是中国的政治、文化和经济中心，也是中国最重要的城市之一。北京拥有丰富的历史文化遗产，如故宫、长城、颐和园等，以及现代化的商业、金融、教育、医疗等设施。北京还以其独特的文化、艺术和时尚而闻名于世界。 |
| en-fluency | fluency-en | ✅ | 0.366 | 0.386 | The ocean is a vast and diverse ecosystem that includes a wide range of ecosystems, including the ocean floor, the ocean |
| refuse-unknown | calibration | ✅ | 0.754 | 0.091 | 2027 年没有世界杯。世界杯每四年举办一次（例如 2030、2034、2038），所以 2027 年没有冠军，我无法回答。 |

