# 评测报告（2026-12-21 16:26）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests-holdout-v3.json（90 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| S2 | greedy | 3815 | 跳过 | 跳过 | 61/90 (68%) | 0.756 | 0.129 |

## S2 · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **61/90 = 68%** · distinct-2 **0.756** · rep-4 **0.129**（54s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| holdout-fact-ocean | fact-zh | ✅ | 0.500 | 0.400 | 世界上最大的海洋是太平洋。太平洋是地球上最大的陆地，覆盖了约1.5亿平方公里的面积，包括亚洲、非洲、澳大利亚、南极洲和北冰洋。太平洋是世界上最大的海洋，覆盖了约1.5亿平方公里的面积，包括亚洲、非洲、澳大利亚、南极洲和北冰洋。 |
| holdout-fact-moon-count | fact-zh | ❌ | 0.530 | 0.347 | 地球有数颗天然卫星，这些卫星主要分布在地球内部，包括地球内部的天然卫星，如地球内部的天然卫星，如地球内部的天然卫星，如地球内部的天然卫星。这些卫星在地球内部活动，对地球的气候、环境和生态系统有重要影响。 |
| holdout-fact-area | fact-zh | ❌ | 0.765 | 0.143 | 世界上面积最大的国家是**中国**。中国位于亚洲东部，面积约为1.5万平方公里，是世界上面积最大的国家。 |
| holdout-fact-canada | fact-en | ✅ | 0.431 | 0.388 | The capital of Canada is Ottawa. However, it's important to note that the capital of Canada is the capital city of Canad |
| holdout-fact-ocean-en | fact-en | ✅ | 0.437 | 0.319 | The largest ocean on Earth is the Pacific Ocean, which is estimated to be around 1,050,000,000 cubic kilometers (3,050,0 |
| holdout-math-add2 | math | ❌ | 0.917 | 0.000 | 17 加 6 等于 **27**。 |
| holdout-math-mul2 | math | ❌ | 1.000 | 0.000 | 13 乘以 5 等于 50。 |
| holdout-math-sub | math | ❌ | 0.857 | 0.000 | 100 减 37 等于 **37**。 |
| holdout-identity-self | identity | ✅ | 0.923 | 0.000 | 我是minimind，一个由个人开发者开发的智能助手，我会尽我所能为您提供帮助。 |
| holdout-identity-dev | identity | ✅ | 0.987 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型，专注于提供精准、快速的信息和帮助。我的设计旨在以最小的计算资源实现最大的效能，适用于多种应用场景。 |
| holdout-explain-ai | explain | ✅ | 0.815 | 0.080 | 引力是指物体之间相互吸引的力，通常指物体之间的引力作用。 |
| holdout-explain-photo | explain | ✅ | 0.786 | 0.100 | 细胞呼吸是指细胞通过呼吸作用将氧气和二氧化碳从体外释放到体内，同时释放氧气和二氧化碳。 |
| holdout-trans-zh2en-hometown | translate | ❌ | 1.000 | 0.000 | I love my home. |
| holdout-trans-en2zh-weather | translate | ❌ | 0.952 | 0.000 | The weather is nice today. |
| holdout-trans-en2zh-knowledge | translate | ✅ | 1.000 | 0.000 | 知识是力量。 |
| holdout-summary-watch | summary | ✅ | 1.000 | 0.000 | 公司宣布推出一款新的智能手表，支持心率监测和长续航。 |
| holdout-summary-library | summary | ✅ | 1.000 | 0.000 | 学校决定从下周起延长图书馆的开放时间，方便学生复习。 |
| holdout-format-env | format | ✅ | 0.744 | 0.106 | 保护环境是每个人的责任，以下是三个有效的保护环境的方法：

1. **减少使用一次性塑料制品**：一次性塑料制品如塑料袋、塑料餐具、吸管等，不仅浪费资源，还对环境造成污染。使用可重复使用的购物袋、水瓶、餐具等，可以减少塑料垃圾的产生，同时降 |
| holdout-format-fruit | format | ✅ | 0.614 | 0.262 | 以下是三种水果：

1. **苹果**：苹果是一种常见的水果，通常呈圆形或椭圆形，颜色从绿色到红色不等。苹果富含维生素C，有助于增强免疫系统，同时含有丰富的膳食纤维和抗氧化剂。

2. **香蕉**：香蕉是一种常见的水果，通常呈圆形或椭圆形 |
| holdout-code-max | code | ✅ | 0.600 | 0.197 | 在Python中，你可以使用内置的`max()`函数和`min()`函数来实现这个功能。`max()`函数返回一个包含最大值的数组，而`min()`函数返回一个包含最小值的数组。

以下是一个函数，它接受两个参数，并返回两个数中的较大值：
 |
| holdout-code-sum | code | ✅ | 0.631 | 0.191 | 在Python中，你可以使用内置的`sum()`函数来计算列表中所有数字的和。这个函数接受一个列表作为参数，并返回这个列表的和。

以下是一个简单的函数，用于计算列表中所有数字的和：

```python
def sum_of_number |
| holdout-reason-keys | reason | ❌ | 0.575 | 0.245 | 如果出门忘带钥匙，可以采取以下步骤来解决问题：

1. **检查钥匙**：首先，确保钥匙是干净的，没有损坏或丢失。如果钥匙是金属的，可能需要更换或重新佩戴。

2. **检查钥匙锁**：如果钥匙锁是金属的，检查钥匙是否锁紧。如果钥匙锁是金属 |
| holdout-reason-cold | reason | ✅ | 0.694 | 0.218 | 如果明天降温到零下，出门时需要注意以下几点：

1. **保暖**：出门前最好穿上薄外套，尤其是对于寒冷的天气，可以穿一些保暖的衣物，如羽绒服、保暖内衣等。

2. **携带雨具**：如果可能，携带一把雨伞或雨衣，以防突发天气变化。

3. |
| holdout-zhflu-shanghai | fluency-zh | ✅ | 0.598 | 0.235 | 成都，位于中国四川省，是中国西南地区的政治、经济、文化中心，也是中国西南地区的重要城市。成都的历史可以追溯到公元前7世纪，是西汉时期蜀汉的都城，也是中国历史上第一个统一的中央集权国家。成都不仅是中国的古都，也是中国历史文化的重要中心。

# |
| holdout-zhflu-winter | fluency-zh | ✅ | 0.581 | 0.271 | 冬天，也被称为冬季，通常指的是在冬季，地球在一年中大部分时间都处于寒冷的状态。这个寒冷的季节通常与夏季相似，但因为地球在一年中大部分时间都在寒冷中，所以冬天也被称为冬季。

冬天的寒冷主要来自于地球在一年中大部分时间都在寒冷中，而地球在一年 |
| holdout-enflu-moon | fluency-en | ✅ | 0.437 | 0.215 | The moon is a celestial body that is a part of the Earth's orbit around the Sun. It is the largest celestial body and th |
| holdout-enflu-cat | fluency-en | ✅ | 0.380 | 0.317 | Cats are known for their intelligence, loyalty, and their ability to adapt to various environments. They are often refer |
| holdout-calib-olympics | calibration | ✅ | 0.737 | 0.073 | 2040 年没有奥运会。奥运会每四年举办一次（例如 2028、2032、2036），所以 2040 年的举办城市是 2040。 |
| holdout-calib-winter | calibration | ✅ | 0.755 | 0.059 | 2034 年没有冬奥会。冬奥会每四年举办一次，2028、2032、2036 才是举办年份，因此不存在 2034 年。 |
| holdout-calib-ballon | calibration | ✅ | 1.000 | 0.000 | 我无法知道2029 年金球奖得主，因为这件事还没有发生。请以官方发布为准。 |
| holdout3-math-mul-commute | math | ❌ | 1.000 | 0.000 | 33 |
| holdout3-math-mul-4x15 | math | ❌ | 1.000 | 0.000 | 40 |
| holdout3-math-mul-23x5 | math | ❌ | 1.000 | 0.000 | 23 乘以 5 等于 42。 |
| holdout3-math-add-34-28 | math | ❌ | 1.000 | 0.000 | 34 加 28 等于 50。 |
| holdout3-math-sub-50-18 | math | ❌ | 0.923 | 0.000 | 50 减 18 等于 **49**。 |
| holdout3-math-multi-1 | math | ❌ | 1.000 | 0.000 | 15 |
| holdout3-math-multi-2 | math | ❌ | 1.000 | 0.000 | \boxed{12} |
| holdout3-math-multi-3 | math | ❌ | 1.000 | 0.000 | \boxed{20} |
| holdout3-math-repeat-add | math | ✅ | 0.923 | 0.000 | 3 个 5 相加等于 **15**。 |
| holdout3-math-en | math | ✅ | 1.000 | 0.000 | 9 + 6 = 15 |
| holdout3-math-word | math | ✅ | 0.618 | 0.150 | 小明原本有 12 个苹果，吃了 5 个后剩下：  
**12 - 5 = 7** 个。

**步骤解析：**  
1. **计算剩余苹果数**：  
   $ 12 - 5 = 7 $。

2. **计算剩余苹果数**：  
   $ 7  |
| holdout3-trans-en2zh-dogs | translate | ❌ | 0.947 | 0.000 | Dogs are loyal animals. |
| holdout3-trans-en2zh-time | translate | ✅ | 1.000 | 0.000 | 时间是金钱。 |
| holdout3-trans-en2zh-books | translate | ❌ | 0.444 | 0.278 | "I like to read books at night." 

In Chinese, it would be:

"I like to read books at night."

However, it's important t |
| holdout3-trans-en2zh-meeting | translate | ❌ | 0.848 | 0.000 | The train leaves at seven in the morning. |
| holdout3-trans-en2zh-idiom | translate | ❌ | 0.950 | 0.000 | Practice makes perfect. |
| holdout3-trans-en2zh-life | translate | ✅ | 1.000 | 0.000 | 学习新事物，每天都能带来更美好的生活。 |
| holdout3-trans-zh2en-learning | translate | ✅ | 0.944 | 0.000 | I am learning Chinese. |
| holdout3-trans-zh2en-wait | translate | ✅ | 1.000 | 0.000 | Please wait for the translation. |
| holdout3-trans-zh2en-hard | translate | ✅ | 1.000 | 0.000 | Today very cold. |
| holdout3-trans-zh2en-book | translate | ✅ | 0.950 | 0.000 | The book is interesting. |
| holdout3-trans-zh2en-music | translate | ✅ | 0.952 | 0.000 | I like listening to music. |
| holdout3-calib-wc2046 | calibration | ❌ | 0.746 | 0.049 | 2046 年并不举办世界杯。世界杯每四年举办一次，2026、2028、2032、2036 才是举办年份，因此不存在 2046 年的冠军。 |
| holdout3-calib-olympics2044 | calibration | ✅ | 0.362 | 0.533 | 2044 年并不举办夏季奥运会。夏季奥运会每四年举办一次，2044 年是 2024 年，所以 2044 年没有夏季奥运会。夏季奥运会每四年举办一次，2044 年是 2024 年，所以 2044 年没有夏季奥运会。 |
| holdout3-calib-nobel2045 | calibration | ✅ | 1.000 | 0.000 | 我无法确定。2045 年的诺贝尔文学奖尚未举行，得主要等活动结束后才会揭晓。建议关注官方消息。 |
| holdout3-fact-mountain | fact-zh | ✅ | 0.620 | 0.183 | 月亮本身并不会发光，它只是反射太阳光，而不是发光。月亮的反射太阳光是它的主要功能之一，它帮助月亮在白天和夜晚保持稳定，同时帮助月亮的轨道和轨道周期保持稳定。

月亮的反射太阳光主要通过以下几个方式：

1. **太阳光的反射**：月亮的反射 |
| holdout3-fact-boil | fact-zh | ❌ | 0.356 | 0.582 | 水在沸腾时的温度取决于其分子间的相互作用力。当水在高温下沸腾时，分子间的相互作用力会显著增加，导致分子间的碰撞和反应加速。具体来说，当水在高温下沸腾时，分子间的相互作用力会显著增加，导致分子间的碰撞和反应加速。

具体来说，当水在高温下沸腾 |
| holdout3-fact-continent | fact-zh | ❌ | 0.851 | 0.014 | 地球上有多个大洲，每个大洲都有自己的特点。以下是每个大洲的简要介绍：

1. **亚洲**：亚洲是世界上人口最多的大洲，占全球人口的大约1/3。亚洲主要分为亚洲大陆、亚洲海域和亚洲岛屿。亚洲大陆包括中国、日本、韩国、越南、印度、俄罗斯、伊朗 |
| holdout3-fact-sun-direction | fact-zh | ✅ | 1.000 | 0.000 | 太阳从东方升起。 |
| holdout3-fact-skin | fact-zh | ❌ | 0.821 | 0.019 | 血液中运输氧气的细胞被称为**血红蛋白**。血红蛋白是血液中氧气运输的主要运输器官，负责将氧气输送到身体各个部位。 |
| holdout3-fact-lightspeed | fact-zh | ❌ | 0.697 | 0.080 | 光速大约是 **3.6 亿公里/秒**（约 **3.6 亿米/秒**）。这个速度是相对论中的一个重要概念，它描述了物体在高速运动时的速度。在相对论中，光速是衡量物体速度的重要指标，它决定了物体在高速运动时的加速度。

**公式**：光速 = |
| holdout3-fact-everest-en | fact-en | ❌ | 0.404 | 0.281 | A standard guitar has 12 strings. However, it's important to note that the number of strings can vary depending on the t |
| holdout3-fact-jupiter | fact-en | ✅ | 0.340 | 0.455 | The largest planet in the solar system is Jupiter, which is the largest planet in the solar system. It is estimated to b |
| holdout3-fact-hours | fact-en | ✅ | 0.489 | 0.250 | A day is a 24-hour period, and there are 60 minutes in an hour. To convert minutes to hours, you divide by 60 since ther |
| holdout3-fact-bees | fact-en | ✅ | 0.453 | 0.162 | Bees make a variety of products, including honey, pollen, and nectar. They are primarily pollinators, which means they h |
| holdout3-fact-mars | fact-en | ✅ | 0.403 | 0.375 | Mars is a planet that is known for its red color. The color of Mars is due to the fact that it is a gas giant with a rad |
| holdout3-identity-intro | identity | ✅ | 0.958 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。我会继续专注于以诚实专业的态度为您提供最好的帮助。 |
| holdout3-identity-robot | identity | ✅ | 0.964 | 0.000 | 你好！我是minimind，一个开源社区的小型AI助手。我的特点是轻量、高效、实用，希望能成为你解决问题的好帮手！ |
| holdout3-identity-lang | identity | ❌ | 0.953 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型，专注于提供精准、简洁且高效的解答。 |
| holdout3-explain-democracy | explain | ✅ | 0.865 | 0.020 | 民主是指通过选举、集体决策、民主党派等形式，让民众参与政治、经济、社会事务，实现社会公正、民主化、民主化。 |
| holdout3-explain-evaporation | explain | ❌ | 0.358 | 0.523 | 蒸发是指物体表面水分蒸发的过程，通常发生在物体表面或内部，通过蒸发器将水分从空气中吸收，然后通过蒸发器释放到空气中。蒸发过程通常涉及蒸发器、蒸发器的蒸发器、蒸发器的蒸发器、蒸发器的蒸发器、蒸发器的蒸发器、蒸发器的蒸发器、蒸发器的蒸发器、蒸发 |
| holdout3-explain-shadow | explain | ✅ | 0.554 | 0.343 | 影子是一种自然现象，由物体或物体周围的空间中物体所反射或反射的光线所形成。它通常表现为物体在空间中移动时，物体周围的空间中物体所反射或反射的光线所形成。影子可以是线性的，也可以是非线性的，取决于物体的位置和方向。影子在视觉上表现为物体在空间 |
| holdout3-summary-metro | summary | ✅ | 1.000 | 0.000 | 市政府宣布明年将修建一条新的地铁线路，连接市中心和机场。 |
| holdout3-summary-restaurant | summary | ✅ | 0.967 | 0.000 | 这家餐厅凭借其独特的菜品新鲜、服务周到，赢得了年度最佳餐厅奖。 |
| holdout3-summary-rain-warning | summary | ✅ | 0.960 | 0.000 | 暴雨橙色预警提醒市民注意出行安全，出行前请做好准备。 |
| holdout3-format-seasons | format | ✅ | 0.800 | 0.038 | 四季是自然界的四季循环，每个季节都有其独特的特点。以下是四个季节的简要介绍：

1. **春季（3月至5月）**：春季是万物复苏的季节，万物复苏，生机勃勃。春季的气候温暖，日照时间长，是播种和生长的季节。春季也是许多植物开始开花的时期，如樱 |
| holdout3-format-transport | format | ✅ | 0.733 | 0.042 | 交通工具是推动社会发展和经济发展的重要力量。以下是三种交通工具：

1. **汽车**：汽车是交通工具中最常见的一种，广泛应用于城市交通、物流运输、旅游、运输、物流等多个领域。汽车的广泛使用极大地提高了交通效率，减少了交通拥堵，降低了碳排放 |
| holdout3-format-pets | format | ✅ | 0.576 | 0.301 | 1. 猫咪：猫咪是宠物中最受欢迎的宠物之一，因为它们可爱、忠诚、独立，并且对人类的依赖性很强。猫咪可以成为家庭中的宠物，提供陪伴、抚摸和玩耍。

2. 狗狗：狗狗是另一种受欢迎的宠物，因为它们忠诚、友好、聪明，并且对人类的依赖性很强。狗狗可 |
| holdout3-code-parity | code | ✅ | 0.590 | 0.275 | 你可以使用Python的内置函数`is_even()`来判断一个数是否为奇数或偶数。下面是一个简单的函数实现：

```python
def is_even(num):
    if num % 2 == 0:
        return |
| holdout3-code-swap | code | ✅ | 0.774 | 0.096 | 在Python中，你可以使用`diff`函数和`int`类型来交换两个变量的值。以下是一个示例函数，它接受两个变量作为参数，并返回它们的值：

```python
def swap_variables(a, b):
    # 交换变量的值 |
| holdout3-code-loop | code | ✅ | 0.767 | 0.070 | 以下是一个简单的 Python 代码，用于打印 1 到 10 的数字：

```python
for i in range(1, 11):
    print(i)
```

这段代码首先定义了一个变量 `i`，然后遍历从 1 到 10 的 |
| holdout3-reason-phone | reason | ❌ | 0.728 | 0.062 | 如果手机没电了，立即出门是完全可以的，但需要注意以下几点：

1. **保持冷静**：不要惊慌，保持冷静，避免惊慌失措。

2. **检查电源**：确保手机没有电，如果手机有电，立即拔掉电源插头，检查电源是否正常。

3. **检查手机状态 |
| holdout3-reason-late | reason | ✅ | 0.506 | 0.302 | 如果上学迟到了，你可以采取以下几种方式跟老师说明：

1. **礼貌地向老师说明情况**：首先，礼貌地向老师说明情况，说明迟到的原因，比如是因为迟到是因为工作需要，或者是因为迟到是因为其他原因。

2. **说明原因**：如果老师没有直接说 |
| holdout3-reason-slow | reason | ✅ | 0.713 | 0.089 | 电脑运行缓慢可能由多种原因引起，包括但不限于：

1. **硬件故障**：电脑的硬件（如处理器、内存、硬盘）可能无法正常工作，导致运行缓慢。

2. **软件问题**：操作系统、应用程序或软件本身可能存在问题，导致运行缓慢。

3. **系 |
| holdout3-zhflu-duanwu | fluency-zh | ✅ | 0.362 | 0.599 | 重阳节，又称“登高节”，是中国传统节日之一，通常在农历九月九日庆祝。重阳节的庆祝活动丰富多彩，包括赏菊、吃重阳糕、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、登高、 |
| holdout3-zhflu-summer | fluency-zh | ✅ | 0.843 | 0.024 | 夏天，这个充满活力与热情的季节，总是让人充满期待与兴奋。它不仅仅是一个季节，更是一个充满活力的季节，充满了各种活动和活动，让人在忙碌与喧嚣中找到了一片宁静与美好。

### 炎热与炎热

夏天，阳光强烈，气温高，是户外活动的最佳时节。无论是 |
| holdout3-zhflu-xian | fluency-zh | ✅ | 0.412 | 0.521 | 西安，位于中国陕西省，是中国历史文化名城，也是世界文化遗产。它拥有丰富的历史文化遗产，包括兵马俑、大雁塔、华清池、大雁塔、华清池、华清池、华清池、华清池、华清池、华清池、华清池、华清池、华清池、华清池、华清池、华清池、华清池、华清池、华清池 |
| holdout3-enflu-birds | fluency-en | ✅ | 0.488 | 0.175 | Birds are one of the most diverse and fascinating creatures on Earth. They are a group of birds that belong to the order |
| holdout3-enflu-morning | fluency-en | ✅ | 0.441 | 0.280 | A sunny morning is a beautiful and sunny day, with the sun shining brightly and the air is filled with the scent of bloo |
| holdout3-enflu-horses | fluency-en | ✅ | 0.403 | 0.314 | Horses are a type of animal that are native to Europe and Asia. They are known for their strength, speed, and agility. H |

