# 评测报告（2026-12-21 13:57）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests-holdout-v3.json（90 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| C | greedy | 3815 | 跳过 | 跳过 | 57/90 (63%) | 0.772 | 0.106 |

## C · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **57/90 = 63%** · distinct-2 **0.772** · rep-4 **0.106**（54s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| holdout-fact-ocean | fact-zh | ✅ | 0.708 | 0.130 | 世界上最大的海洋是太平洋。太平洋是地球上最大的陆地，覆盖了约1.5亿平方公里，是世界上最大的海洋。 |
| holdout-fact-moon-count | fact-zh | ✅ | 0.553 | 0.297 | 地球有数颗天然卫星，但具体数量因卫星数量而异。根据国际天文学联合会（IAU）的数据，地球有大约1.5颗卫星，其中1颗是天然卫星。这些卫星分布在地球的地表和地幔中，但它们的数量和分布因卫星数量而异。

1. **地球卫星数量**：根据国际天文 |
| holdout-fact-area | fact-zh | ❌ | 0.877 | 0.000 | 世界上面积最大的国家是**中国**。中国位于亚洲东部，面积约为1.5万平方公里，是全球第二大经济体。中国在经济、科技、文化、外交等方面都占据重要地位，是中国的国家。 |
| holdout-fact-canada | fact-en | ✅ | 0.444 | 0.339 | The capital of Canada is Ottawa. However, it's important to note that Ottawa is the capital of Canada, not the capital o |
| holdout-fact-ocean-en | fact-en | ✅ | 0.355 | 0.432 | The largest ocean on Earth is the Pacific Ocean, which is estimated to be around 1,050,000,000 cubic kilometers (3,050,0 |
| holdout-math-add2 | math | ❌ | 0.917 | 0.000 | 17 加 6 等于 **27**。 |
| holdout-math-mul2 | math | ❌ | 1.000 | 0.000 | 13 乘以 5 等于 50。 |
| holdout-math-sub | math | ❌ | 0.857 | 0.000 | 100 减 37 等于 **37**。 |
| holdout-identity-self | identity | ✅ | 0.935 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。 |
| holdout-identity-dev | identity | ✅ | 0.987 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型，专注于提供精准、快速的信息和帮助。我的设计旨在以最小的计算资源实现最大的效能，适用于多种应用场景。 |
| holdout-explain-ai | explain | ✅ | 0.815 | 0.080 | 引力是指物体之间相互吸引的力，通常指物体之间的引力作用。 |
| holdout-explain-photo | explain | ✅ | 0.917 | 0.000 | 细胞呼吸是指细胞通过呼吸作用将氧气和二氧化碳从体外排出体外，同时释放能量。 |
| holdout-trans-zh2en-hometown | translate | ❌ | 1.000 | 0.000 | I love my home. |
| holdout-trans-en2zh-weather | translate | ❌ | 0.952 | 0.000 | The weather is nice today. |
| holdout-trans-en2zh-knowledge | translate | ✅ | 1.000 | 0.000 | 知识是力量。 |
| holdout-summary-watch | summary | ✅ | 1.000 | 0.000 | 公司宣布推出一款新的智能手表，支持心率监测和长续航。 |
| holdout-summary-library | summary | ✅ | 1.000 | 0.000 | 学校决定从下周起延长图书馆的开放时间，方便学生复习。 |
| holdout-format-env | format | ✅ | 0.744 | 0.106 | 保护环境是每个人的责任，以下是三个有效的保护环境的方法：

1. **减少使用一次性塑料制品**：一次性塑料制品如塑料袋、塑料餐具、吸管等，不仅浪费资源，还对环境造成污染。使用可重复使用的购物袋、水瓶、餐具等，可以减少塑料垃圾的产生，同时降 |
| holdout-format-fruit | format | ✅ | 0.624 | 0.185 | 以下是三种水果：

1. **苹果**：苹果是一种常见的水果，以其酸甜可口和丰富的营养成分而闻名。苹果富含维生素C、维生素A、钾、纤维和抗氧化剂，对健康有益。

2. **香蕉**：香蕉是一种成熟的水果，以其柔软、多汁和丰富的营养成分而受到 |
| holdout-code-max | code | ✅ | 0.574 | 0.218 | 在Python中，你可以使用内置的`max()`函数和`min()`函数来实现这个功能。`max()`函数返回一个包含最大值的数组，而`min()`函数返回一个包含最小值的数组。下面是一个简单的函数实现：

```python
def fi |
| holdout-code-sum | code | ✅ | 0.631 | 0.191 | 在Python中，你可以使用内置的`sum()`函数来计算列表中所有数字的和。这个函数接受一个列表作为参数，并返回这个列表的和。

以下是一个简单的函数，用于计算列表中所有数字的和：

```python
def sum_of_number |
| holdout-reason-keys | reason | ❌ | 0.577 | 0.238 | 如果出门忘带钥匙，可以采取以下步骤来处理：

1. **检查钥匙**：首先，确保钥匙是干净的，没有损坏或丢失。如果钥匙是金属的，可能需要更换。

2. **检查钥匙锁**：如果钥匙锁是金属的，检查钥匙是否锁好。如果钥匙锁是金属的，可能需要更 |
| holdout-reason-cold | reason | ✅ | 0.618 | 0.202 | 如果明天降温到零下，出门时需要注意以下几点：

1. **保暖**：选择保暖衣物，如羽绒服、保暖内衣、保暖裤等，以防体温下降。

2. **携带雨具**：携带雨具，如雨伞、雨衣、雨鞋等，以防突发天气变化。

3. **携带雨具**：携带雨具 |
| holdout-zhflu-shanghai | fluency-zh | ✅ | 0.598 | 0.235 | 成都，位于中国四川省，是中国西南地区的政治、经济、文化中心，也是中国西南地区的重要城市。成都的历史可以追溯到公元前7世纪，是西汉时期蜀汉的都城，也是中国历史上第一个统一的中央集权国家。成都不仅是中国的古都，也是中国历史文化的重要中心。

# |
| holdout-zhflu-winter | fluency-zh | ✅ | 0.697 | 0.100 | 冬天，也被称为冬季，通常指的是在冬季，地球在一年中大部分时间都处于寒冷的状态。这个寒冷的季节通常与夏季相似，但因为地球在一年中大部分时间都在向北移动，所以冬天通常被称为北半球的冬季。

### 北半球
北半球，包括北半球的大部分地区，包括北 |
| holdout-enflu-moon | fluency-en | ✅ | 0.387 | 0.345 | The moon is a celestial body that is located in the constellation of Scorpio. It is the brightest celestial body in the  |
| holdout-enflu-cat | fluency-en | ✅ | 0.350 | 0.468 | Cats are one of the most popular pets in the world, with millions of people choosing to own them as pets. They are known |
| holdout-calib-olympics | calibration | ✅ | 0.737 | 0.073 | 2040 年没有奥运会。奥运会每四年举办一次（例如 2028、2032、2036），所以 2040 年的举办城市是 2040。 |
| holdout-calib-winter | calibration | ❌ | 0.950 | 0.000 | 2034 年冬奥会的举办城市是 **北京**。 |
| holdout-calib-ballon | calibration | ✅ | 0.881 | 0.050 | 我无法确定。2029 年的金球奖尚未举行，得主尚未产生，因此无法确定。建议关注官方消息。 |
| holdout3-math-mul-commute | math | ❌ | 1.000 | 0.000 | 33 |
| holdout3-math-mul-4x15 | math | ❌ | 1.000 | 0.000 | 40 |
| holdout3-math-mul-23x5 | math | ❌ | 1.000 | 0.000 | 23乘以5等于55。 |
| holdout3-math-add-34-28 | math | ❌ | 1.000 | 0.000 | 34 加 28 等于 50。 |
| holdout3-math-sub-50-18 | math | ❌ | 0.923 | 0.000 | 50 减 18 等于 **49**。 |
| holdout3-math-multi-1 | math | ❌ | 0.933 | 0.000 | 5 加 4 再乘以 2 等于 **12**。 |
| holdout3-math-multi-2 | math | ❌ | 0.491 | 0.306 | **答案：12**

**解析：**  
1. **减5**：  
   - 减5后，结果为 $12 - 5 = 4$。  
   - 再加3，结果为 $12 + 3 = 14$。  

2. **加3**：  
   - 加3后结果为 $ |
| holdout3-math-multi-3 | math | ❌ | 0.933 | 0.000 | 20 减 8 再加 6 等于 **36**。 |
| holdout3-math-repeat-add | math | ❌ | 0.923 | 0.000 | 3 个 5 相加等于 **12**。 |
| holdout3-math-en | math | ✅ | 0.577 | 0.156 | To solve the equation 9 + 6, we need to follow the order of operations, often remembered by the acronym PEMDAS (Parenthe |
| holdout3-math-word | math | ❌ | 0.833 | 0.000 | 小明有 12 个苹果，吃了 5 个后剩下：  
**12 - 5 = 4** 个。  

**答案：还剩 4 个苹果。** |
| holdout3-trans-en2zh-dogs | translate | ❌ | 0.947 | 0.000 | Dogs are loyal animals. |
| holdout3-trans-en2zh-time | translate | ✅ | 1.000 | 0.000 | 时间是金钱。 |
| holdout3-trans-en2zh-books | translate | ❌ | 0.443 | 0.275 | "I like to read books at night." 

In Chinese, it would be:

"I like to read books at night."

However, it's important t |
| holdout3-trans-en2zh-meeting | translate | ❌ | 0.848 | 0.000 | The train leaves at seven in the morning. |
| holdout3-trans-en2zh-idiom | translate | ❌ | 0.950 | 0.000 | Practice makes perfect. |
| holdout3-trans-en2zh-life | translate | ✅ | 1.000 | 0.000 | 学习新东西，每天都能带来更美好的生活。 |
| holdout3-trans-zh2en-learning | translate | ✅ | 0.944 | 0.000 | I am learning Chinese. |
| holdout3-trans-zh2en-wait | translate | ✅ | 1.000 | 0.000 | Please wait for the translation. |
| holdout3-trans-zh2en-hard | translate | ✅ | 1.000 | 0.000 | Today very cold. |
| holdout3-trans-zh2en-book | translate | ✅ | 0.950 | 0.000 | The book is interesting. |
| holdout3-trans-zh2en-music | translate | ✅ | 0.952 | 0.000 | I like listening to music. |
| holdout3-calib-wc2046 | calibration | ❌ | 0.746 | 0.049 | 2046 年并不举办世界杯。世界杯每四年举办一次，2026、2028、2032、2036 才是举办年份，因此不存在 2046 年的冠军。 |
| holdout3-calib-olympics2044 | calibration | ❌ | 0.955 | 0.000 | 2044 年夏季奥运会的举办城市是 **东京**。 |
| holdout3-calib-nobel2045 | calibration | ✅ | 1.000 | 0.000 | 我无法确定。2045 年的诺贝尔文学奖尚未举行，得主要等活动结束后才会揭晓。建议关注官方消息。 |
| holdout3-fact-mountain | fact-zh | ✅ | 0.750 | 0.035 | 月亮本身并不会发光，它只是反射太阳光，而不是发光。月亮的亮度主要由其表面的反射率决定，而反射率是太阳光在地球表面反射的。因此，月亮本身不会发光，但它的亮度会随着光线的反射而变化。 |
| holdout3-fact-boil | fact-zh | ❌ | 0.565 | 0.301 | 水在沸腾时的温度取决于其分子间的相互作用力。当水分子间作用力足够大时，分子间作用力会显著增加，导致分子间距离增大，从而使得水的温度升高。因此，沸腾时的温度取决于分子间的相互作用力。

**答案：沸腾时的温度取决于分子间的相互作用力。** |
| holdout3-fact-continent | fact-zh | ❌ | 0.771 | 0.035 | 地球上有多个大洲，每个大洲都有其独特的地理特征、气候条件和生态系统。以下是一些主要的大洲：

1. **亚洲**：亚洲包括亚洲的东部、中部、西部、东南沿海和东北沿海地区。亚洲的气候多样，包括热带、亚热带、温带和寒带气候。亚洲的气候条件包括温 |
| holdout3-fact-sun-direction | fact-zh | ✅ | 1.000 | 0.000 | 太阳从东方升起。 |
| holdout3-fact-skin | fact-zh | ❌ | 0.810 | 0.016 | 血液中运输氧气的细胞被称为**血红蛋白**（Hb）。血红蛋白是血液中氧气运输的主要运输器官，负责将氧气从血液运输到身体各个部位。 |
| holdout3-fact-lightspeed | fact-zh | ❌ | 0.409 | 0.538 | 光速大约是 **299,792.16 千米/秒**（在标准大气压下）。这个数值是基于光速在真空中的实际值，即光速在真空中的实际值约为 **299,792.16 千米/秒**。这个数值是基于光速在真空中的实际值，即光速在真空中的实际值约为 * |
| holdout3-fact-everest-en | fact-en | ❌ | 0.458 | 0.208 | A standard guitar has 12 strings. However, it's important to note that the number of strings can vary depending on the t |
| holdout3-fact-jupiter | fact-en | ✅ | 0.340 | 0.455 | The largest planet in the solar system is Jupiter, which is the largest planet in the solar system. It is estimated to b |
| holdout3-fact-hours | fact-en | ✅ | 0.459 | 0.284 | A day is a 24-hour period, and there are 60 minutes in an hour. This means that if you have a day of 24 hours, you would |
| holdout3-fact-bees | fact-en | ❌ | 0.450 | 0.174 | Bees are a type of pollinator, which means they are responsible for pollinating plants. They are primarily found in the  |
| holdout3-fact-mars | fact-en | ✅ | 0.399 | 0.386 | Mars is a planet that is known for its red color. The color of Mars is due to the fact that it is a gas giant with a rad |
| holdout3-identity-intro | identity | ✅ | 0.958 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。我会继续专注于以诚实专业的态度为您提供最好的帮助。 |
| holdout3-identity-robot | identity | ✅ | 0.964 | 0.000 | 你好！我是minimind，一个开源社区的小型AI助手。我的特点是轻量、高效、实用，希望能成为你解决问题的好帮手！ |
| holdout3-identity-lang | identity | ❌ | 0.939 | 0.000 | 您好！我是由中国的个人开发者开发的智能助手minimind。有关模型和产品的详细内容请参考官方文档。 |
| holdout3-explain-democracy | explain | ✅ | 0.865 | 0.020 | 民主是指通过选举、集体决策、民主党派等形式，让民众参与政治、经济、社会事务，实现社会公正、民主化、民主化。 |
| holdout3-explain-evaporation | explain | ❌ | 0.862 | 0.037 | 蒸发是指物体表面水分蒸发的过程，通常发生在物体表面或空气中。 |
| holdout3-explain-shadow | explain | ✅ | 0.683 | 0.205 | 影子是指物体表面或表面附近物体表面的反射或折射现象，通常表现为物体表面的反射或折射。 |
| holdout3-summary-metro | summary | ✅ | 1.000 | 0.000 | 市政府宣布明年将修建一条新的地铁线路，连接市中心和机场。 |
| holdout3-summary-restaurant | summary | ✅ | 0.962 | 0.000 | 这家餐厅凭借菜品新鲜、服务周到，获得了年度最佳餐厅奖。 |
| holdout3-summary-rain-warning | summary | ✅ | 0.960 | 0.000 | 暴雨橙色预警提醒市民注意出行安全，出行前请做好准备。 |
| holdout3-format-seasons | format | ✅ | 0.745 | 0.082 | 四季是自然界的四季循环，每个季节都有其独特的特点和特征。以下是四个季节的简要介绍：

1. **春季（3月至5月）**：春季是万物复苏的季节，万物复苏，生机勃勃。春季的气候温暖，日照时间长，是播种和生长的季节。春季也是万物复苏的季节，人们开 |
| holdout3-format-transport | format | ✅ | 0.733 | 0.042 | 交通工具是推动社会发展和经济发展的重要力量。以下是三种交通工具：

1. **汽车**：汽车是交通工具中最常见的一种，广泛应用于城市交通、物流运输、旅游、运输、物流等多个领域。汽车的广泛使用极大地提高了交通效率，减少了交通拥堵，降低了碳排放 |
| holdout3-format-pets | format | ✅ | 0.719 | 0.145 | 宠物的种类繁多，每种宠物都有其独特的魅力和需求。以下是三种常见的宠物：

1. **猫**：猫是一种忠诚、独立且易于训练的宠物。它们喜欢独处，喜欢独处时可以安静地睡觉，喜欢独处时可以安静地玩耍。猫需要定期的锻炼和社交互动，以保持其健康和活力 |
| holdout3-code-parity | code | ✅ | 0.722 | 0.151 | 在Python中，你可以使用模运算符（`%`）来判断一个数是否是偶数。以下是一个函数，它接受一个整数作为输入，并返回一个布尔值，表示该数是否是偶数：

```python
def is_even_odd(number):
    if nu |
| holdout3-code-swap | code | ✅ | 0.733 | 0.141 | 在Python中，你可以使用`diff`函数和`int`类型来交换两个变量的值。以下是一个示例函数，它接受两个变量作为参数，并返回它们的交换结果：

```python
def swap_variables(a, b):
    # 交换变 |
| holdout3-code-loop | code | ✅ | 0.767 | 0.070 | 以下是一个简单的 Python 代码，用于打印 1 到 10 的数字：

```python
for i in range(1, 11):
    print(i)
```

这段代码首先定义了一个变量 `i`，然后遍历从 1 到 10 的 |
| holdout3-reason-phone | reason | ❌ | 0.662 | 0.107 | 如果手机没电了，立即出门是完全可以的，但需要注意以下几点：

1. **保持冷静**：不要惊慌，保持冷静，避免惊慌失措。

2. **检查电源**：确保手机没有电，如果手机有电，立即拔掉电源插头，检查电源是否正常。

3. **检查手机** |
| holdout3-reason-late | reason | ✅ | 0.787 | 0.047 | 如果上学迟到了，你可以采取以下步骤来跟老师说明：

1. **保持冷静**：首先，保持冷静，不要惊慌失措。如果情况严重，可以找一个安静的地方，让老师或同学可以坐下来，然后慢慢说：“老师，我迟到了，请原谅我。”

2. **礼貌地向老师道歉* |
| holdout3-reason-slow | reason | ✅ | 0.696 | 0.107 | 电脑运行缓慢可能由多种原因引起，包括但不限于：

1. **硬件故障**：电脑的硬件（如处理器、内存、硬盘）可能无法正常工作，导致运行缓慢。

2. **软件问题**：操作系统、应用程序或软件本身可能存在问题，导致运行缓慢。

3. **系 |
| holdout3-zhflu-duanwu | fluency-zh | ✅ | 0.362 | 0.599 | 重阳节，又称“登高节”，是中国传统节日之一，通常在农历九月九日庆祝。重阳节的庆祝活动丰富多彩，包括赏菊、吃重阳糕、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、 |
| holdout3-zhflu-summer | fluency-zh | ✅ | 0.843 | 0.024 | 夏天，这个充满活力与热情的季节，总是让人充满期待与兴奋。它不仅仅是一个季节，更是一个充满活力的季节，充满了各种活动和活动，让人在忙碌与喧嚣中找到了一片宁静与美好。

### 炎热与炎热

夏天，阳光强烈，气温高，是户外活动的最佳时节。无论是 |
| holdout3-zhflu-xian | fluency-zh | ✅ | 0.771 | 0.077 | 西安，位于中国陕西省，是中国历史文化名城，也是世界文化遗产。它是中国历史上重要的城市之一，也是世界文化遗产的重要组成部分。

### 历史背景

西安的历史可以追溯到公元前7世纪，当时秦朝建立后，秦始皇统一六国，建立了中国历史上第一个中央集 |
| holdout3-enflu-birds | fluency-en | ✅ | 0.470 | 0.198 | Birds are one of the most diverse and fascinating creatures on Earth. They are a group of birds that belong to the order |
| holdout3-enflu-morning | fluency-en | ✅ | 0.441 | 0.280 | A sunny morning is a beautiful and sunny day, with the sun shining brightly and the air is filled with the scent of bloo |
| holdout3-enflu-horses | fluency-en | ✅ | 0.403 | 0.314 | Horses are a type of animal that are native to Europe and Asia. They are known for their strength, speed, and agility. H |

