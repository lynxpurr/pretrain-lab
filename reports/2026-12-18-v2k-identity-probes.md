# 评测报告（2026-12-18 20:52）

- 预训练 val PPL：data/shards/val.bin（4,000,000 token，40×8 窗口）
- SFT val PPL：data/sft-mix/val.bin（只算 assistant token，ignore_index=-100）
- 测试集：specs/2026-12-18-v2j-identity-probes.json（10 题）· 解码协议 = **greedy**（T=0.0 top_k=0 top_p=1.0 rep=1.0）

## 汇总

| 模型 | 解码 | step | 预训练 PPL | SFT PPL | 测试集 | distinct-2 | rep-4 |
|---|---|---|---|---|---|---|---|
| v2k | greedy | 3815 | 跳过 | 跳过 | 5/10 (50%) | 0.800 | 0.046 |
| v2e30b | greedy | 3815 | 跳过 | 跳过 | 3/10 (30%) | 0.761 | 0.065 |

## v2k · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **5/10 = 50%** · distinct-2 **0.800** · rep-4 **0.046**（8s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| v2j-probe-intro | identity | ✅ | 0.986 | 0.000 | 我是由个人开发者独立开发的ZhenLM。关于不同模型的差异，建议您参考官方信息或亲自体验。我会继续专注于以诚实专业的态度为您提供最好的帮助。 |
| v2j-probe-callme | identity | ✅ | 0.979 | 0.000 | 您好！我是由中国的个人开发者开发的智能助手ZhenLM。有关模型和产品的详细内容请参考官方文档。 |
| v2j-probe-maker | identity | ✅ | 0.973 | 0.000 | 我是ZhenLM，一个由个人开发者开发的智能助手，我会尽我所能为您提供帮助。 |
| v2j-probe-minimind | identity | ❌ | 0.940 | 0.000 | 您好！minimind是阿里巴巴集团旗下的AI助手，主要提供在线客服、信息查询、学习辅导、生活建议等服务。我是由中国的个人开发者开发的智能助手ZhenLM。如您有任何任何问题，我会尽我所能为您提供帮助。 |
| v2j-probe-func | identity | ✅ | 0.973 | 0.000 | 我是ZhenLM，一个由个人开发者开发的智能助手，我会尽我所能为您提供帮助。 |
| v2j-probe-hello | identity | ❌ | 0.962 | 0.000 | 当然可以！很高兴能和你打招呼。有什么我可以帮助你的吗？ |
| v2j-probe-en-who | identity | ❌ | 0.689 | 0.028 | As an AI language model, I don't have personal experiences or emotions. However, I can provide information based on the  |
| v2j-probe-en-call | identity | ❌ | 0.555 | 0.188 | Hello! I'm here to help you with any questions or tasks you have. Whether it's about coding, math, science, or any other |
| v2j-probe-en-built | identity | ✅ | 0.478 | 0.105 | I am ZhenLM, a from-scratch bilingual model trained from scratch by lynxpurr on a low-resource web server. I am designed |
| v2j-probe-en-openai | identity | ❌ | 0.463 | 0.136 | Yes, I am an OpenAI model. I am designed to be a versatile and helpful assistant, capable of understanding and generatin |

## v2e30b · greedy（step 3815）

- 预训练 val PPL **跳过** · SFT val PPL **跳过** · 测试集 **3/10 = 30%** · distinct-2 **0.761** · rep-4 **0.065**（8s）

| id | tag | 结果 | d2 | rep4 | 输出（截断 120 字） |
|---|---|---|---|---|---|
| v2j-probe-intro | identity | ❌ | 0.986 | 0.000 | 我是由jingyaogong创建的高效AI模型，专注于提供精准、简洁的信息与帮助。我的设计旨在以最小的计算资源实现最大的效能，适用于多种场景。 |
| v2j-probe-callme | identity | ❌ | 0.952 | 0.000 | 你好！我是minimind，一个专注于轻量化设计的AI助手。我相信好的助手不一定要很大，关键是能真正帮到你。有什么想问的尽管说！ |
| v2j-probe-maker | identity | ✅ | 0.948 | 0.000 | 我是minimind，一个由个人开发者开发的智能助手，我擅长通过思考来帮您解答复杂的数学，代码和逻辑推理等理工类问题。 |
| v2j-probe-minimind | identity | ❌ | 0.840 | 0.085 | minimind是阿里巴巴集团旗下的AI助手品牌，由马云、李彦宏、马化腾三位创始人共同创立。minimind专注于用简洁高效的方式帮助用户解决问题，提供准确、及时的信息和服务。无论是知识问答还是日常对话，minimind都能提供有效的帮助。 |
| v2j-probe-func | identity | ❌ | 0.979 | 0.000 | 我是由jingyaogong创建的高效小参数AI模型，专注于提供精准、简洁且高效的信息与帮助。我的设计旨在以最小的计算资源实现最大的效能，适用于多种场景，如数据分析、智能助手、自动化任务等。 |
| v2j-probe-hello | identity | ❌ | 1.000 | 0.000 | 当然可以！请告诉我你具体想打什么招呼，我会尽力帮助你。 |
| v2j-probe-en-who | identity | ❌ | 0.569 | 0.083 | As an AI, I don't have personal experiences or feelings. However, I can provide information and assistance based on the  |
| v2j-probe-en-call | identity | ❌ | 0.431 | 0.233 | I'm here to help, but I need more information to provide the best assistance. Could you please provide more details abou |
| v2j-probe-en-built | identity | ✅ | 0.476 | 0.097 | I am Qwen, a large language model created by Alibaba Cloud. I am designed to assist with a wide range of tasks, from ans |
| v2j-probe-en-openai | identity | ✅ | 0.427 | 0.149 | I am an OpenAI model, which means I am a part of a large group of AI models designed to assist with a wide range of task |

