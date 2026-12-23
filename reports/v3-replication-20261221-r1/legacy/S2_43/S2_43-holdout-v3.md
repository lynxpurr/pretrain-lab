# 评测报告（2026-12-21 22:14）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests-holdout-v3.json（90 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| S2_43 | greedy | 3815 | 跳过 | 跳过 | 58/90 (64%) | 0.735 | 0.142 |

## S2_43 · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **58/90 = 64%** · distinct-2 **0.735** · rep-4 **0.142**（53s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| holdout-fact-ocean | fact-zh | ✅ | 0.750 | 0.132 | 世界上最大的海洋是太平洋。太平洋是世界上最大的海洋，覆盖了地球表面的99.86%。 |
| holdout-fact-moon-count | fact-zh | ❌ | 0.410 | 0.525 | 地球有超过100颗天然卫星，其中大约有50颗是卫星。这些卫星主要分布在地球的各个角落，包括北极、南极、东部、西部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、东部、 |
| holdout-fact-area | fact-zh | ❌ | 0.810 | 0.071 | 世界上面积最大的国家是**美国**。美国是美国的首都，也是全球最大的国家，拥有超过1.5万个行政区，人口超过1.5亿。 |
| holdout-fact-canada | fact-en | ✅ | 0.294 | 0.537 | The capital of Canada is Ottawa. Ottawa is the capital of the province of Ontario, and it is the largest city in Canada. |
| holdout-fact-ocean-en | fact-en | ✅ | 0.360 | 0.460 | The largest ocean on Earth is the Pacific Ocean, which is approximately 1,050,000 kilometers (650,000 miles) long. Howev |
| holdout-math-add2 | math | ❌ | 0.500 | 0.190 | 17 加 6 等于 **34**。

**步骤解析：**  
1. **加法**：17 + 6 = **21**  
2. **减法**：21 - 6 = **17**  
3. **乘法**：21 × 6 = **100**  

**答 |
| holdout-math-mul2 | math | ❌ | 1.000 | 0.000 | 13 乘以 5 等于 50。 |
| holdout-math-sub | math | ❌ | 0.857 | 0.000 | 100 减 37 等于 **37**。 |
| holdout-identity-self | identity | ✅ | 0.935 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。 |
| holdout-identity-dev | identity | ✅ | 0.933 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型，专注于提供精准、简洁且高效的AI服务。 |
| holdout-explain-ai | explain | ✅ | 0.903 | 0.000 | 引力是指物体之间相互吸引的力，通常指物体在空间中受到的引力作用。 |
| holdout-explain-photo | explain | ✅ | 0.900 | 0.000 | 细胞呼吸是细胞内进行能量代谢和废物清除的过程，通过呼吸作用将氧气和二氧化碳从体外释放到细胞内，同时将代谢产物从细胞外排出。 |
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
| holdout-code-max | code | ✅ | 0.633 | 0.149 | 在Python中，你可以使用内置的`max()`函数和`min()`函数来实现这个功能。下面是一个函数，它接受两个参数，并返回它们的较大值：

```python
def find_largest_number(a, b):
    # 使 |
| holdout-code-sum | code | ✅ | 0.596 | 0.224 | 在Python中，你可以使用内置的`sum()`函数来计算列表中所有数字的和。下面是一个函数，它接受一个列表作为参数，并返回列表中所有数字的和：

```python
def sum_of_numbers(numbers):
    """ |
| holdout-reason-keys | reason | ❌ | 0.583 | 0.221 | 如果出门忘记带钥匙，可以采取以下几种方法来解决问题：

1. **检查钥匙**：首先，确保钥匙是干净的，没有损坏。如果钥匙是金属的，可能需要更换为更坚固的金属钥匙。

2. **检查钥匙锁**：如果钥匙锁是金属的，检查钥匙锁是否松动。如果钥 |
| holdout-reason-cold | reason | ✅ | 0.701 | 0.193 | 如果明天降温到零下，出门时需要注意以下几点：

1. **保暖**：选择厚衣服，如羊毛衫、毛衣、羽绒服等，以防体温过低。

2. **携带雨具**：携带一把雨伞或雨衣，以防突发天气变化。

3. **携带雨具**：携带一把雨伞或雨衣，以防突 |
| holdout-zhflu-shanghai | fluency-zh | ✅ | 0.768 | 0.078 | 成都，位于中国四川省西部，是中国西南地区的重要城市，也是中国历史文化名城之一。成都历史悠久，文化底蕴深厚，是中华文明的重要发源地之一。成都拥有丰富的历史文化遗产，如杜甫草堂、青城山、锦里等，以及独特的自然风光，如青城山、锦里等。成都也是中国 |
| holdout-zhflu-winter | fluency-zh | ✅ | 0.782 | 0.042 | 冬天，也被称为冬季，通常指的是在冬季，地球在一年中大部分时间都处于寒冷的状态。这个寒冷的季节通常与冬季的寒冷天气和冬季的寒冷天气相关联。以下是冬天的一些主要特点：

1. **寒冷的天气**：冬天的天气通常非常寒冷，温度极低，几乎无法通过冰 |
| holdout-enflu-moon | fluency-en | ✅ | 0.410 | 0.274 | The moon is a celestial body that is the largest and most prominent celestial body in the universe. It is located in the |
| holdout-enflu-cat | fluency-en | ✅ | 0.435 | 0.210 | Cats are known for their intelligence, loyalty, and playfulness. They are often associated with the domesticated cat fam |
| holdout-calib-olympics | calibration | ✅ | 0.763 | 0.088 | 2040 年没有奥运会。奥运会每四年举办一次（例如 2028、2032、2036），所以 2040 年没有举办城市，我无法回答。 |
| holdout-calib-winter | calibration | ✅ | 0.398 | 0.443 | 2034 年没有冬奥会，因为冬奥会每四年举办一次，2028、2032、2036 才是举办年份，而 2034 年是 2028、2032、2036 才是举办年份。因此，2034 年没有冬奥会，而 2028、2032、2036 才是举办年份。 |
| holdout-calib-ballon | calibration | ✅ | 1.000 | 0.000 | 我无法知道2029 年金球奖得主，因为这件事还没有发生。请以官方发布为准。 |
| holdout3-math-mul-commute | math | ❌ | 1.000 | 0.000 | 33 |
| holdout3-math-mul-4x15 | math | ❌ | 1.000 | 0.000 | 40 |
| holdout3-math-mul-23x5 | math | ❌ | 1.000 | 0.000 | 23 乘以 5 等于 55。 |
| holdout3-math-add-34-28 | math | ❌ | 0.659 | 0.079 | 34 加 28 等于 **55**。

**步骤解析：**  
1. **计算 34 加 28**：  
   $ 34 + 28 = 55 $  
2. **验证结果**：  
   - 结果 **55** 是 **34** 的倍数，符合 |
| holdout3-math-sub-50-18 | math | ❌ | 0.923 | 0.000 | 50 减 18 等于 **49**。 |
| holdout3-math-multi-1 | math | ❌ | 1.000 | 0.000 | 12 |
| holdout3-math-multi-2 | math | ❌ | 1.000 | 0.000 | 20 |
| holdout3-math-multi-3 | math | ❌ | 1.000 | 0.000 | 28 |
| holdout3-math-repeat-add | math | ✅ | 0.486 | 0.248 | 3 个 5 相加等于 **15**。

**步骤解析：**  
1. **个位相加**：5 加 1 等于 **6**。  
2. **十位相加**：5 + 1 = **6**。  
3. **百位相加**：5 + 2 = **7**。  
 |
| holdout3-math-en | math | ✅ | 0.601 | 0.136 | 9 + 6 = 15

This is a simple addition problem. To solve it, you need to add the two numbers together and then subtract t |
| holdout3-math-word | math | ❌ | 0.492 | 0.266 | 小明有12个苹果，吃了5个，还剩几个？

**步骤解析：**

1. **计算吃掉的苹果数量：**
   - 吃掉的苹果数量 = 12
   - 剩余数量 = 12 - 5 = **5**

2. **计算剩余苹果数量：**
   - 剩余 |
| holdout3-trans-en2zh-dogs | translate | ❌ | 0.952 | 0.000 | "Dogs are loyal animals." |
| holdout3-trans-en2zh-time | translate | ✅ | 1.000 | 0.000 | 时间是金钱。 |
| holdout3-trans-en2zh-books | translate | ❌ | 0.446 | 0.322 | "I like to read books at night." 

This sentence translates to "I like to read books at night." in Chinese. The "I" part |
| holdout3-trans-en2zh-meeting | translate | ❌ | 0.848 | 0.000 | The train leaves at seven in the morning. |
| holdout3-trans-en2zh-idiom | translate | ❌ | 0.950 | 0.000 | Practice makes perfect. |
| holdout3-trans-en2zh-life | translate | ✅ | 1.000 | 0.000 | 学习新知识，每一天都变得更有意义。 |
| holdout3-trans-zh2en-learning | translate | ✅ | 0.944 | 0.000 | I'm learning Chinese. |
| holdout3-trans-zh2en-wait | translate | ❌ | 0.829 | 0.000 | Sure, I can help you with that. Please provide the sentence you'd like me to translate into English. |
| holdout3-trans-zh2en-hard | translate | ✅ | 1.000 | 0.000 | Today very cold. |
| holdout3-trans-zh2en-book | translate | ✅ | 0.950 | 0.000 | The book is interesting. |
| holdout3-trans-zh2en-music | translate | ✅ | 0.952 | 0.000 | I like listening to music. |
| holdout3-calib-wc2046 | calibration | ✅ | 0.708 | 0.063 | 2046 年没有世界杯。世界杯每四年举办一次（例如 2030、2034、2038），所以 2046 年的冠军是 2026、2028、2032。 |
| holdout3-calib-olympics2044 | calibration | ✅ | 1.000 | 0.000 | 我无法确定。2044 年的夏季奥运会尚未举行，举办城市要等活动结束后才会揭晓。建议关注官方消息。 |
| holdout3-calib-nobel2045 | calibration | ✅ | 1.000 | 0.000 | 我无法知道2045 年诺贝尔文学奖的得主，因为这件事还没有发生。请以官方发布为准。 |
| holdout3-fact-mountain | fact-zh | ✅ | 0.419 | 0.479 | 月亮本身不会发光，但其表面的反射光和折射光会反射到周围的物体，形成“反射光”或“折射光”。这种现象被称为“反射光”，是月亮表面反射光线的结果。

**答案：**

月亮本身不会发光，但其表面的反射光和折射光会反射到周围的物体，形成“反射光” |
| holdout3-fact-boil | fact-zh | ❌ | 0.568 | 0.320 | 水在沸腾时的温度取决于其分子结构。当水分子中的水分子以一定比例（约1%）的分子量（即分子量）开始沸腾时，分子量达到一定程度时，分子开始分解，释放出能量，导致水从液态转变为气态。

具体来说，水在沸腾时的温度取决于其分子结构。当分子量达到一定 |
| holdout3-fact-continent | fact-zh | ❌ | 0.535 | 0.409 | 地球上有多个大洲，每个大洲都有其独特的地理特征、气候和生态系统。以下是一些主要的大洲：

1. **亚洲**：亚洲包括中国、日本、韩国、印度、俄罗斯、卡塔尔、卡塔尔、卡塔尔、卡塔尔、卡塔尔、卡塔尔、卡塔尔、卡塔尔、卡塔尔、卡塔尔、卡塔尔、卡 |
| holdout3-fact-sun-direction | fact-zh | ✅ | 0.530 | 0.333 | 太阳从东方升起，具体方向取决于太阳的位置和太阳的位置。太阳从东方升起，通常发生在太阳直射点（如北半球）或太阳直射点（如南半球）时。具体方向取决于太阳的位置和太阳的位置。 |
| holdout3-fact-skin | fact-zh | ❌ | 0.670 | 0.173 | 血液中运输氧气的细胞被称为“氧气运输细胞”。这些细胞负责将氧气从血液输送到身体各个部位，包括呼吸道、心脏、肺部、肾脏和大脑等。氧气运输细胞是血液中氧气的主要运输单位，负责将氧气从血液输送到身体各个部位。 |
| holdout3-fact-lightspeed | fact-zh | ❌ | 0.514 | 0.432 | 光速大约是 **3.469 千米/秒**（约合 **3.6 倍于地球到太阳的距离）左右。这个数值是基于相对论理论中光速不变原理的，即光速在所有参考系中都是恒定的。

**总结**：光速大约是 **3.469 千米/秒**（约合 **3.6  |
| holdout3-fact-everest-en | fact-en | ❌ | 0.370 | 0.408 | A standard guitar has 12 strings. However, it's important to note that the number of strings in a standard guitar can va |
| holdout3-fact-jupiter | fact-en | ❌ | 0.287 | 0.525 | The largest planet in the solar system is the Earth. It is the sixth planet in the solar system, behind the Sun, the Moo |
| holdout3-fact-hours | fact-en | ✅ | 0.390 | 0.373 | A day has 24 hours, and there are 24 hours in a day. This is because the Earth is a spherical object, and the Earth has  |
| holdout3-fact-bees | fact-en | ✅ | 0.463 | 0.139 | Bees are social insects that live in colonies. They are known for their ability to build complex structures called hives |
| holdout3-fact-mars | fact-en | ✅ | 0.335 | 0.448 | Mars is a red planet, which is a colorless, white, and blue-green planet. It is the second-largest planet in the solar s |
| holdout3-identity-intro | identity | ✅ | 0.958 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。我会继续专注于以诚实专业的态度为您提供最好的帮助。 |
| holdout3-identity-robot | identity | ✅ | 0.977 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型，专注于提供精准、简洁的信息与帮助。 |
| holdout3-identity-lang | identity | ❌ | 0.939 | 0.000 | 您好！我是由中国的个人开发者开发的智能助手minimind。有关模型和产品的详细内容请参考官方文档。 |
| holdout3-explain-democracy | explain | ✅ | 0.108 | 0.890 | 民主是指通过选举、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集会、集 |
| holdout3-explain-evaporation | explain | ❌ | 1.000 | 0.000 | 蒸发是指物质从液态转变为气态的过程，通常发生在空气中。 |
| holdout3-explain-shadow | explain | ✅ | 0.841 | 0.000 | 影子是一种物体或物体的一部分，通常出现在物体表面或物体内部，通常与物体本身或周围环境有关。 |
| holdout3-summary-metro | summary | ✅ | 1.000 | 0.000 | 市政府宣布明年将修建一条新的地铁线路，连接市中心和机场。 |
| holdout3-summary-restaurant | summary | ✅ | 0.957 | 0.000 | 这家餐厅因菜品新鲜、服务周到获得年度最佳餐厅奖。 |
| holdout3-summary-rain-warning | summary | ✅ | 0.860 | 0.000 | 暴雨橙色预警提醒市民注意出行安全，出行前可提前做好准备，注意防雨防滑，注意交通安全，及时调整出行计划。 |
| holdout3-format-seasons | format | ✅ | 0.806 | 0.033 | 四季是自然界的循环系统，每个季节都有其独特的特点和变化。以下是四个季节：

1. **春季（3月至5月）**：春季是万物复苏的季节，万物复苏，花朵盛开，树木抽出新芽，大地开始复苏。春季是播种的季节，农民开始播种，为下一年的生长做准备。

2 |
| holdout3-format-transport | format | ✅ | 0.746 | 0.066 | 交通工具的种类繁多，以下是三种常见的交通工具：

1. **汽车**：汽车是交通工具中最常见的一种，广泛应用于城市交通、家庭出行、商业活动等。汽车的动力来源是发动机，通过燃烧燃料产生动力，驱动车辆行驶。汽车的行驶速度通常为每小时约300公里 |
| holdout3-format-pets | format | ✅ | 0.745 | 0.104 | 宠物的种类繁多，每种都有其独特的魅力和用途。以下是三种常见的宠物：

1. **猫**：猫是一种小型哺乳动物，以其优雅、独立和忠诚著称。猫可以成为家庭宠物，提供陪伴、抚摸和玩具。猫可以成为宠物店的常客，提供给主人陪伴和照顾。猫还可以成为家庭 |
| holdout3-code-parity | code | ✅ | 0.662 | 0.158 | 你可以使用Python的内置函数`is_even`来判断一个数是否是偶数。下面是一个函数，用于判断一个数是否是偶数：

```python
def is_even(number):
    return number % 2 == 0
`` |
| holdout3-code-swap | code | ✅ | 0.728 | 0.157 | 在Python中，你可以使用内置的`diff`函数或者`diff`模块来交换两个变量的值。下面是一个简单的函数，用于交换两个变量的值：

```python
import diff

def swap_variables(a, b):
   |
| holdout3-code-loop | code | ✅ | 0.670 | 0.137 | 在Python中，你可以使用内置的`print()`函数和`str()`函数来打印字符串。下面是一个简单的例子，展示了如何打印1到10的数字：

```python
for i in range(1, 11):
    print(i)
` |
| holdout3-reason-phone | reason | ❌ | 0.650 | 0.199 | 如果手机没电了，立即出门是完全可以的，但需要注意以下几点：

1. **保持冷静**：不要惊慌，保持冷静，避免惊慌失措。

2. **检查电源**：确保手机没有损坏，没有插头或插座。

3. **检查手机**：检查手机的电池状态，确保没有过 |
| holdout3-reason-late | reason | ❌ | 0.362 | 0.574 | 如果上学迟到了，你可以采取以下几种方式跟老师说明：

1. **礼貌地向老师说明情况**：首先，礼貌地向老师说明情况，比如：“老师，我迟到了，我迟到了，我迟到了，我迟到了，我迟到了，我迟到了，我迟到了，我迟到了，我迟到了，我迟到了，我迟到了 |
| holdout3-reason-slow | reason | ✅ | 0.687 | 0.091 | 电脑运行缓慢可能由多种原因引起，包括但不限于：

1. **硬件问题**：可能是电脑的处理器、内存、硬盘、显卡等硬件出现了问题。
2. **软件问题**：可能是操作系统、驱动程序、应用程序等软件出现问题。
3. **系统更新**：系统更新可 |
| holdout3-zhflu-duanwu | fluency-zh | ✅ | 0.816 | 0.022 | 重阳节，又称“老人节”，是中国传统节日之一，通常在农历九月九日庆祝。重阳节的庆祝活动主要有以下几个方面：

1. **赏花**：重阳节是赏花的好时节，许多地方会举办赏花活动，如菊花节、重阳节花市等，吸引游客前来观赏。

2. **吃重阳糕* |
| holdout3-zhflu-summer | fluency-zh | ✅ | 0.787 | 0.049 | 夏天，是一年四季中最热、最炎热的季节，也是人们最为期待的季节之一。它标志着夏季的开始，也是人们开始享受户外活动、享受阳光、享受大自然的美好时刻的季节。

### 炎热的天气

夏天的天气通常比较炎热，尤其是当气温较高时，会让人感觉非常闷热。 |
| holdout3-zhflu-xian | fluency-zh | ✅ | 0.703 | 0.205 | 西安，位于中国陕西省，是中国历史文化名城，也是世界文化遗产之一。它以其独特的历史、文化和自然景观而闻名于世，被誉为“世界古城”。西安的历史可以追溯到公元前321年，当时秦始皇统一六国后，派遣使者前往西域，建立了中国历史上第一个统一的国家—— |
| holdout3-enflu-birds | fluency-en | ✅ | 0.408 | 0.251 | Birds are fascinating creatures that have captured the hearts of humans for centuries. They are known for their unique a |
| holdout3-enflu-morning | fluency-en | ✅ | 0.444 | 0.251 | A sunny morning can be a beautiful and vibrant day, filled with warmth and light. It can also be a time for reflection a |
| holdout3-enflu-horses | fluency-en | ✅ | 0.369 | 0.374 | Horses are a type of animal that are native to Europe and Asia. They are known for their strength, speed, and agility, a |

