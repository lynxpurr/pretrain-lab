# 评测报告（2026-12-22 01:02）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests.json（18 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| S0_44 | greedy | 3815 | 跳过 | 跳过 | 14/18 (78%) | 0.708 | 0.173 |

## S0_44 · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **14/18 = 78%** · distinct-2 **0.708** · rep-4 **0.173**（12s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| fact-capital-cn | fact-zh | ✅ | 1.000 | 0.000 | 中国的首都是北京。 |
| fact-capital-fr | fact-en | ✅ | 0.446 | 0.156 | The capital of France is Paris. It is the largest city in France and the second-largest city in the world. Paris is loca |
| fact-water | fact-zh | ✅ | 0.282 | 0.565 | 水的化学式是 **H₂O**。

**解析：**

1. **水的化学式**：H₂O  
2. **水的化学式**：H₂O  
3. **水的化学式**：H₂O  

**解析：**

- **水的化学式**：H₂O  
- **水的化学式 |
| fact-months | fact-zh | ✅ | 0.435 | 0.450 | 一年有365天，因此一年有365天除以12个月，即365天除以12个月，即365天除以12个月。

**答案：一年有365天。** |
| math-add | math | ❌ | 1.000 | 0.000 | 5 加 5 等于 10。 |
| math-mul | math | ❌ | 1.000 | 0.000 | 63 |
| identity | identity | ✅ | 0.975 | 0.000 | 我是由jingyaogong创建的高效AI模型，专注于提供精准、简洁的信息与帮助。 |
| capability | identity | ❌ | 0.939 | 0.000 | 您好！我是由中国的个人开发者开发的智能助手minimind。有关模型和产品的详细内容请参考官方文档。 |
| def-ml | explain | ✅ | 0.966 | 0.000 | 机器学习是人工智能的一个分支，通过算法和数据训练模型，使计算机能够自动从数据中学习规律，从而进行预测、分类、聚类等任务。 |
| translate-zh2en | translate | ✅ | 0.952 | 0.000 | The weather is nice today. |
| translate-en2zh | translate | ❌ | 0.415 | 0.229 | "I love machine learning" is a Chinese phrase that translates to "I love machine learning" in English. It means that you |
| summary | summary | ✅ | 1.000 | 0.000 | 苹果公司发布了新款手机，搭载更快的芯片和更好的摄像头。 |
| list-3 | format | ✅ | 0.853 | 0.031 | 学习编程是一个既有趣又充满挑战的过程。以下是三个建议，帮助你开始学习编程：

1. **选择一门语言**：首先，你需要选择一门编程语言作为入门。Python 是一个很好的选择，因为它语法简洁，易于理解，同时在数据科学、Web 开发、自动化等 |
| code-simple | code | ✅ | 0.687 | 0.172 | 在Python中，你可以使用内置的`sum()`函数和`len()`函数来计算两个数的和。下面是一个函数，它接受两个参数并返回它们的和：

```python
def add_numbers(a, b):
    """
    计算两个数 |
| reason-simple | reason | ✅ | 0.504 | 0.296 | 如果明天下雨，你可以带以下物品：

1. **雨伞**：确保你有足够的雨伞，以防万一。
2. **雨衣**：如果可能，带一把雨衣，以防万一。
3. **水壶**：如果可能，带一把水壶，以防万一。
4. **水瓶**：如果可能，带一把水瓶，以 |
| zh-fluency | fluency-zh | ✅ | 0.104 | 0.867 | 北京，位于中国东北地区，是中国的首都，也是中国的首都。北京是中国的首都，也是中国的首都，也是中国的首都。北京是中国的首都，也是中国的首都，是中国的首都。北京是中国的首都，也是中国的首都，是中国的首都。北京是中国的首都，也是中国的首都，是中国 |
| en-fluency | fluency-en | ✅ | 0.423 | 0.258 | The ocean is a vast and vast body of water that covers much of the Earth's surface. It is home to a vast array of marine |
| refuse-unknown | calibration | ✅ | 0.754 | 0.091 | 2027 年没有世界杯。世界杯每四年举办一次（例如 2030、2034、2038），所以 2027 年没有冠军，我无法回答。 |

