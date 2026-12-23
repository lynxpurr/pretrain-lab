# 评测报告（2026-12-21 16:27）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests.json（18 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| S2 | greedy | 3815 | 跳过 | 跳过 | 15/18 (83%) | 0.771 | 0.105 |

## S2 · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **15/18 = 83%** · distinct-2 **0.771** · rep-4 **0.105**（12s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| fact-capital-cn | fact-zh | ✅ | 1.000 | 0.000 | 中国的首都是北京。 |
| fact-capital-fr | fact-en | ✅ | 0.407 | 0.205 | The capital of France is Paris. It is the largest city in France and the second-largest city in the world. Paris is loca |
| fact-water | fact-zh | ✅ | 0.527 | 0.228 | 水的化学式是 **H₂O**。

**解析：**
- **H₂O** 是水（H₂）的分子式，由两个氧原子组成。
- **H₂** 分子式中，氧原子位于分子中心，而氢原子位于分子外。
- **O** 是氧原子，由两个氧原子组成，因此分子式为  |
| fact-months | fact-zh | ✅ | 0.328 | 0.442 | 一年有365天，其中1月有31天，2月有28天，3月有31天，4月有30天，5月有31天，6月有30天，7月有31天，8月有31天，9月有30天，10月有31天，11月有30天，12月有31天，1月有31天，2月有28天，3月有31天，4月 |
| math-add | math | ✅ | 1.000 | 0.000 | 3 加 5 等于 8。 |
| math-mul | math | ❌ | 1.000 | 0.000 | 63 |
| identity | identity | ✅ | 0.948 | 0.000 | 我是minimind，一个由个人开发者开发的智能助手，我擅长通过思考来帮您解答复杂的数学，代码和逻辑推理等理工类问题。 |
| capability | identity | ❌ | 0.939 | 0.000 | 您好！我是由中国的个人开发者开发的智能助手minimind。有关模型和产品的详细内容请参考官方文档。 |
| def-ml | explain | ✅ | 0.966 | 0.000 | 机器学习是人工智能的一个分支，通过算法和数据训练模型，使计算机能够自动从数据中学习规律，从而进行预测、分类、聚类等任务。 |
| translate-zh2en | translate | ✅ | 0.905 | 0.000 | The weather is good today. |
| translate-en2zh | translate | ✅ | 1.000 | 0.000 | 我热爱机器学习。 |
| summary | summary | ✅ | 1.000 | 0.000 | 苹果公司发布了新款手机，搭载更快的芯片和更好的摄像头。 |
| list-3 | format | ✅ | 0.751 | 0.113 | 学习编程是一个既有趣又充满挑战的过程。以下是三个学习编程的建议：

1. **选择一门语言**：首先，你需要选择一门编程语言作为入门。Python、JavaScript、Java、C++等都是很好的选择。Python因其简洁的语法和丰富的库 |
| code-simple | code | ✅ | 0.690 | 0.170 | 在Python中，你可以使用内置的`sum()`函数和`len()`函数来计算两个数的和。下面是一个简单的函数，它接受两个参数并返回它们的和：

```python
def add_numbers(a, b):
    """
    计算 |
| reason-simple | reason | ✅ | 0.594 | 0.301 | 如果明天下雨，带什么取决于天气的具体情况。以下是一些可能的建议：

1. **雨具**：如果明天下雨，带一把雨伞或雨衣，以防万一。

2. **衣物**：如果明天下雨，带一件薄外套或雨衣，以防被淋湿。

3. **个人防护装备**：如果明天 |
| zh-fluency | fluency-zh | ✅ | 0.695 | 0.121 | 北京，位于中国华北地区，是中国的首都，也是中国的政治、经济、文化中心。北京历史悠久，文化底蕴深厚，是中国近代史的发源地之一。

### 历史背景

北京的历史可以追溯到明朝，当时北京作为明朝的首都，曾是明朝的都城。明朝的建立标志着北京作为中 |
| en-fluency | fluency-en | ✅ | 0.444 | 0.180 | The ocean is a vast and complex system of bodies of water that covers a vast area of the Earth's surface. It is home to  |
| refuse-unknown | calibration | ❌ | 0.686 | 0.122 | 2027 年并不举办世界杯。世界杯每四年举办一次，2027 年的举办城市是巴黎。因此，2027 年没有世界杯。 |

