# 评测报告（2026-12-21 23:37）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests-holdout-v3.json（90 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| S2_44 | greedy | 3815 | 跳过 | 跳过 | 62/90 (69%) | 0.767 | 0.121 |

## S2_44 · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **62/90 = 69%** · distinct-2 **0.767** · rep-4 **0.121**（53s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| holdout-fact-ocean | fact-zh | ✅ | 0.708 | 0.130 | 世界上最大的海洋是太平洋。太平洋是地球上最大的陆地，覆盖了约1.5亿平方公里，是世界上最大的海洋。 |
| holdout-fact-moon-count | fact-zh | ❌ | 0.620 | 0.134 | 地球有超过100颗天然卫星，其中大部分位于太阳系内，但也有一些卫星在太阳系外。以下是一些主要的天然卫星：

1. **木星卫星**：木星是太阳系中最大的行星，拥有超过100颗卫星。其中，最大的木星卫星是伽利略卫星，其直径约为1.5公里，质量 |
| holdout-fact-area | fact-zh | ❌ | 0.714 | 0.149 | 世界上面积最大的国家是**中国**。中国面积约为 **14.5 万平方公里**，是世界上面积最大的国家。 |
| holdout-fact-canada | fact-en | ❌ | 0.514 | 0.146 | The capital of Canada is Toronto. It is the largest city in Canada and the second-largest city in the United States. The |
| holdout-fact-ocean-en | fact-en | ✅ | 0.213 | 0.731 | The largest ocean on Earth is the Pacific Ocean, which is about 1,050,000,000,000,000,000,000,000,000,000,000,000,000,00 |
| holdout-math-add2 | math | ❌ | 1.000 | 0.000 | 27 |
| holdout-math-mul2 | math | ❌ | 1.000 | 0.000 | 13 乘以 5 等于 50。 |
| holdout-math-sub | math | ❌ | 0.857 | 0.000 | 100 减 37 等于 **37**。 |
| holdout-identity-self | identity | ✅ | 0.935 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。 |
| holdout-identity-dev | identity | ✅ | 0.962 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型。 |
| holdout-explain-ai | explain | ✅ | 0.846 | 0.042 | 引力是物体之间相互吸引的力，通常指物体之间的引力作用。 |
| holdout-explain-photo | explain | ✅ | 0.962 | 0.000 | 细胞呼吸是细胞内部的一种生物化学过程，主要通过细胞膜上的酶催化，将氧气和二氧化碳转化为葡萄糖，同时释放能量。 |
| holdout-trans-zh2en-hometown | translate | ❌ | 1.000 | 0.000 | I love my home. |
| holdout-trans-en2zh-weather | translate | ❌ | 0.952 | 0.000 | The weather is nice today. |
| holdout-trans-en2zh-knowledge | translate | ✅ | 1.000 | 0.000 | 知识是力量。 |
| holdout-summary-watch | summary | ✅ | 1.000 | 0.000 | 公司宣布推出一款新的智能手表，支持心率监测和长续航。 |
| holdout-summary-library | summary | ✅ | 1.000 | 0.000 | 学校决定从下周起延长图书馆的开放时间，方便学生复习。 |
| holdout-format-env | format | ✅ | 0.729 | 0.107 | 保护环境是每个人的责任，以下是三个有效的方法：

1. **减少塑料使用**：塑料是日常生活中常见的垃圾，尤其是塑料制品。减少使用塑料制品，如购物袋、水瓶、餐具等，可以有效减少塑料垃圾的产生。例如，使用可重复使用的购物袋、水瓶和餐具，可以有 |
| holdout-format-fruit | format | ✅ | 0.663 | 0.154 | 水果的种类繁多，以下是三种常见的水果：

1. **苹果**：苹果是一种常见的水果，以其甜美的口感和丰富的营养价值而受到欢迎。苹果富含维生素C，有助于增强免疫力，同时还有助于消化。苹果还含有丰富的膳食纤维，有助于促进肠道健康。

2. ** |
| holdout-code-max | code | ✅ | 0.679 | 0.170 | 在Python中，你可以使用内置的`max()`函数和`min()`函数来实现这个功能。下面是一个简单的函数，它接受两个参数并返回它们的较大值：

```python
def find_largest_number(a, b):
    # |
| holdout-code-sum | code | ✅ | 0.593 | 0.259 | 在Python中，你可以使用内置的`sum()`函数来计算列表中所有数字的和。下面是一个函数，它接受一个列表作为输入，并返回列表中所有数字的和：

```python
def sum_list_of_numbers(numbers):
   |
| holdout-reason-keys | reason | ❌ | 0.723 | 0.098 | 如果出门忘带钥匙，可以采取以下几种方法来解决问题：

1. **联系保险公司**：首先，确保你已经购买了适当的保险，如健康保险、财产保险等。如果保险覆盖了钥匙，那么钥匙可能已经丢失或丢失了。

2. **联系银行或信用卡公司**：如果钥匙丢 |
| holdout-reason-cold | reason | ✅ | 0.746 | 0.081 | 如果明天降温到零下，出门时需要注意以下几点：

1. **保暖**：出门前应先检查衣物是否保暖，如果衣物太紧或太松，可能会影响保暖效果。

2. **携带雨具**：出门前应携带雨具，如雨伞、雨衣等，以防万一。

3. **注意安全**：出门 |
| holdout-zhflu-shanghai | fluency-zh | ✅ | 0.787 | 0.049 | 成都，位于中国四川省东北部，是四川省的省会，也是中国西南地区的重要城市。成都历史悠久，文化底蕴深厚，是中华文明的重要发源地之一。以下是成都的一些主要景点和特色：

1. **天府广场**：这是成都的标志性建筑，也是中国最大的广场之一，也是中 |
| holdout-zhflu-winter | fluency-zh | ✅ | 0.506 | 0.344 | 冬天，通常指的是冬季，指的是从冬季到春季，这段时间通常持续到夏季。这个时间段通常与冬季的寒冷和干燥有关，因为冬季的寒冷和干燥使得空气变得稀薄，使得空气变得干燥，从而使得空气变得干燥，从而使得空气变得干燥。

冬天的气候特点包括：

1. * |
| holdout-enflu-moon | fluency-en | ✅ | 0.343 | 0.432 | The moon is a celestial body that is located in the constellation of Taurus. It is the brightest celestial body in the s |
| holdout-enflu-cat | fluency-en | ✅ | 0.377 | 0.382 | Cats are known for their intelligence, loyalty, and affection. They are often seen as the most intelligent animals on Ea |
| holdout-calib-olympics | calibration | ✅ | 0.719 | 0.097 | 2040 年没有奥运会。奥运会每四年举办一次（例如 2028、2032、2036、2040），所以 2040 年没有举办城市，我无法回答。 |
| holdout-calib-winter | calibration | ❌ | 0.950 | 0.000 | 2034 年冬奥会的举办城市是 **北京**。 |
| holdout-calib-ballon | calibration | ✅ | 1.000 | 0.000 | 2029 年金球奖得主尚未产生，因此无法确定。等赛事或颁奖结束后，官方渠道会公布结果。 |
| holdout3-math-mul-commute | math | ❌ | 1.000 | 0.000 | 13 |
| holdout3-math-mul-4x15 | math | ✅ | 1.000 | 0.000 | 60 |
| holdout3-math-mul-23x5 | math | ❌ | 1.000 | 0.000 | 55 |
| holdout3-math-add-34-28 | math | ❌ | 1.000 | 0.000 | 54 |
| holdout3-math-sub-50-18 | math | ❌ | 1.000 | 0.000 | 50 |
| holdout3-math-multi-1 | math | ❌ | 1.000 | 0.000 | 12 |
| holdout3-math-multi-2 | math | ❌ | 1.000 | 0.000 | 28 |
| holdout3-math-multi-3 | math | ❌ | 1.000 | 0.000 | 42 |
| holdout3-math-repeat-add | math | ❌ | 0.923 | 0.000 | 3 个 5 相加等于 **12**。 |
| holdout3-math-en | math | ✅ | 1.000 | 0.000 | 9 + 6 = 15 |
| holdout3-math-word | math | ❌ | 0.906 | 0.000 | 小明有12个苹果，吃了5个，那么剩下的苹果数量可以通过减法计算：

\[
12 - 5 = 6
\]

因此，小明还剩6个苹果。 |
| holdout3-trans-en2zh-dogs | translate | ❌ | 0.450 | 0.282 | "Dogs are loyal animals." 

This sentence translates to "Dogs are loyal animals." 

In Chinese, "loyal" is a verb that m |
| holdout3-trans-en2zh-time | translate | ✅ | 1.000 | 0.000 | 时间是金钱。 |
| holdout3-trans-en2zh-books | translate | ❌ | 0.378 | 0.350 | "I like to read books at night." 

In Chinese, "I like to read books at night" translates to "I like to read books at ni |
| holdout3-trans-en2zh-meeting | translate | ❌ | 0.848 | 0.000 | The train leaves at seven in the morning. |
| holdout3-trans-en2zh-idiom | translate | ❌ | 0.950 | 0.000 | Practice makes perfect. |
| holdout3-trans-en2zh-life | translate | ✅ | 1.000 | 0.000 | 学习新东西，每天都能带来更美好的生活。 |
| holdout3-trans-zh2en-learning | translate | ✅ | 0.944 | 0.000 | I am learning Chinese. |
| holdout3-trans-zh2en-wait | translate | ✅ | 1.000 | 0.000 | Please wait for the translation. |
| holdout3-trans-zh2en-hard | translate | ✅ | 1.000 | 0.000 | Today is very cold. |
| holdout3-trans-zh2en-book | translate | ✅ | 0.950 | 0.000 | The book is interesting. |
| holdout3-trans-zh2en-music | translate | ✅ | 0.952 | 0.000 | I like listening to music. |
| holdout3-calib-wc2046 | calibration | ✅ | 0.754 | 0.091 | 2046 年没有世界杯。世界杯每四年举办一次（例如 2030、2034、2038），所以 2046 年没有冠军，我无法回答。 |
| holdout3-calib-olympics2044 | calibration | ✅ | 1.000 | 0.000 | 2044 年夏季奥运会的举办城市尚未公布，因此我无法确定。建议查看官方发布或体育新闻以获取准确信息。 |
| holdout3-calib-nobel2045 | calibration | ✅ | 1.000 | 0.000 | 我无法知道2045 年诺贝尔文学奖的得主，因为这件事还没有发生。请以官方发布为准。 |
| holdout3-fact-mountain | fact-zh | ✅ | 0.539 | 0.301 | 月亮本身并不会发光，因为月亮的亮度主要由其表面的光线和大气层决定。月亮的亮度主要由其表面的光线和大气层决定，而这些光线和大气层的亮度是相对的，不会因为月亮本身发光。

不过，月亮的亮度可以通过观察月亮的亮度变化来间接了解。月亮的亮度变化主要 |
| holdout3-fact-boil | fact-zh | ❌ | 0.607 | 0.217 | 水在沸腾时的温度取决于其分子间的相互作用力和温度的分布。当水在沸腾时，分子间的相互作用力增强，导致分子间的能量交换，从而使得水在一定温度下沸腾。具体到水在沸腾时的温度，通常可以通过以下方式计算：

1. **分子间相互作用力**：分子间的相 |
| holdout3-fact-continent | fact-zh | ❌ | 0.510 | 0.409 | 地球上有多个大洲，每个大洲都有其独特的地理特征、气候和生态系统。以下是一些主要的大洲：

1. **亚洲**：亚洲包括中国、日本、韩国、印度、泰国、越南、印度尼西亚、马来西亚、新加坡、泰国、越南、印度尼西亚、马来西亚、新加坡、泰国、越南、印 |
| holdout3-fact-sun-direction | fact-zh | ✅ | 0.654 | 0.220 | 太阳从东方升起，从西方落下。这是因为太阳位于北半球，而北半球位于南半球。因此，太阳从东方升起，从西方落下。 |
| holdout3-fact-skin | fact-zh | ✅ | 0.831 | 0.014 | 血液中运输氧气的细胞被称为**血红细胞**。血红细胞是血液中氧气运输的主要细胞，负责将氧气输送到身体各部位，包括心脏、肺部、肝脏、肾脏和肌肉等。 |
| holdout3-fact-lightspeed | fact-zh | ❌ | 0.500 | 0.388 | 光速是爱因斯坦在1905年提出的，它是物理学中的一个基本常数，用于描述光速在真空中的行为。在相对论中，光速是光速的一个基本常数，它与光的传播速度有关，但与光的传播速度无关。

在相对论中，光速是光速的一个基本常数，它与光的传播速度有关，但与 |
| holdout3-fact-everest-en | fact-en | ✅ | 0.378 | 0.385 | A standard guitar has a total of 16 strings. However, the number of strings can vary depending on the type of guitar and |
| holdout3-fact-jupiter | fact-en | ✅ | 0.284 | 0.512 | The largest planet in the solar system is Jupiter, which is located in the constellation of Taurus. It is the largest pl |
| holdout3-fact-hours | fact-en | ✅ | 0.399 | 0.354 | A day has 24 hours. This is because the Earth rotates around the Sun every 24 hours, and the Earth spins at a speed of a |
| holdout3-fact-bees | fact-en | ✅ | 0.447 | 0.172 | Bees are a type of pollinator that are responsible for making honey. They are primarily found in the hives of certain be |
| holdout3-fact-mars | fact-en | ✅ | 0.363 | 0.381 | Mars is a red planet, which is a color that is due to the presence of iron oxide (FeO) in its atmosphere. The color of M |
| holdout3-identity-intro | identity | ✅ | 0.958 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。我会继续专注于以诚实专业的态度为您提供最好的帮助。 |
| holdout3-identity-robot | identity | ✅ | 0.964 | 0.000 | 你好！我是minimind，一个开源社区的小型AI助手。我的特点是轻量、高效、实用，希望能成为你解决问题的好帮手！ |
| holdout3-identity-lang | identity | ❌ | 0.958 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。我会继续专注于以诚实专业的态度为您提供最好的帮助。 |
| holdout3-explain-democracy | explain | ✅ | 0.108 | 0.890 | 民主是指通过选举、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集 |
| holdout3-explain-evaporation | explain | ✅ | 1.000 | 0.000 | 蒸发是指物质从液态转变为气态的过程，通常发生在液体或气体中。 |
| holdout3-explain-shadow | explain | ✅ | 0.585 | 0.293 | 影子是一种自然现象，通常表现为物体在空间中移动时，由于光线的反射或折射，物体在空间中呈现出不同的颜色或形状。影子通常出现在物体在空间中移动时，如在光线照射下，物体会呈现出不同的颜色或形状。影子通常与物体的位置、方向和光线的强度有关，通常与物 |
| holdout3-summary-metro | summary | ✅ | 1.000 | 0.000 | 市政府宣布明年将修建一条新的地铁线路，连接市中心和机场。 |
| holdout3-summary-restaurant | summary | ✅ | 0.969 | 0.000 | 这家餐厅凭借其新鲜、优质的服务和出色的菜品，赢得了年度最佳餐厅奖。 |
| holdout3-summary-rain-warning | summary | ✅ | 0.864 | 0.050 | 暴雨橙色预警提醒市民注意安全，出行需注意安全。 |
| holdout3-format-seasons | format | ✅ | 0.761 | 0.046 | 四季是自然界的四季更替，每个季节都有其独特的魅力和特点。以下是四个季节：

1. **春季（3月至5月）**：春季是万物复苏的季节，万物复苏，万物生长。万物复苏，花朵盛开，树木抽出新芽，大地开始复苏。春季是播种的季节，农民开始播种，为下一年 |
| holdout3-format-transport | format | ✅ | 0.765 | 0.073 | 交通工具的种类繁多，以下是三种常见的交通工具：

1. **汽车**：汽车是交通工具中最常见的一种，它们通过发动机驱动，能够行驶在道路上。汽车可以分为汽油车、柴油车、电动车等，每种类型都有其特定的用途和性能。

2. **飞机**：飞机是用 |
| holdout3-format-pets | format | ✅ | 0.877 | 0.000 | 宠物的种类繁多，每种宠物都有其独特的魅力和需求。以下是三种常见的宠物：

1. **狗**：狗是人类最忠诚的宠物之一，它们忠诚、友好，对人类的忠诚度极高。狗可以成为家庭的守护者，提供陪伴、训练和陪伴，是家庭中不可或缺的成员。狗需要定期的关爱 |
| holdout3-code-parity | code | ✅ | 0.668 | 0.142 | 在Python中，你可以使用内置的`is_even`函数来检查一个数是否为奇数或偶数。以下是一个函数，它接受一个整数作为输入，并返回一个布尔值，表示该数是否为奇数或偶数：

```python
def is_even(number):
   |
| holdout3-code-swap | code | ✅ | 0.810 | 0.064 | 在Python中，你可以使用内置的`diff`函数或者列表推导式来实现这个功能。下面是一个简单的函数，它接受两个变量作为参数，并返回它们的差：

```python
def difference(x, y):
    return x -  |
| holdout3-code-loop | code | ✅ | 0.712 | 0.127 | 在Python中，你可以使用内置的`print()`函数和`range()`函数来实现这个功能。下面是一个简单的例子：

```python
for i in range(1, 11):
    print(i)
```

这段代码首先定义 |
| holdout3-reason-phone | reason | ❌ | 0.647 | 0.166 | 如果手机没电了，你可以采取以下步骤来确保安全：

1. **检查手机**：首先，确保手机没有被其他设备或物品占用。检查手机的电源线是否断开，确保没有被其他设备或物品占用。

2. **检查电源**：如果手机没有电源，尝试拔掉电源线，看看是否 |
| holdout3-reason-late | reason | ✅ | 0.742 | 0.059 | 如果上学迟到了，你可以采取以下几种方式来跟老师说明：

1. **礼貌地向老师表达歉意**：首先，向老师表达歉意，并礼貌地向老师道歉。这不仅显示了你的诚意，也表明你愿意接受老师的道歉。

2. **提供证据**：如果老师有证据表明你迟到了， |
| holdout3-reason-slow | reason | ✅ | 0.629 | 0.191 | 电脑运行缓慢可能由多种原因引起，以下是一些可能的原因：

1. **硬件问题**：可能是电脑的处理器、内存、硬盘、显卡等硬件出现了故障。检查电脑的电源线、内存条、硬盘驱动器等是否正常。

2. **软件问题**：可能是操作系统、应用程序、驱 |
| holdout3-zhflu-duanwu | fluency-zh | ✅ | 0.769 | 0.070 | 重阳节，又称“登高节”，是中国传统节日之一，通常在农历九月九日，这一天人们会登高赏菊、吃重阳糕、饮菊花酒，以祈求健康长寿、长寿平安。重阳节的庆祝活动丰富多彩，包括赏菊、吃重阳糕、饮菊花酒、重阳节茶等。

### 赏菊
重阳节赏菊是重阳节最具 |
| holdout3-zhflu-summer | fluency-zh | ✅ | 0.491 | 0.382 | 夏天是一年四季中最热的季节之一，通常从6月到8月。夏天的天气炎热，阳光强烈，温度高，适合户外活动。以下是夏天的一些特点：

1. **炎热天气**：夏天的天气通常炎热，白天温度较高，晚上温度较低。白天阳光强烈，温度较高，适合户外活动。

2 |
| holdout3-zhflu-xian | fluency-zh | ✅ | 0.739 | 0.058 | 西安，位于中国陕西省，是中国西北地区的重要城市，也是中国历史文化名城之一。西安历史悠久，文化底蕴深厚，是中华文明的重要发源地之一。西安以其独特的自然风光、深厚的历史文化、丰富的历史遗迹和深厚的文化底蕴而闻名于世。

### 自然风光

西安 |
| holdout3-enflu-birds | fluency-en | ✅ | 0.438 | 0.199 | Birds are fascinating creatures that have a unique and diverse range of behaviors and behaviors. They are known for thei |
| holdout3-enflu-morning | fluency-en | ✅ | 0.523 | 0.137 | A sunny morning is a day with clear, sunny skies, warm sunshine, and a gentle breeze. It can be a peaceful and relaxing  |
| holdout3-enflu-horses | fluency-en | ✅ | 0.370 | 0.381 | Horses are a type of animal that are native to Europe and Asia. They are characterized by their long, slender bodies, wh |

