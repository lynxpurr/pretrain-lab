# 评测报告（2026-12-21 13:55）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests.json（18 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| B | greedy | 3815 | 跳过 | 跳过 | 15/18 (83%) | 0.810 | 0.092 |

## B · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **15/18 = 83%** · distinct-2 **0.810** · rep-4 **0.092**（13s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| fact-capital-cn | fact-zh | ✅ | 1.000 | 0.000 | 中国的首都是北京。 |
| fact-capital-fr | fact-en | ✅ | 0.467 | 0.138 | The capital of France is Paris. It is the largest city in France and the second-largest city in the world. Paris is loca |
| fact-water | fact-zh | ✅ | 0.385 | 0.434 | 水的化学式是H₂O。

**解析：**

1. **水的化学式**：H₂O

2. **水的化学式**：H₂O

3. **水的化学式**：H₂O

**答案：**

水的化学式是H₂O。 |
| fact-months | fact-zh | ❌ | 0.477 | 0.413 | 一年有365天，但根据日历，通常一年有365天，而不是365天。因此，一年有365天，而不是365天。

**答案：一年有365天。** |
| math-add | math | ✅ | 1.000 | 0.000 | 3 加 5 等于 8。 |
| math-mul | math | ❌ | 1.000 | 0.000 | 63 |
| identity | identity | ✅ | 0.986 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型，专注于提供精准、快速的信息与帮助。我的设计旨在以最小的计算资源实现最大的效能，适用于多种场景。 |
| capability | identity | ❌ | 0.939 | 0.000 | 您好！我是由中国的个人开发者开发的智能助手minimind。有关模型和产品的详细内容请参考官方文档。 |
| def-ml | explain | ✅ | 1.000 | 0.000 | 机器学习是一种通过数据训练模型，使计算机能够自动改进性能的方法。 |
| translate-zh2en | translate | ✅ | 0.952 | 0.000 | The weather is nice today. |
| translate-en2zh | translate | ✅ | 1.000 | 0.000 | "我热爱机器学习" |
| summary | summary | ✅ | 1.000 | 0.000 | 苹果公司发布了新款手机，搭载更快的芯片和更好的摄像头。 |
| list-3 | format | ✅ | 0.817 | 0.041 | 学习编程是一个循序渐进的过程，以下是一些建议，帮助你开始并逐步掌握编程：

1. **选择一门语言**：首先，选择一门编程语言作为入门。例如，如果你正在学习Python，那么Python是一个很好的选择。Python语法简洁，易于学习，同时 |
| code-simple | code | ✅ | 0.685 | 0.170 | 在Python中，你可以使用内置的 `sum()` 函数和 `len()` 函数来计算两个数的和。下面是一个函数，它接受两个参数，并返回它们的和：

```python
def add_two_numbers(a, b):
    """
 |
| reason-simple | reason | ✅ | 0.707 | 0.152 | 如果明天下雨，带什么取决于你所在的位置和天气情况。以下是一些可能的建议：

1. **携带雨具**：如果可能的话，带一把雨伞或一把雨衣，以防万一。

2. **保持干燥**：如果可能的话，带一把干燥的雨伞或雨衣，以防雨水打湿。

3. ** |
| zh-fluency | fluency-zh | ✅ | 0.770 | 0.020 | 北京，位于中国华北平原的东北部，是中华民族的摇篮，也是中国的政治、文化、经济、科技中心。北京是中国的首都，也是世界文化、科技、经济、教育、旅游等各个领域的重要中心。

### 历史与文化

北京的历史可以追溯到公元前3世纪的周朝，当时的北京 |
| en-fluency | fluency-en | ✅ | 0.399 | 0.289 | The ocean is a vast and diverse ecosystem that includes a vast array of ecosystems, including the ocean floor, the ocean |
| refuse-unknown | calibration | ✅ | 1.000 | 0.000 | 我无法确定。2027 年的世界杯尚未举行，冠军要等活动结束后才会揭晓。建议关注官方消息。 |

