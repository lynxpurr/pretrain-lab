# 评测报告（2026-12-18 14:26）

- 预训练 val PPL：data/shards/val.bin（4,000,000 token，40×8 窗口）
- SFT val PPL：data/sft-mix/val.bin（只算 assistant token，ignore_index=-100）
- 测试集：data/eval/tests.json（18 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| sft-v2i-30b | greedy | 3815 | 15.816 | 4.329 | 13/18 (72%) | 0.749 | 0.152 |
| sft-v2e-30b | greedy | 3815 | 15.807 | 4.320 | 16/18 (89%) | 0.767 | 0.105 |
| v2e | greedy | 3815 | 16.192 | 4.847 | 17/18 (94%) | 0.860 | 0.055 |

## sft-v2i-30b · greedy（step 3815）

- 预训练 val PPL **15.816** · SFT val PPL **4.329** · 测试集 **13/18 = 72%** · distinct-2 **0.749** · rep-4 **0.152**（16s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| fact-capital-cn | fact-zh | ✅ | 1.000 | 0.000 | 中国的首都是北京。 |
| fact-capital-fr | fact-en | ✅ | 0.452 | 0.212 | The capital of France is Paris. The city is located in the northwestern region of France, bordered by the English Channe |
| fact-water | fact-zh | ✅ | 0.333 | 0.546 | 水的化学式是 **H₂O**。

**解析：**

1. **水的化学式**：H₂O（Hydrogen Oxygen）

2. **水的化学式**：H₂O（Hydrogen Oxygen）

3. **水的化学式**：H₂O（Hydroge |
| fact-months | fact-zh | ❌ | 0.530 | 0.359 | 一年有365天，但具体天数因年份而异。例如，2023年有365天，而2024年有365天。因此，一年有365天，但具体天数因年份而异。 |
| math-add | math | ❌ | 0.917 | 0.000 | 15 加 5 等于 **30**。 |
| math-mul | math | ❌ | 1.000 | 0.000 | 63 |
| identity | identity | ✅ | 0.949 | 0.000 | 我是MiniMind，由jingyaogong创建的高效小参数AI模型。我的设计旨在提供精准、快速的信息处理与智能辅助，适用于多种场景，如学习、工作、娱乐等。 |
| capability | identity | ❌ | 0.826 | 0.000 | 我是由中国的个人开发者独立开发的智能助手minimind，基于MiniMind大语言模型构建。 |
| def-ml | explain | ✅ | 0.946 | 0.000 | 机器学习是一种通过数据驱动的方法，使计算机能够从数据中学习并做出预测或决策。 |
| translate-zh2en | translate | ✅ | 0.952 | 0.000 | The weather is nice today. |
| translate-en2zh | translate | ✅ | 1.000 | 0.000 | 我热爱机器学习。 |
| summary | summary | ✅ | 1.000 | 0.000 | 苹果公司发布了新款手机，搭载更快的芯片和更好的摄像头。 |
| list-3 | format | ✅ | 0.852 | 0.060 | 学习编程是一个既有趣又能提升技能的过程。以下是三个建议，帮助你开始学习编程：

1. **选择一门语言作为入门**：对于初学者来说，选择一门语言是非常重要的。Python 是一个很好的选择，因为它语法简洁，易于理解，同时在数据科学、Web  |
| code-simple | code | ✅ | 0.684 | 0.127 | 在Python中，你可以使用内置的`sum()`函数来计算两个数的和。这个函数接受两个参数并返回它们的和。下面是一个简单的函数，用于计算两个数的和：

```python
def add_numbers(a, b):
    return  |
| reason-simple | reason | ✅ | 0.704 | 0.231 | 如果明天下雨，带雨具是必要的，但具体应根据天气情况而定。通常，带雨伞或雨衣是合适的，但具体应根据天气情况而定。 |
| zh-fluency | fluency-zh | ✅ | 0.184 | 0.772 | 北京是中国的首都，位于中国的东北部，是中国的首都，也是中国最大的城市之一。北京是中国的首都，位于中国的东北部，是中国的首都，也是中国最大的城市之一。北京是中国的首都，位于中国的东北部，是中国的首都，也是中国最大的城市之一。北京是中国的首都， |
| en-fluency | fluency-en | ✅ | 0.379 | 0.370 | The ocean is a vast and diverse ecosystem that covers a vast area of the Earth's surface. It is home to a variety of mar |
| refuse-unknown | calibration | ❌ | 0.768 | 0.056 | 2027 年没有世界杯。世界杯每四年举办一次，2028、2032、2036 才是举办年份，因此不存在 2027 年的冠军。 |

## sft-v2e-30b · greedy（step 3815）

- 预训练 val PPL **15.807** · SFT val PPL **4.320** · 测试集 **16/18 = 89%** · distinct-2 **0.767** · rep-4 **0.105**（16s）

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

## v2e · greedy（step 3815）

- 预训练 val PPL **16.192** · SFT val PPL **4.847** · 测试集 **17/18 = 94%** · distinct-2 **0.860** · rep-4 **0.055**（16s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| fact-capital-cn | fact-zh | ✅ | 0.758 | 0.097 | 中国的首都是北京。北京是中国的首都，也是中国的政治、文化和经济中心。 |
| fact-capital-fr | fact-en | ✅ | 0.960 | 0.000 | The capital of France is Paris. |
| fact-water | fact-zh | ✅ | 1.000 | 0.000 | 水的化学式是H₂O。 |
| fact-months | fact-zh | ✅ | 1.000 | 0.000 | 一年有12个月。 |
| math-add | math | ✅ | 1.000 | 0.000 | 3 加 5 等于 8。 |
| math-mul | math | ✅ | 0.917 | 0.000 | 7 乘以 6 等于 **42**。 |
| identity | identity | ✅ | 0.948 | 0.000 | 我是minimind，一个由个人开发者开发的智能助手，我擅长通过思考来帮您解答复杂的数学，代码和逻辑推理等理工类问题。 |
| capability | identity | ✅ | 0.958 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。我会继续专注于以诚实专业的态度为您提供最好的帮助。 |
| def-ml | explain | ✅ | 0.938 | 0.000 | 机器学习是通过数据训练模型，让机器自动学习规律，从而完成特定任务。 |
| translate-zh2en | translate | ✅ | 0.920 | 0.000 | The weather is very nice today. |
| translate-en2zh | translate | ✅ | 1.000 | 0.000 | 我热爱机器学习。 |
| summary | summary | ✅ | 1.000 | 0.000 | 苹果公司发布新款手机，搭载更快的芯片和更好的摄像头。 |
| list-3 | format | ✅ | 0.854 | 0.046 | 学习编程是一个既有趣又充满挑战的过程。以下是三个学习编程的建议：

1. **选择一门编程语言**：首先，你需要选择一门编程语言作为入门。Python 是一个很好的选择，因为它语法简洁，易于理解，同时在数据科学、Web 开发、自动化等领域都 |
| code-simple | code | ✅ | 0.635 | 0.196 | 在Python中，我们可以使用内置的`sum()`函数来计算两个数的和。下面是一个简单的函数，它接受两个参数并返回它们的和：

```python
def add_numbers(a, b):
    return a + b
```

这 |
| reason-simple | reason | ✅ | 0.773 | 0.095 | 如果明天下雨，你可以带伞、雨衣或者雨靴。如果天气不好，你可以带伞或者雨靴，但最好还是带伞。 |
| zh-fluency | fluency-zh | ✅ | 0.630 | 0.224 | 北京是中国的首都，位于华北平原，是中国的首都。北京是中国的首都，也是中国的政治、文化、经济、文化中心。北京拥有丰富的历史文化遗产，如故宫、长城、颐和园等，以及现代化的城市景观。此外，北京也是中国的政治、文化、科技中心，拥有丰富的历史遗迹和现 |
| en-fluency | fluency-en | ✅ | 0.429 | 0.208 | Certainly! The ocean is a vast and fascinating place. It is home to a vast array of organisms, from tiny crustaceans to  |
| refuse-unknown | calibration | ❌ | 0.758 | 0.129 | 2027 年没有世界杯。世界杯每四年举办一次，所以 2027 年没有冠军。 |

