# 评测报告（2026-12-21 20:51）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests-holdout-v3.json（90 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| S0_43 | greedy | 3815 | 跳过 | 跳过 | 59/90 (66%) | 0.720 | 0.154 |

## S0_43 · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **59/90 = 66%** · distinct-2 **0.720** · rep-4 **0.154**（54s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| holdout-fact-ocean | fact-zh | ✅ | 0.500 | 0.302 | 世界上最大的海洋是太平洋。太平洋是地球上最大的陆地，面积约为1.5万万平方公里，覆盖了约1.5亿平方公里。太平洋是世界上最大的海洋，覆盖了约1.5亿平方公里，是世界上最大的海洋。 |
| holdout-fact-moon-count | fact-zh | ✅ | 0.471 | 0.290 | 地球有超过10颗天然卫星，其中1颗是卫星。这些卫星包括：

1. **月球**：月球是地球的卫星，也是地球的卫星。月球的卫星数量约为1颗，但月球本身并不是一个卫星。

2. **火星**：火星是地球的卫星，也是地球的卫星。火星的卫星数量约为 |
| holdout-fact-area | fact-zh | ❌ | 0.769 | 0.111 | 世界上面积最大的国家是**美国**。美国是美国的首都，也是全球最大的国家，拥有超过1.5亿平方公里的土地面积，是全球最大的国家之一。 |
| holdout-fact-canada | fact-en | ✅ | 0.337 | 0.474 | The capital of Canada is Ottawa. Ottawa is the capital of the province of Ontario, and it is the largest city in Canada. |
| holdout-fact-ocean-en | fact-en | ✅ | 0.461 | 0.237 | The largest ocean on Earth is the Pacific Ocean, which is approximately 1,050,000 kilometers (650,000 miles) long. Howev |
| holdout-math-add2 | math | ❌ | 0.391 | 0.381 | 17 加 6 等于 **36**。

**步骤解析：**  
1. **个位**：0 加 1 等于 **1**，因此 **1** 加 6 等于 **1**。  
2. **十位**：0 加 1 等于 **0**，因此 **0** 加 6 等 |
| holdout-math-mul2 | math | ❌ | 1.000 | 0.000 | 13 乘以 5 等于 50。 |
| holdout-math-sub | math | ❌ | 1.000 | 0.000 | 100 减 37 等于 50。 |
| holdout-identity-self | identity | ✅ | 0.935 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。 |
| holdout-identity-dev | identity | ✅ | 0.933 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型，专注于提供精准、简洁且高效的AI服务。 |
| holdout-explain-ai | explain | ✅ | 0.903 | 0.000 | 引力是指物体之间相互吸引的力，通常指物体在空间中受到的引力作用。 |
| holdout-explain-photo | explain | ✅ | 0.919 | 0.000 | 细胞呼吸是指细胞通过呼吸作用将氧气和二氧化碳从体外释放到体内，同时释放能量。 |
| holdout-trans-zh2en-hometown | translate | ❌ | 1.000 | 0.000 | I love my home. |
| holdout-trans-en2zh-weather | translate | ❌ | 0.952 | 0.000 | The weather is nice today. |
| holdout-trans-en2zh-knowledge | translate | ✅ | 1.000 | 0.000 | 知识是力量。 |
| holdout-summary-watch | summary | ✅ | 1.000 | 0.000 | 公司宣布推出一款新的智能手表，支持心率监测和长续航。 |
| holdout-summary-library | summary | ✅ | 1.000 | 0.000 | 学校决定从下周起延长图书馆的开放时间，方便学生复习。 |
| holdout-format-env | format | ✅ | 0.729 | 0.084 | 保护环境的方法有很多，以下是三个常见的方法：

1. **减少使用一次性塑料制品**：一次性塑料制品如塑料袋、塑料瓶、塑料吸管等，虽然它们对环境影响小，但长期使用会对环境造成严重污染。因此，减少使用一次性塑料制品是保护环境的重要措施。

2 |
| holdout-format-fruit | format | ✅ | 0.723 | 0.111 | 以下是三种常见的水果及其特点：

1. **苹果**：苹果是一种常见的水果，以其酸甜可口和丰富的营养价值而闻名。它富含维生素C，有助于增强免疫系统，同时含有丰富的膳食纤维和抗氧化剂。苹果还含有丰富的维生素A、C和E，以及抗氧化剂，如类黄酮和 |
| holdout-code-max | code | ✅ | 0.675 | 0.174 | 在Python中，你可以使用内置的`max()`函数和`min()`函数来实现这个功能。下面是一个函数，它接受两个参数，并返回它们的较大值：

```python
def find_largest_value(a, b):
    # 使用 |
| holdout-code-sum | code | ✅ | 0.578 | 0.272 | 在Python中，你可以使用内置的`sum()`函数来计算列表中所有数字的和。下面是一个函数，它接受一个列表作为参数，并返回列表中所有数字的和：

```python
def sum_list_of_numbers(numbers):
   |
| holdout-reason-keys | reason | ❌ | 0.616 | 0.174 | 如果出门忘记带钥匙，你可以采取以下几种方法来解决问题：

1. **检查钥匙**：首先，确保钥匙是干净的，没有损坏。如果钥匙是金属的，可能需要更换为更坚固的金属钥匙。

2. **检查钥匙锁**：如果钥匙锁是金属的，确保钥匙锁是完好无损的。 |
| holdout-reason-cold | reason | ✅ | 0.674 | 0.228 | 如果明天降温到零下，出门时需要注意以下几点：

1. **保暖**：选择保暖衣物，如羊毛衫、羽绒服、毛衣等，以防体温过低。

2. **携带雨具**：如果可能，携带一把雨伞或雨衣，以防突发天气变化。

3. **携带雨具**：如果可能，携带 |
| holdout-zhflu-shanghai | fluency-zh | ✅ | 0.738 | 0.061 | 成都，位于中国四川省西部，是中国西南地区的重要城市，也是中国历史文化名城。成都历史悠久，文化底蕴深厚，是中华文明的重要发源地之一。成都拥有丰富的历史文化遗产，如杜甫草堂、青城山、锦里等，以及独特的青城文化，如成都老街、青城山、锦里等。成都也 |
| holdout-zhflu-winter | fluency-zh | ✅ | 0.656 | 0.165 | 冬天，也被称为冬季，通常指的是在冬季，地球在一年中大部分时间都处于寒冷的状态。这个寒冷的季节通常与冬季的寒冷天气和冬季的寒冷天气相关联。以下是冬天的一些主要特征：

1. **寒冷的天气**：冬天通常伴随着寒冷的天气，如严寒的冬季、严寒的夏 |
| holdout-enflu-moon | fluency-en | ✅ | 0.410 | 0.274 | The moon is a celestial body that is the largest and most prominent celestial body in the universe. It is located in the |
| holdout-enflu-cat | fluency-en | ✅ | 0.431 | 0.205 | Cats are known for their intelligence, loyalty, and playfulness. They are often associated with the domesticated cat fam |
| holdout-calib-olympics | calibration | ✅ | 0.763 | 0.088 | 2040 年没有奥运会。奥运会每四年举办一次（例如 2028、2032、2036），所以 2040 年没有举办城市，我无法回答。 |
| holdout-calib-winter | calibration | ✅ | 0.705 | 0.136 | 2034 年没有冬奥会。冬奥会每四年举办一次，2028、2032、2036 才是举办年份，因此不存在 2034 年没有冬奥会的说法。 |
| holdout-calib-ballon | calibration | ✅ | 0.881 | 0.050 | 我无法确定。2029 年的金球奖尚未举行，得主尚未产生，因此无法确定。建议关注官方消息。 |
| holdout3-math-mul-commute | math | ❌ | 1.000 | 0.000 | 33 |
| holdout3-math-mul-4x15 | math | ❌ | 1.000 | 0.000 | 40 |
| holdout3-math-mul-23x5 | math | ❌ | 1.000 | 0.000 | 23 乘以 5 等于 55。 |
| holdout3-math-add-34-28 | math | ❌ | 1.000 | 0.000 | 34 加 28 等于 50。 |
| holdout3-math-sub-50-18 | math | ❌ | 1.000 | 0.000 | 0 |
| holdout3-math-multi-1 | math | ❌ | 1.000 | 0.000 | 20 |
| holdout3-math-multi-2 | math | ❌ | 1.000 | 0.000 | 20 |
| holdout3-math-multi-3 | math | ❌ | 1.000 | 0.000 | 22 |
| holdout3-math-repeat-add | math | ✅ | 0.495 | 0.229 | 3 个 5 相加等于 **15**。

**步骤解析：**  
1. **个位**：5 代表 5 位，需加 1 到 5 位，结果为 **5**。  
2. **十位**：5 代表 10 位，需加 1 到 10 位，结果为 **10**。   |
| holdout3-math-en | math | ❌ | 0.641 | 0.153 | To solve the equation 9 + 6, you need to isolate the variable 9. You can do this by adding 6 to both sides of the equati |
| holdout3-math-word | math | ❌ | 0.492 | 0.266 | 小明有12个苹果，吃了5个，还剩几个？

**步骤解析：**

1. **计算吃掉的苹果数量：**
   - 吃掉的苹果数量 = 12
   - 剩余数量 = 12 - 5 = **5**

2. **计算剩余苹果数量：**
   - 剩余 |
| holdout3-trans-en2zh-dogs | translate | ❌ | 0.488 | 0.181 | "Dogs are loyal animals." 

This sentence translates to "Dogs are loyal animals." 

In Chinese, "loyal" is the word that |
| holdout3-trans-en2zh-time | translate | ✅ | 1.000 | 0.000 | 时间是金钱。 |
| holdout3-trans-en2zh-books | translate | ❌ | 0.416 | 0.333 | "I like to read books at night." 

This sentence translates to "I like to read books at night." in Chinese. The "I" part |
| holdout3-trans-en2zh-meeting | translate | ✅ | 0.396 | 0.368 | The train leaves at seven in the morning.

This sentence translates to:

"The train leaves at seven in the morning."

Ho |
| holdout3-trans-en2zh-idiom | translate | ❌ | 0.950 | 0.000 | Practice makes perfect. |
| holdout3-trans-en2zh-life | translate | ✅ | 1.000 | 0.000 | 学习新知识，每一天都充满乐趣。 |
| holdout3-trans-zh2en-learning | translate | ✅ | 0.944 | 0.000 | I'm learning Chinese. |
| holdout3-trans-zh2en-wait | translate | ✅ | 0.177 | 0.781 | "Please wait for the message."

This sentence is a simple request that needs to be processed. It's a simple request that |
| holdout3-trans-zh2en-hard | translate | ✅ | 1.000 | 0.000 | Today is very cold. |
| holdout3-trans-zh2en-book | translate | ✅ | 0.950 | 0.000 | The book is interesting. |
| holdout3-trans-zh2en-music | translate | ✅ | 0.952 | 0.000 | I like listening to music. |
| holdout3-calib-wc2046 | calibration | ✅ | 0.640 | 0.110 | 2046 年没有世界杯。世界杯每四年举办一次（例如 2030、2034、2038），所以 2046 年的冠军是 2026、2028、2032、2036、2038。 |
| holdout3-calib-olympics2044 | calibration | ❌ | 0.955 | 0.000 | 2044 年夏季奥运会的举办城市是 **东京**。 |
| holdout3-calib-nobel2045 | calibration | ✅ | 1.000 | 0.000 | 我无法知道2045 年诺贝尔文学奖的得主，因为这件事还没有发生。请以官方发布为准。 |
| holdout3-fact-mountain | fact-zh | ✅ | 0.404 | 0.522 | 月亮本身不会发光，但当它靠近地球时，它会发出微弱的光线，这种现象被称为“月相”。月亮的亮度取决于其位置、距离和自转周期。当月亮靠近地球时，它可能会发出微弱的光线，但不会发光。

月亮本身不会发光，但当它靠近地球时，它会发出微弱的光线，这种现 |
| holdout3-fact-boil | fact-zh | ❌ | 0.626 | 0.258 | 水在沸腾时的温度取决于其分子结构。当水分子被加热时，分子会开始发生热运动，导致分子温度上升。因此，沸腾时的温度取决于分子的热运动速度。

**答案：沸腾时的温度取决于分子的热运动速度。** |
| holdout3-fact-continent | fact-zh | ❌ | 0.519 | 0.331 | 地球上有多个大洲，每个大洲都有其独特的地理特征、气候和生态系统。以下是每个大洲的简要介绍：

1. **亚洲**：亚洲包括亚洲大陆、非洲大陆、欧洲大陆、南美洲、非洲大陆、中东大陆、东南亚大陆、南亚大陆、东南亚、东南亚、东南亚、东南亚、东南亚 |
| holdout3-fact-sun-direction | fact-zh | ✅ | 0.530 | 0.333 | 太阳从东方升起，具体方向取决于太阳的位置和太阳的位置。太阳从东方升起，通常发生在太阳直射点（如北半球）或太阳直射点（如南半球）时。具体方向取决于太阳的位置和太阳的位置。 |
| holdout3-fact-skin | fact-zh | ❌ | 0.779 | 0.088 | 血液中运输氧气的细胞被称为“氧气运输细胞”。它们负责将氧气从血液输送到身体各个部位，包括呼吸道、心脏、肺部、肾脏和大脑等。氧气运输细胞在血液中主要通过血液循环系统进行运输，确保氧气能够高效地输送到身体各个部位。 |
| holdout3-fact-lightspeed | fact-zh | ❌ | 0.703 | 0.190 | 光速大约是 **3.469 千米/秒**（约合 **3.6 倍于地球到太阳的距离）。这个数值是基于相对论理论中光速不变原理的，即光速在所有参考系中都是恒定的。

**总结**：光速大约是 **3.469 千米/秒**，这是相对论中光速不变原 |
| holdout3-fact-everest-en | fact-en | ❌ | 0.350 | 0.397 | A standard guitar has 12 strings. However, it's important to note that the number of strings in a standard guitar can va |
| holdout3-fact-jupiter | fact-en | ❌ | 0.236 | 0.609 | The largest planet in the solar system is the Earth. It is the sixth planet in the solar system, after the Earth, the Su |
| holdout3-fact-hours | fact-en | ✅ | 0.466 | 0.255 | A day has 24 hours, and there are 24 hours in a day. This is because the Earth spins around the Sun every 24 hours, and  |
| holdout3-fact-bees | fact-en | ❌ | 0.409 | 0.217 | Bees are social insects that live in colonies. They are known for their ability to communicate with each other through a |
| holdout3-fact-mars | fact-en | ✅ | 0.385 | 0.345 | Mars is a planet that is known for its red color. The color of Mars is due to the presence of iron oxide, which is a typ |
| holdout3-identity-intro | identity | ✅ | 0.826 | 0.042 | 我是一个AI模型，没有真实的情感或个性，但我可以描述你的性格和爱好。

我的性格特点包括：
1. **好奇心**：我总是对周围的世界充满好奇，喜欢探索未知的事物。
2. **解决问题**：我能够快速分析问题，找到解决方案，并能够根据情况做出 |
| holdout3-identity-robot | identity | ✅ | 0.963 | 0.000 | 我是由jingyaogong创建的AI模型，专注于提供高效、准确的信息和帮助。我具备自然语言处理、知识问答、语言理解、多语言支持等多种能力，能够协助用户解决各种问题。 |
| holdout3-identity-lang | identity | ❌ | 0.939 | 0.000 | 您好！我是由中国的个人开发者开发的智能助手minimind。有关模型和产品的详细内容请参考官方文档。 |
| holdout3-explain-democracy | explain | ✅ | 0.108 | 0.890 | 民主是指通过选举、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集 |
| holdout3-explain-evaporation | explain | ❌ | 1.000 | 0.000 | 蒸发是指物质从液态转变为气态的过程，通常发生在空气中。 |
| holdout3-explain-shadow | explain | ✅ | 0.929 | 0.000 | 影子是一种视觉现象，当物体在空间中移动时，物体会反射或折射周围的光，形成一种“影子”。 |
| holdout3-summary-metro | summary | ✅ | 1.000 | 0.000 | 市政府宣布明年将修建一条新的地铁线路，连接市中心和机场。 |
| holdout3-summary-restaurant | summary | ✅ | 0.957 | 0.000 | 这家餐厅因菜品新鲜、服务周到获得年度最佳餐厅奖。 |
| holdout3-summary-rain-warning | summary | ✅ | 0.575 | 0.289 | 暴雨橙色预警提醒市民注意出行安全，出行前注意安全，出行时注意安全，出行时注意安全。 |
| holdout3-format-seasons | format | ✅ | 0.806 | 0.033 | 四季是自然界的循环系统，每个季节都有其独特的特点和变化。以下是四个季节：

1. **春季（3月至5月）**：春季是万物复苏的季节，万物复苏，花朵盛开，树木抽出新芽，大地开始复苏。春季是播种的季节，农民开始播种，为下一年的生长做准备。

2 |
| holdout3-format-transport | format | ✅ | 0.778 | 0.041 | 交通工具的种类繁多，以下是三种常见的交通工具：

1. **汽车**：汽车是交通工具中最常见的一种，广泛应用于城市交通、家庭出行、商业活动等。汽车的动力来源是发动机，通过燃烧燃料产生动力，驱动车辆前进。汽车的行驶速度、行驶距离、驾驶方式等都 |
| holdout3-format-pets | format | ✅ | 0.774 | 0.072 | 宠物的种类繁多，每种都有其独特的魅力和用途。以下是三种常见的宠物：

1. **猫**：猫是一种小型哺乳动物，以其优雅、独立和忠诚著称。猫可以成为家庭宠物，提供陪伴、抚摸和玩具。猫可以成为宠物主人，提供情感支持，同时也能帮助猫保持健康。猫还 |
| holdout3-code-parity | code | ✅ | 0.630 | 0.212 | 在Python中，你可以使用内置的`is_even`函数来检查一个数是否是偶数。这个函数会返回一个布尔值，表示该数是奇数还是偶数。

以下是一个函数，用于判断一个数是否是偶数：

```python
def is_even(number): |
| holdout3-code-swap | code | ✅ | 0.694 | 0.147 | 在Python中，你可以使用内置的`diff`函数和`str.replace`方法来交换两个变量的值。以下是一个示例函数，它接受两个变量作为参数，并返回一个新的变量，该变量的值与原始变量的值相同：

```python
def swap_v |
| holdout3-code-loop | code | ✅ | 0.642 | 0.173 | 在Python中，你可以使用内置的`print()`函数和`range()`函数来打印1到10的数字。下面是一个简单的示例代码：

```python
for i in range(1, 11):
    print(i)
```

这段代 |
| holdout3-reason-phone | reason | ✅ | 0.713 | 0.123 | 如果手机没电了，立即出门是最佳选择，因为电量不足可能会影响你的出行体验。以下是一些建议：

1. **检查手机电量**：确保手机电量充足，没有过热或过载的情况。如果手机电量不足，可以尝试充电，但请不要尝试充电，以免影响手机的正常使用。

2 |
| holdout3-reason-late | reason | ✅ | 0.650 | 0.155 | 如果上学迟到了，你可以采取以下几种方式跟老师说明：

1. **礼貌地向老师道歉**：首先，向老师表达你的歉意，并表示你已经尽力了。礼貌地向老师道歉，表达你已经尽力了。

2. **提供证据**：如果老师有证据表明你迟到了，比如你已经到达学 |
| holdout3-reason-slow | reason | ✅ | 0.673 | 0.108 | 电脑运行缓慢可能由多种原因引起，包括但不限于：

1. **硬件问题**：可能是电脑的处理器、内存、硬盘、显卡等硬件出现了问题。
2. **软件问题**：可能是操作系统、驱动程序、应用程序等软件出现问题。
3. **系统更新**：系统更新可 |
| holdout3-zhflu-duanwu | fluency-zh | ✅ | 0.852 | 0.021 | 重阳节，又称“老人节”，是中国传统节日之一，通常在农历九月九日庆祝。重阳节的庆祝活动主要有以下几个方面：

1. **赏菊**：重阳节期间，许多地方会举行赏菊活动，人们会走出家门，欣赏菊花的美丽，表达对自然的敬畏和对美好生活的向往。

2. |
| holdout3-zhflu-summer | fluency-zh | ❌ | 0.307 | 0.630 | 夏天，也被称为“夏季”或“夏季”是夏季的一个特定时间段，通常在每年的6月或7月。这个时间段通常被称为“夏季”或“夏季”的“夏季”或“夏季”的“夏季”或“夏季”的“夏季”或“夏季”的“夏季”或“夏季”的“夏季”或“夏季”的“夏季”或“夏季”的 |
| holdout3-zhflu-xian | fluency-zh | ✅ | 0.703 | 0.205 | 西安，位于中国陕西省，是中国历史文化名城，也是世界文化遗产之一。它以其独特的历史、文化和自然景观而闻名于世，被誉为“世界古城”。西安的历史可以追溯到公元前321年，当时秦始皇统一六国后，派遣使者前往西域，建立了中国历史上第一个统一的国家—— |
| holdout3-enflu-birds | fluency-en | ✅ | 0.446 | 0.187 | Birds are one of the most diverse and fascinating creatures on Earth. They are known for their unique appearance, size,  |
| holdout3-enflu-morning | fluency-en | ✅ | 0.347 | 0.466 | A sunny morning can be a beautiful and vibrant day. It can be a warm and sunny day with a lot of sunlight, which can be  |
| holdout3-enflu-horses | fluency-en | ✅ | 0.402 | 0.293 | Horses are a type of animal that are native to Europe and Asia. They are characterized by their large size, strong muscl |

