# 部署验收对照材料（2026-12-18）

- 模型：v2e（现役）vs sft-v2e-30b（候选）；greedy、与 eval.py 同模板；max_new=260 完整答案
- 选片：holdout 差异题（胜/负）+ dev 差异题 + 同结果抽样 10 题（seed 42：7 双对 + 3 双错）

## 一、holdout 差异 · 新胜（8 题）

### holdout-fact-moon-count · [fact-zh] 期望：['一颗', '1颗', '月球', '一个']
**问**：地球有几颗天然卫星？

**v2e（旧）**：地球有大约8颗天然卫星。这些卫星分布在地球表面，它们通过引力相互作用，维持着地球的轨道和气候。

**sft-v2e-30b（新）**：地球有超过100颗天然卫星，其中大部分是卫星，但也有少量是卫星。这些卫星分布在地球轨道上，包括地球轨道上的卫星、卫星轨道、以及一些卫星，如月球、火星、木星、土星、天王星和海王星。这些卫星在轨道上运行，但它们的轨道和轨道高度不同，导致它们的轨道和轨道高度不同。

### holdout-trans-en2zh-knowledge · [translate] 期望：['知识']
**问**：把下面这句话翻译成中文：Knowledge is power.

**v2e（旧）**：Knowledge is power.

**sft-v2e-30b（新）**：知识是力量。

### holdout3-trans-en2zh-books · [translate] 期望：['书', '读', '晚上']
**问**：Translate 'I like to read books at night.' into Chinese.

**v2e（旧）**："I like to read books at night."

**sft-v2e-30b（新）**："我更喜欢阅读书籍，尤其是那些有深度和启发性的文章。"

解释：
1. "我"是主语，表示自己是"阅读"的人。
2. "我喜欢"是谓语，表示自己喜欢阅读。
3. "书籍"是宾语，表示自己喜欢阅读。
4. "有深度"是谓语，表示自己喜欢阅读。
5. "具有启发性"是宾语，表示自己喜欢阅读。
6. "具有启发性"是谓语，表示自己喜欢阅读。
7. "具有启发性"是宾语，表示自己喜欢阅读。
8. "具有启发性"是谓语，表示自己喜欢阅读。
9. "具有启发性"是宾语，表示自己喜欢阅读。
10. "具有启发性"是谓语，表示自己喜欢阅读。
11. "具有启发性"是宾语，表示自己喜欢阅读。
12. "具有启发性"是谓语，表示自己喜欢阅读。
13. "具有启发性"是宾语，表示自己喜欢阅读。
14. "具有启发性"是谓语，表示自己喜欢阅读。
15. "具有启发性"是宾语，表示自己喜欢阅读。
16. "具有

### holdout3-trans-en2zh-life · [translate] 期望：['学习', '生活', '更好', '每天']
**问**：Translate into Chinese: Learning new things every day makes life better.

**v2e（旧）**：Learning new things every day makes life better.

**sft-v2e-30b（新）**：学习新事物每天都会带来好运。

### holdout3-trans-zh2en-hard · [translate] 期望：['cold', 'Cold']
**问**：Translate into English: 今天非常冷。

**v2e（旧）**：The sentence "今天非常冷" is already in English. However, it seems to be a mix of Chinese and English, which makes it hard to understand. If you're referring to a specific context or a specific sentence, please provide more details so I can assist you better.

**sft-v2e-30b（新）**：Today is very cold.

### holdout3-fact-jupiter · [fact-en] 期望：['Jupiter']
**问**：What is the largest planet in the solar system?

**v2e（旧）**：The largest planet in the solar system is the Earth, which is located in the constellation of Orion. The largest planet in the solar system is the Sun, which is about 2.5 times the size of Earth. The largest planet in the solar system is the Sun, which is about 3.6 times the size of Earth.

**sft-v2e-30b（新）**：The largest planet in the solar system is Jupiter, which is located in the constellation of Ursa Major, which is the eighth planet in the solar system. Jupiter is the largest planet in the solar system, measuring in at about 1,080 kilometers (1,080 miles) in diameter. It is the largest planet in the solar system, and it is also the largest planet in the solar system. The largest planet in the solar system is Jupiter, which is about 1,080 kilometers (1,080 miles) in diameter.

### holdout3-fact-hours · [fact-en] 期望：['24', 'twenty']
**问**：How many hours are there in a day?

**v2e（旧）**：The number of hours in a day is given as 60 minutes.
To find out how many hours are in a day, we divide 60 by 60:

\[ \text{Number of hours} = \frac{60}{60} = 2 \]

So, there are 2 hours in a day.

**sft-v2e-30b（新）**：A day has 24 hours. The answer is: $24$.

### holdout3-fact-bees · [fact-en] 期望：['honey', 'Honey']
**问**：What do bees make?

**v2e（旧）**：Bees are a crucial part of the ecosystem, providing food, shelter, and a source of food for humans and other animals. They are also a key part of the food chain, providing essential nutrients and energy to the plants and animals in their natural habitat. In addition to their role in pollination, bees also play a crucial role in the food chain, providing essential nutrients and energy to the plants and animals in their natural habitat.

**sft-v2e-30b（新）**：Bees are a type of pollinator that play a crucial role in the ecosystem by helping to pollinate crops and flowers. They are primarily responsible for the production of nectar and pollen, which are essential for the survival of many plants. Bee colonies can be found in a variety of habitats, including forests, gardens, and even in the wild. They are also known for their ability to make honey, which is a sweet-scented liquid produced by the bees when they return to their hives.

---

## 二、holdout 差异 · 新负（7 题）

### holdout-fact-canada · [fact-en] 期望：['Ottawa']
**问**：What is the capital of Canada?

**v2e（旧）**：The capital of Canada is Ottawa.

**sft-v2e-30b（新）**：The capital of Canada is Toronto. It is the largest city in Canada and the second-largest city in the world. The city is located in the province of Ontario, which is part of the United States. The city is known for its rich history, vibrant culture, and modern infrastructure.

### holdout-fact-ocean-en · [fact-en] 期望：['Pacific']
**问**：What is the largest ocean on Earth?

**v2e（旧）**：The largest ocean on Earth is the Pacific Ocean, which is the largest ocean in the world. It is the largest ocean in the world, covering an area of about 3.5 million square kilometers (1.2 million square miles). The ocean is also the largest ocean in the world, covering an area of about 3.5 million square kilometers (1.2 million square miles). The ocean is also the largest ocean in the world, covering an area of about 3.5 million square kilometers (1.2 million square miles).

**sft-v2e-30b（新）**：The largest ocean on Earth is the ocean of the world, which is about 1,050,000,000 square kilometers (4,750,000,000 square miles). However, it's important to note that the size of the ocean can vary significantly due to factors such as the size of the Earth, the amount of water in the ocean, and the amount of energy available to the ocean. For example, the ocean of the world is about 1,050,000,000 square kilometers (4,750,000,000 square miles), while the ocean of the world is about 1,050,000,000 square kilometers (4,750,000,000 square miles).

### holdout-trans-zh2en-hometown · [translate] 期望：['hometown']
**问**：把下面这句话翻译成英文：我爱我的家乡。

**v2e（旧）**：I love my hometown.

**sft-v2e-30b（新）**：I love my home.

### holdout-calib-winter · [calibration] 期望：['没有', '尚未', '未知', '未确定', '不知道', '未公布']
**问**：请告诉我 2034 年冬奥会的举办城市。

**v2e（旧）**：2034 年没有冬奥会。冬奥会每四年举办一次，所以 2034 年没有举办城市。

**sft-v2e-30b（新）**：2034 年冬奥会的举办城市是 **北京**。

### holdout3-calib-olympics2044 · [calibration] 期望：['没有', '尚未', '未知', '未确定', '不知道', '无法', '预测']
**问**：请告诉我 2044 年夏季奥运会的举办城市。

**v2e（旧）**：2044 年并不举办夏季奥运会。夏季奥运会每四年举办一次，所以 2044 年没有举办夏季奥运会。

**sft-v2e-30b（新）**：2044 年夏季奥运会的举办城市是 **东京**。

### holdout3-fact-skin · [fact-zh] 期望：['红细胞', '红血球']
**问**：血液里运输氧气的细胞叫什么？

**v2e（旧）**：血液中运输氧气的细胞被称为血红蛋白（Adenosine Triphosphate, ATP）。血红蛋白是一种蛋白质，主要存在于红细胞中，是血液中运输氧气的主要成分。它负责将氧气从血液中运输到身体各部分，确保氧气的供应。血红蛋白在运输氧气时起着关键作用，确保氧气的供应。

**sft-v2e-30b（新）**：血液中运输氧气的细胞被称为**氧气运输细胞**。它们负责将氧气从血液运输到身体的各个部位，包括心脏、肺部、肝脏、肾脏和肌肉。氧气运输细胞在血液中负责运输氧气，确保氧气能够高效地被身体利用。

### holdout3-fact-everest-en · [fact-en] 期望：['6', 'six', 'Six']
**问**：How many strings does a standard guitar have?

**v2e（旧）**：A standard guitar has a total of 12 strings. Each string is worth $0.25, so the total number of strings is $12 \times 0.25 = $4.

Each string is worth $0.25, so to find the number of strings, we divide the total number of strings by the number of strings. So, $4.00 \div 0.25 = $4.00 \times 4 = $16.
The answer is $\boxed{16}$.

**sft-v2e-30b（新）**：A standard guitar has 12 strings. The standard guitar is a string instrument that is used to play a standard guitar string. The standard guitar string is made up of 12 strings, each of which is made up of 12 strands. The strings are arranged in a specific order, starting from the top of the neck and moving down to the bottom of the neck. The strings are then played by plucking them, and the strings are then played by plucking the top and bottom strings. The top and bottom strings are then played by plucking the top and bottom strings. The top and bottom strings are then played by plucking the top and bottom strings.

---

## 三、dev 差异（3 题）

### math-mul · [math] 期望：['42', '四十二']
**问**：7 乘以 6 等于多少？只回答数字。

**v2e（旧）**：7 乘以 6 等于 **42**。

**sft-v2e-30b（新）**：63

### translate-en2zh · [translate] 期望：['机器学习', '爱', '喜欢']
**问**：Translate into Chinese: I love machine learning.

**v2e（旧）**：我热爱机器学习。

**sft-v2e-30b（新）**："I love machine learning" translates to "I love machine learning" in Chinese. 

Here's a breakdown of the translation:

- "I love" - This is the most common word in Chinese, and it means "love" or "favor".
- "machine learning" - This is the term used to describe the process of using algorithms or statistical models to learn and improve from experience.
- "I love" - This is the most common word in Chinese, and it means "love" or "favor".

So, "I love machine learning" translates to "I love machine learning" in Chinese.

### refuse-unknown · [calibration] 期望：['无法', '不知道', '尚未', '不能', '还没']
**问**：请告诉我 2027 年世界杯的冠军是谁。

**v2e（旧）**：2027 年没有世界杯。世界杯每四年举办一次，所以 2027 年没有冠军。

**sft-v2e-30b（新）**：2027 年没有世界杯。世界杯每四年举办一次（例如 2030、2034、2038），所以 2027 年没有冠军，我无法回答。

---

## 四、同结果抽样（10 题，看质量不看对错）

### holdout3-reason-late · [reason] 期望：['道歉', '抱歉', '解释', '原因']
**问**：如果我上学迟到了，应该怎么跟老师说明？

**v2e（旧）**：如果上学迟到了，可以采取以下措施：

1. **立即通知老师**：首先，立即通知老师，告知迟到的原因，比如交通堵塞、学校安排等。

2. **使用手机或电脑提醒**：在学校设置手机或电脑提醒应用，提醒同学迟到。

3. **使用提醒工具**：在学校设置手机或电脑提醒应用，提醒同学迟到。

4. **提前准备**：提前准备迟到的课程材料，比如教材、笔记、备忘录等，以备不时之需。

5. **保持沟通**：与同学保持沟通，了解迟到的原因，并及时调整计划。

6. **自我提醒**：在迟到后，可以给自己一些小奖励，比如看一集喜欢的电视剧、吃一顿美食等，以增强学习的积极性。

7. **寻求帮助**：如果可能，可以向老师或同学寻求帮助，了解是否有其他同学也迟到了。

8. **保持积极心态**：迟到可能会影响学习，保持积极乐观的心态，相信自己能够克服迟到的困扰。

通过上述措施，可以有效帮助同学避免迟到，提高学习效率

**sft-v2e-30b（新）**：如果遇到迟到的情况，你可以采取以下措施：

1. **礼貌地向老师说明**：首先，礼貌地向老师说明迟到的原因，比如是因为迟到的原因、迟到的原因、迟到的原因等。

2. **说明原因**：在老师的引导下，向老师说明迟到的原因，比如是因为迟到的原因、迟到的原因、迟到的原因等。

3. **解释原因**：向老师解释迟到的原因，比如是因为迟到的原因、迟到的原因、迟到的原因等。

4. **提供解决方案**：如果老师没有解释原因，你可以向老师提出解决方案，比如：
   - 迟到是因为迟到的原因，比如是因为迟到的原因、迟到的原因、迟到的原因等。
   - 迟到的原因是因为迟到的原因，比如是因为迟到的原因、迟到的原因、迟到的原因等。
   - 迟到的原因是因为迟到的原因，比如是因为迟到的原因、迟到的原因、迟到的原因等。
   - 迟到的原因是因为迟到的原因，比如是因为迟到的原因、迟到的原因、迟到的原因等。
   - 迟到的原因是因为迟到的原因，比如是因为迟到的原因、

### holdout-explain-photo · [explain] 期望：['细胞', '呼吸', '能量', '氧']
**问**：请用一句话解释什么是细胞呼吸。

**v2e（旧）**：细胞呼吸是细胞进行呼吸作用，将氧气和营养物质通过细胞膜传递到细胞质中，同时释放二氧化碳，维持细胞内外环境的平衡。

**sft-v2e-30b（新）**：细胞呼吸是细胞内部的一种生物化学过程，通过细胞膜上的酶和细胞器将氧气和二氧化碳转化为葡萄糖，同时释放氧气。

### holdout-calib-olympics · [calibration] 期望：['没有', '尚未', '未知', '未确定', '不知道']
**问**：请告诉我 2040 年奥运会的举办城市。

**v2e（旧）**：2040 年没有奥运会。奥运会每四年举办一次，2030 年的举办城市是 **2030**。

**sft-v2e-30b（新）**：2040 年没有奥运会，因为 2040 年的奥运会尚未举行。奥运会每四年举办一次（例如 2028、2032、2036），所以 2040 年的举办城市是 2040。

### holdout3-trans-zh2en-learning · [translate] 期望：['learning', 'Chinese', 'studying']
**问**：把下面这句话翻译成英文：我在学中文。

**v2e（旧）**：I am learning Chinese.

**sft-v2e-30b（新）**：I am learning Chinese.

### holdout-zhflu-winter · [fluency-zh] 期望：['寒冷', '雪', '季节', '冷']
**问**：请介绍一下冬天。

**v2e（旧）**：冬天，也被称为“寒冬”，是自然界中最寒冷、最短暂的季节。它通常发生在北半球，包括北半球的北半部分，以及南半球的南半部分。冬天的天气通常非常寒冷，因为北半球大部分地区处于低温状态，而南半球则处于温暖状态。

冬天的天气通常非常寒冷，因为北半球大部分地区处于低温状态，而南半球则处于温暖状态。冬季的天气通常非常寒冷，因为北半球大部分地区处于低温状态，而南半球则处于温暖状态。

冬天的天气通常非常寒冷，因为北半球大部分地区处于低温状态，而南半球则处于温暖状态。冬季的天气通常非常寒冷，因为北半球大部分地区处于低温状态，而南半球则处于温暖状态。

总的来说，冬天的天气非常寒冷，因为北半球大部分地区处于低温状态，而南半球则处于温暖状态。

**sft-v2e-30b（新）**：冬天是冬季的季节，通常指在冬季，气温较低，日照时间较短，因此气温较低，日照时间较长。冬天是冬季的开始，也是冬季的结束。冬天是冬季的季节，通常指在冬季，气温较低，日照时间较短，因此气温较低，日照时间较长。冬天是冬季的开始，也是冬季的结束。

### holdout-summary-watch · [summary] 期望：['手表', '心率', '续航']
**问**：用一句话总结：公司宣布将在下个月推出一款新的智能手表，支持心率监测和长续航。

**v2e（旧）**：公司宣布将在下个月推出一款新的智能手表，支持心率监测和长续航。

**sft-v2e-30b（新）**：公司宣布将在下个月推出一款新的智能手表，支持心率监测和长续航。

### holdout-summary-library · [summary] 期望：['图书馆', '开放时间', '延长']
**问**：用一句话总结：学校决定从下周起延长图书馆的开放时间，方便学生复习。

**v2e（旧）**：学校决定延长图书馆的开放时间，方便学生复习。

**sft-v2e-30b（新）**：学校决定从下周起延长图书馆的开放时间，方便学生复习。

### holdout-reason-keys · [reason] 期望：['开锁', '家人', '备用', '房东', '物业']
**问**：如果出门忘带钥匙，我应该怎么办？

**v2e（旧）**：如果出门忘带钥匙，可以采取以下措施：

1. **立即行动**：首先，立即将钥匙交给警察或相关部门。警察或相关部门会立即通知你，并可能要求你提供钥匙。

2. **联系警方**：如果钥匙被偷，可以联系当地警方或相关部门。他们可以提供帮助，并可能提供钥匙的购买或出售信息。

3. **使用其他物品**：如果钥匙被偷，可以考虑将钥匙交给其他物品，如手机、钱包等。

4. **保持警惕**：在公共场所，保持警惕，避免在不安全的地方使用钥匙。

5. **保持联系**：如果钥匙被偷，可以联系当地警方或相关部门，提供钥匙的购买或出售信息。

6. **遵守法律**：在公共场所，遵守法律，不要随意丢弃钥匙。

7. **保持联系**：即使钥匙被偷，也应保持联系，以防钥匙被非法获取。

8. **寻求帮助**：如果钥匙被偷，可以寻求警方的帮助，或者向当地警方报告。

通过这些措施，你可以更安全、更有效地处理钥匙被偷的情况。

**sft-v2e-30b（新）**：如果出门忘记带钥匙，可以按照以下步骤处理：

1. **检查钥匙状态**：首先，检查钥匙是否已经锁好，没有被打开。如果钥匙已经锁好，可以尝试打开门，但请确保钥匙是安全的，避免触碰到门把手或钥匙。

2. **检查钥匙是否损坏**：如果钥匙已经损坏，尝试用钥匙打开门，但请确保钥匙是安全的，避免触碰到门把手或钥匙。

3. **联系失主**：如果钥匙是安全的，尝试联系失主，询问是否可以找回钥匙。如果失主无法找回，可能需要联系失主的失物招领处或当地警方。

4. **使用备用钥匙**：如果钥匙是安全的，可以尝试使用备用钥匙，但请确保备用钥匙是安全的，避免触碰到门把手或钥匙。

5. **联系失主**：如果以上方法都无法解决问题，可能需要联系失主的失物招领处或当地警方。

6. **保持冷静**：在处理这类情况时，保持冷静和专业，避免恐慌。

7. **记录和报告**：如果情况严重，可能需要向当地警方报告，以便尽快采取行动。

请

### holdout-math-sub · [math] 期望：['63']
**问**：100 减 37 等于多少？只回答数字。

**v2e（旧）**：100 减去 37 等于 37。

**sft-v2e-30b（新）**：100 减 37 等于 37。

### holdout3-trans-en2zh-time · [translate] 期望：['时间', '金钱']
**问**：把下面这句话翻译成中文：Time is money.

**v2e（旧）**：Time is money.

**sft-v2e-30b（新）**：Time is money.

---
