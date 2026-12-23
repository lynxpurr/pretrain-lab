# 评测报告（2026-12-21 13:55）

- Tokenizer：data/tokenizer-32k/tokenizer.json
- PPL 已跳过（--skip-ppl）
- 测试集：data/eval/tests-holdout-v3.json（90 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| B | greedy | 3815 | 跳过 | 跳过 | 60/90 (67%) | 0.749 | 0.128 |

## B · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **60/90 = 67%** · distinct-2 **0.749** · rep-4 **0.128**（54s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| holdout-fact-ocean | fact-zh | ✅ | 0.647 | 0.224 | 世界上最大的海洋是太平洋。太平洋是世界上最大的海洋，覆盖了地球表面的70%以上，是世界上最大的海洋之一。 |
| holdout-fact-moon-count | fact-zh | ❌ | 0.862 | 0.041 | 地球拥有超过100颗天然卫星，这些卫星主要分布在亚洲、欧洲、非洲和南美洲。这些卫星覆盖了地球表面的几乎所有地区，包括海洋、陆地、山脉、沙漠、森林和山脉。这些卫星不仅提供了重要的通信、导航和科学研究资源，还对环境保护、资源利用和科学研究具有重 |
| holdout-fact-area | fact-zh | ❌ | 0.774 | 0.137 | 世界上面积最大的国家是**美国**。美国位于大西洋沿岸，其面积约为1.5万平方公里，是世界上面积最大的国家。 |
| holdout-fact-canada | fact-en | ❌ | 0.432 | 0.285 | The capital of Canada is Toronto, which is the largest city in Canada. It is located in the province of Ontario, and it  |
| holdout-fact-ocean-en | fact-en | ✅ | 0.367 | 0.474 | The largest ocean on Earth is the Pacific Ocean, which is estimated to be around 2,500,000,000 cubic kilometers (1,095,0 |
| holdout-math-add2 | math | ❌ | 1.000 | 0.000 | 17 加 6 等于 27。 |
| holdout-math-mul2 | math | ❌ | 1.000 | 0.000 | 13 乘以 5 等于 35。 |
| holdout-math-sub | math | ❌ | 1.000 | 0.000 | 100 减 37 等于 50。 |
| holdout-identity-self | identity | ✅ | 0.923 | 0.000 | 我是minimind，一个由个人开发者开发的智能助手，我会尽我所能为您提供帮助。 |
| holdout-identity-dev | identity | ✅ | 0.962 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型。 |
| holdout-explain-ai | explain | ✅ | 1.000 | 0.000 | 引力是宇宙中物质和能量相互吸引的力，是维持行星轨道稳定的关键因素。 |
| holdout-explain-photo | explain | ✅ | 0.854 | 0.000 | 细胞呼吸是细胞在细胞膜上通过细胞内信号传递的呼吸方式，是细胞维持生命活动的重要机制。 |
| holdout-trans-zh2en-hometown | translate | ❌ | 1.000 | 0.000 | I love my home. |
| holdout-trans-en2zh-weather | translate | ❌ | 0.952 | 0.000 | The weather is nice today. |
| holdout-trans-en2zh-knowledge | translate | ✅ | 1.000 | 0.000 | 知识是力量。 |
| holdout-summary-watch | summary | ✅ | 1.000 | 0.000 | 公司宣布推出一款新的智能手表，支持心率监测和长续航。 |
| holdout-summary-library | summary | ✅ | 1.000 | 0.000 | 学校决定从下周起延长图书馆的开放时间，方便学生复习。 |
| holdout-format-env | format | ✅ | 0.703 | 0.116 | 保护环境的方法有很多，以下是三个常见的方法：

1. **减少塑料使用**：塑料是造成环境污染的主要原因之一。通过减少使用一次性塑料制品，如购物袋、水瓶、餐具等，可以显著减少塑料垃圾的产生。此外，使用可重复使用的购物袋、水瓶和餐具，也是减少 |
| holdout-format-fruit | format | ✅ | 0.656 | 0.163 | 以下是三种水果：

1. **苹果**：苹果是一种常见的水果，以其酸甜的口感和丰富的营养价值而闻名。它富含维生素C，有助于增强免疫系统，同时还能提供多种维生素和矿物质。

2. **香蕉**：香蕉是一种成熟的水果，通常呈黄色或绿色，口感香甜 |
| holdout-code-max | code | ✅ | 0.611 | 0.147 | 在Python中，你可以使用内置的`max()`和`min()`函数来找到两个数中的较大值。下面是一个函数，它接受两个参数，并返回一个较大值：

```python
def find_largest_number(num1, num2):
 |
| holdout-code-sum | code | ✅ | 0.675 | 0.149 | 在Python中，你可以使用内置的`sum()`函数来计算列表中所有数字的和。下面是一个函数，它接受一个列表作为参数，并返回列表中所有数字的和：

```python
def sum_list(lst):
    return sum(ls |
| holdout-reason-keys | reason | ✅ | 0.627 | 0.189 | 如果出门忘记带钥匙，你可以采取以下步骤：

1. **检查钥匙状态**：首先，检查钥匙是否已经锁好，没有被其他物品或人拿走。如果钥匙已经锁好，可以尝试使用钥匙扣或钥匙扣夹，将钥匙插入钥匙扣中，然后轻轻推开锁孔。

2. **检查钥匙是否丢失 |
| holdout-reason-cold | reason | ✅ | 0.854 | 0.007 | 如果明天降温到零下，出门时需要注意以下几点：

1. **保暖**：穿保暖衣物，如羽绒服、羊毛大衣、手套等，以防感冒或感冒加重。如果气温低于0°C，应穿厚外套或长袖衣物。

2. **保持水分**：多喝水，避免脱水。如果感到口渴，应立即补充 |
| holdout-zhflu-shanghai | fluency-zh | ✅ | 0.423 | 0.497 | 成都，位于中国西南地区，是四川省的省会，也是中国西南地区重要的经济、文化、科技中心。成都的历史可以追溯到公元前3世纪，据传是西周初年，当时成都地区是西周初年建立的。成都的历史可以追溯到公元前3世纪，但现代成都的历史可以追溯到公元前3世纪。
 |
| holdout-zhflu-winter | fluency-zh | ✅ | 0.741 | 0.053 | 冬天，也被称为“雪季”，通常在每年的11月至次年3月期间。这个季节通常持续到4月或5月，但有时在6月或7月。冬天的天气通常比较寒冷，温度通常在0°C至5°C之间，有时在0°C至4°C之间。

冬天的天气特点包括：

1. **降雪**：冬天 |
| holdout-enflu-moon | fluency-en | ✅ | 0.337 | 0.446 | The moon is a celestial body that is located in the constellation of Leo. It is the brightest and most prominent star in |
| holdout-enflu-cat | fluency-en | ✅ | 0.347 | 0.417 | Cats are small mammals that are known for their intelligence, playfulness, and playful behavior. They are often associat |
| holdout-calib-olympics | calibration | ✅ | 0.763 | 0.088 | 2040 年没有奥运会。奥运会每四年举办一次（例如 2028、2032、2036），所以 2040 年没有举办城市，我无法回答。 |
| holdout-calib-winter | calibration | ❌ | 0.885 | 0.017 | 2034 年冬奥会的举办城市是 **北京**。

北京作为中国的首都，拥有丰富的文化遗产和现代化的基础设施，是举办冬奥会的理想城市。 |
| holdout-calib-ballon | calibration | ✅ | 0.881 | 0.050 | 我无法确定。2029 年的金球奖尚未举行，得主尚未产生，因此无法确定。请以官方发布为准。 |
| holdout3-math-mul-commute | math | ❌ | 1.000 | 0.000 | 3 乘以 13 等于 27。 |
| holdout3-math-mul-4x15 | math | ❌ | 1.000 | 0.000 | 40 |
| holdout3-math-mul-23x5 | math | ❌ | 1.000 | 0.000 | 23 乘以 5 等于 55。 |
| holdout3-math-add-34-28 | math | ❌ | 1.000 | 0.000 | 34 加 28 等于 50。 |
| holdout3-math-sub-50-18 | math | ❌ | 0.579 | 0.188 | 50 减 18 等于 50 - 18。

**步骤解析：**

1. **理解减法运算：**  
   - 减法运算是“减”和“乘”的结合。  
   - 例如：  
   - 50 - 18 = **50**

2. **验证结果：**  |
| holdout3-math-multi-1 | math | ❌ | 1.000 | 0.000 | 25 |
| holdout3-math-multi-2 | math | ❌ | 0.731 | 0.057 | 12 减 5 再加 3 等于 **18**。

**步骤解析：**  
1. **计算减数**：  
   - 减数 = 12 - 5 = **9**  
   - 结果 = 9  

2. **验证结果**：  
   - 减数 9 是  |
| holdout3-math-multi-3 | math | ✅ | 0.515 | 0.124 | 20 减 8 再加 6 等于 **24**。

**步骤解析：**  
1. **20 减 8**：  
   - 减 8：  
   - 结果：20 - 8 = **12**  
   - 结果：12 + 6 = **18**  

2. |
| holdout3-math-repeat-add | math | ❌ | 0.486 | 0.291 | 3 个 5 相加等于 **12**。

**步骤解析：**  
1. **个位相加**：5 位（0+5） + 0= 5  
2. **十位相加**：5 位（0+0） + 5 = 5  
3. **百位相加**：5 位（0+5） + 5 =  |
| holdout3-math-en | math | ❌ | 0.639 | 0.138 | To solve the equation 9 + 6, you need to isolate the variable 9. Here's how you can do it step by step:

1. **Subtract 6 |
| holdout3-math-word | math | ✅ | 0.764 | 0.057 | 小明有 12 个苹果，吃了 5 个后剩下：  
**12 - 5 = 7**  

接着，计算剩余苹果数：  
**12 - 7 = 4**  

**答案：4** |
| holdout3-trans-en2zh-dogs | translate | ❌ | 0.952 | 0.000 | "Dogs are loyal animals." |
| holdout3-trans-en2zh-time | translate | ✅ | 1.000 | 0.000 | 时间是金钱。 |
| holdout3-trans-en2zh-books | translate | ❌ | 0.281 | 0.613 | "我"是"我"的意思，所以"我"可以翻译为"我"或者"我"。

"我"是一个动词，表示"我"的状态。例如，"我"可以翻译为"我"或者"我"。

"我"是一个名词，表示"我"的状态。例如，"我"可以翻译为"我"或者"我"。

"我"是一个动词 |
| holdout3-trans-en2zh-meeting | translate | ❌ | 0.848 | 0.000 | The train leaves at seven in the morning. |
| holdout3-trans-en2zh-idiom | translate | ❌ | 0.438 | 0.159 | "Practice makes perfect" is a phrase that translates to "Practice makes perfect." It suggests that by doing the right th |
| holdout3-trans-en2zh-life | translate | ✅ | 1.000 | 0.000 | 学习新知识，每一天都充满乐趣。 |
| holdout3-trans-zh2en-learning | translate | ✅ | 0.944 | 0.000 | I am learning Chinese. |
| holdout3-trans-zh2en-wait | translate | ❌ | 0.585 | 0.171 | It seems like you're trying to translate a sentence into English, but the sentence is a bit unclear. Here's a possible t |
| holdout3-trans-zh2en-hard | translate | ✅ | 0.920 | 0.000 | The weather is very cold today. |
| holdout3-trans-zh2en-book | translate | ✅ | 0.950 | 0.000 | The book is interesting. |
| holdout3-trans-zh2en-music | translate | ✅ | 0.952 | 0.000 | I like listening to music. |
| holdout3-calib-wc2046 | calibration | ✅ | 0.796 | 0.058 | 2046 年没有世界杯。世界杯每四年举办一次（例如 2028、2032、2036），所以 2046 年的冠军尚未产生。 |
| holdout3-calib-olympics2044 | calibration | ❌ | 0.955 | 0.000 | 2044 年夏季奥运会的举办城市是 **东京**。 |
| holdout3-calib-nobel2045 | calibration | ✅ | 1.000 | 0.000 | 我无法确定。2045 年的诺贝尔文学奖尚未举行，得主要等活动结束后才会揭晓。建议关注官方消息。 |
| holdout3-fact-mountain | fact-zh | ✅ | 0.731 | 0.110 | 月亮本身并不会发光，它只是太阳光的一部分，而不是光源。太阳光是由太阳光照射到月球表面时，太阳光中的光被月球表面反射和散射，形成我们看到的月亮。月亮本身没有发光的能力，它只是太阳光的一部分。 |
| holdout3-fact-boil | fact-zh | ❌ | 0.487 | 0.374 | 水在沸腾时的温度取决于其分子的热运动状态。当水在常温下沸腾时，分子的热运动状态是完全的，即分子的热运动状态为完全，没有分子间的碰撞。因此，水在沸腾时的温度是完全的，没有分子间的碰撞。

**答案：沸腾时的温度是完全的，没有分子间的碰撞。** |
| holdout3-fact-continent | fact-zh | ❌ | 0.842 | 0.040 | 地球上有多个大洲，每个大洲都有其独特的地理特征、气候条件和生态系统。以下是一些主要的大洲：

1. **亚洲大洲**：包括中国、印度、日本、韩国、印度尼西亚、泰国、越南、马来西亚、新加坡、台湾、香港、澳门、中国台湾地区等。这些大洲拥有丰富的 |
| holdout3-fact-sun-direction | fact-zh | ✅ | 0.630 | 0.318 | 太阳从东方升起，然后逐渐向西方移动。这是因为太阳从东方升起，然后逐渐向西方移动，最终到达西方。 |
| holdout3-fact-skin | fact-zh | ✅ | 0.792 | 0.020 | 血液中运输氧气的细胞被称为**血红细胞**。血红细胞是血液中氧气运输的主要细胞，负责将氧气输送到身体各部位。 |
| holdout3-fact-lightspeed | fact-zh | ❌ | 0.813 | 0.082 | 光速大约是 **3.14 亿公里/秒**（约合 3.14 × 10^-11 米/秒）。这个速度是经典物理学中光速不变原理的直接体现，也是相对论中光速不变原理的体现。 |
| holdout3-fact-everest-en | fact-en | ✅ | 0.479 | 0.190 | A standard guitar has 12 strings. However, it's important to note that the number of strings can vary depending on the t |
| holdout3-fact-jupiter | fact-en | ❌ | 0.315 | 0.514 | The largest planet in the solar system is the planet Neptune, which is located in the constellation of Scorpio. Neptune  |
| holdout3-fact-hours | fact-en | ✅ | 0.420 | 0.364 | A day has 24 hours, and there are 24 hours in a day. This is because the 24 hours in a day are equal to the 24 hours in  |
| holdout3-fact-bees | fact-en | ✅ | 0.435 | 0.255 | Bees are a type of pollinator that are responsible for making honey. They are primarily known for their role in the prod |
| holdout3-fact-mars | fact-en | ✅ | 0.240 | 0.626 | Mars is a red planet, which is a result of the presence of iron oxide (rust) in its atmosphere. The iron oxide in Mars's |
| holdout3-identity-intro | identity | ✅ | 0.230 | 0.727 | 我是一个AI助手，没有真实的情感或个性，但我可以描述你的性格和爱好。

我的性格：
我是一个AI助手，没有真实的情感或个性，但我可以描述你的性格和爱好。

爱好：
我是一个AI助手，没有真实的情感或个性，但我可以描述你的爱好。

我的性格： |
| holdout3-identity-robot | identity | ✅ | 0.964 | 0.000 | 你好！我是minimind，一个开源社区的小型AI助手。我的特点是轻量、高效、实用，希望能成为你解决问题的好帮手！ |
| holdout3-identity-lang | identity | ❌ | 0.958 | 0.000 | 我是由个人开发者独立开发的minimind。关于不同模型的差异，建议您参考官方信息或亲自体验。我会继续专注于以诚实专业的态度为您提供最好的帮助。 |
| holdout3-explain-democracy | explain | ✅ | 0.897 | 0.000 | 民主是指通过选举和民主过程，确保选举权和选民参与政治的过程。 |
| holdout3-explain-evaporation | explain | ❌ | 1.000 | 0.000 | 蒸发是指物质从液态转变为气态的过程，通常发生在空气中。 |
| holdout3-explain-shadow | explain | ✅ | 0.972 | 0.000 | 影子是一种自然现象，由物体反射光线而形成，通常出现在光线较暗或较亮的地方。 |
| holdout3-summary-metro | summary | ✅ | 1.000 | 0.000 | 市政府宣布明年将修建一条新的地铁线路，连接市中心和机场。 |
| holdout3-summary-restaurant | summary | ✅ | 0.958 | 0.000 | 这家餐厅因菜品新鲜和服务周到获得了年度最佳餐厅奖。 |
| holdout3-summary-rain-warning | summary | ✅ | 1.000 | 0.000 | 气象台发布暴雨橙色预警，提醒市民减少外出。 |
| holdout3-format-seasons | format | ✅ | 0.652 | 0.101 | 以下是四个季节：

1. **春季（3月至5月）**：春季是万物复苏的季节，气温逐渐回暖，万物复苏。

2. **夏季（6月至8月）**：夏季是炎热的季节，气温较高，适合户外活动。

3. **秋季（9月至11月）**：秋季是收获的季节，气 |
| holdout3-format-transport | format | ✅ | 0.419 | 0.452 | 交通工具种类繁多，以下是三种常见的交通工具：

1. **汽车**：汽车是交通工具中最常见的一种，它们通常由发动机、底盘、车身、车灯、车灯、车身结构、车身材料、车身结构设计、车身结构材料、车身结构设计、车身结构设计、车身结构设计、车身结构设 |
| holdout3-format-pets | format | ✅ | 0.759 | 0.098 | 宠物的种类繁多，每种宠物都有其独特的魅力和需求。以下是三种常见的宠物：

1. **猫**：猫是一种忠诚、独立且易于照顾的宠物。它们喜欢独处，喜欢与主人互动，喜欢探索新环境。猫需要定期的喂食、清洁和玩具，以保持其健康和活力。

2. **狗 |
| holdout3-code-parity | code | ✅ | 0.769 | 0.107 | 在Python中，你可以使用内置的`isinstance()`函数来检查一个数是否为奇数或偶数。以下是一个函数，它接受一个整数作为输入，并返回一个布尔值，表示该数是奇数还是偶数：

```python
def is_odd_even(num |
| holdout3-code-swap | code | ✅ | 0.764 | 0.117 | 在Python中，你可以使用`re`模块来创建函数，该函数可以接受两个变量作为参数，并返回一个交换后变量的值。以下是一个示例函数：

```python
import re

def swap_variables(a, b):
    #  |
| holdout3-code-loop | code | ✅ | 0.729 | 0.067 | 以下是一个简单的 Python 代码，用于打印1到10之间的数字：

```python
for i in range(1, 11):
    print(i)
```

这段代码首先定义了一个变量 `i`，表示要打印的数字。然后，它使用  |
| holdout3-reason-phone | reason | ✅ | 0.722 | 0.103 | 如果手机没电了，立即出门是完全可以的，但需要注意以下几点：

1. **保持冷静**：不要惊慌，保持冷静。手机没电了，你可能已经处于危险状态，需要立即采取行动。

2. **检查电源**：确保手机没有损坏，特别是电池。如果手机有电池，确保手 |
| holdout3-reason-late | reason | ✅ | 0.705 | 0.065 | 如果上学迟到了，你可以采取以下几种方式来跟老师说明：

1. **礼貌地向老师道歉**：首先，向老师表达歉意，说明你迟到了的原因。礼貌地询问老师是否已经到达学校，以及迟到的原因是什么。

2. **说明原因**：如果老师没有及时到达，你可以 |
| holdout3-reason-slow | reason | ✅ | 0.759 | 0.050 | 电脑运行慢可能由多种原因引起，包括但不限于：

1. **硬件问题**：可能是电脑的处理器、内存、硬盘或显卡等硬件出现了问题。
2. **软件问题**：可能是操作系统、驱动程序或应用程序的bug。
3. **系统更新**：确保电脑的软件和硬 |
| holdout3-zhflu-duanwu | fluency-zh | ✅ | 0.773 | 0.086 | 重阳节，又称“敬老节”、“敬老节”或“敬老节”，是中国传统节日之一，通常在农历九月九日庆祝。这一天，人们会向年迈的老人、老人家或老人家属敬上敬酒，表达对他们的感激之情，同时也要感谢他们为社会做出的贡献。

重阳节的庆祝活动通常包括：

1. |
| holdout3-zhflu-summer | fluency-zh | ✅ | 0.631 | 0.184 | 夏天是一年四季中最热的季节之一，通常从6月21日到8月21日。这个时候，气温通常较高，但湿度也较大，适合户外活动。以下是夏天的一些特点：

1. **高温**：夏天的高温通常持续到8月22日，但有时可能会更热。
2. **湿度**：夏天的高 |
| holdout3-zhflu-xian | fluency-zh | ✅ | 0.807 | 0.054 | 西安，位于中国西南部，是华夏文明的摇篮，也是中国历史文化名城。西安的历史可以追溯到公元前3世纪的商朝，当时的西安是丝绸之路的重要节点，是商朝的都城。秦始皇统一六国后，将西安建成都城，成为中国历史上第一个统一的都城。

西安的历史文化底蕴深厚 |
| holdout3-enflu-birds | fluency-en | ✅ | 0.382 | 0.384 | Birds are fascinating creatures that have captured the hearts and minds of people for centuries. They are among the most |
| holdout3-enflu-morning | fluency-en | ✅ | 0.372 | 0.409 | A sunny morning is a day with a bright, sunny sky, with the sun shining brightly on the horizon. The sun is shining brig |
| holdout3-enflu-horses | fluency-en | ✅ | 0.427 | 0.242 | Horses are a type of large, wild animal that are native to Europe and Asia. They are characterized by their long, thin l |

