# HF 公开发布记录 — ZhenLM-140M-SFT-v2e-30b（2026-12-18）

> 触发：owner「以上三件事，注意执行」第 3 项（前两项：仓库提交 ✓、56GB 失败分片删除 ✓）。
> 发布内容 = 现役部署模型 sft-v2e-30b 的公开 HF 双仓。本地部署（2026-12-18-deploy-v2e30b.md）≠ 公开发布，本记录补齐后者。

## 1. 发布物

| 仓库 | 内容 | commit |
|---|---|---|
| [`lynxpurr/ZhenLM-140M-SFT-v2e-30b`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b) | model.safetensors（fp16 tied，`be109a4183be08b2`）+ config/tokenizer 六件 + `last.pt`（评测复现，含 optimizer 态，`0177c3a1522fdd48`）+ README 模型卡 + LICENSE（Apache-2.0）+ LICENSE-CC-BY-4.0 + NOTICE + DATA_LICENSE.md + SHA256SUMS | `73ac2b55fc9c8dee1d1c03f603434b3dd5170b56` |
| [`lynxpurr/ZhenLM-140M-SFT-v2e-30b-GGUF`](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b-GGUF) | Q8_0（166 MiB，`ecc31bfc1e5ff22b`，部署默认）+ f16（311 MiB，`dc2a5f5382684868`）+ 两份 Modelfile（相对 FROM）+ 短卡 + LICENSE/NOTICE/SHA256SUMS | `f450ea0eaaa774622e9b499257a629a735ff7950` |

- 暂存目录：`out/hf-release-v2e-30b/`（主）、`out/hf-gguf-release-v2e-30b/`（GGUF）；SHA256SUMS 在暂存目录内，上传前本地全量计算并核对四个关键指纹（safetensors/last.pt/Q8/f16 与部署记录逐位一致）。
- `hf repo create … --public` ×2 → `HF_HUB_DISABLE_XET=1 hf upload <repo> <dir> .`（沿用下载期 Xet 卡死教训）。
- Q4_K_M 未建（v2e 先例判"不忠实"，跳过并在卡中说明）。

## 2. 模型卡要点（诚实口径）

- 对比表以受控变量为框架：稳健项（SFT val 1.4848 vs 1.6065 / PPL 4.320 vs 4.847 / holdout rep-4 0.106 vs 0.138 / 旧分布预训练 PPL 15.807 vs 16.192）与噪声项（holdout +1/90，McNemar p≈1.0）分开陈述；
- 能力块如实：translate 7/14 vs 4/14（+3）、calibration 4/6 vs 6/6（−2，编造 2034/2044 奥运举办城市）、math 1/14 持平、dev rep-4 0.105 vs 0.055（更啰嗦）；
- 记录两轮校准修复负结果（v2h 过度拒答、v2i 零和）与"140M 校准零和、不修第三轮"结论；
- 数据出处三源齐全：FineWeb-Edu ODC-BY 1.0（+CC ToU）、Cosmopedia v2 ODC-BY（smollm-corpus 卡）、SkyPile-150B **Skywork Community License**（NOTICE 单列条款责任）；语料不再分发。

## 3. 匿名验证（无 token）

- API/HEAD：两仓 `api/models` 与 resolve URL 匿名 200；GGUF 仓文件清单 9/9。
- 完整性：LFS CDN URL 内嵌 sha256 与本地一致（HF LFS 上传时服务端校验 oid）；另做 Q8 匿名全量下载 sha 复核（见 §4）。

## 4. 匿名下载复核

- Q8_0：无 token `curl -L`（`env -u HF_TOKEN -u HUGGING_FACE_HUB_TOKEN`）→ **EXIT 0 · size 173,992,608（逐字节同）· sha256 前 16 `ecc31bfc1e5ff22b`（同部署记录）**（2026-12-18，收据即本行）。
- 主仓 14 文件、GGUF 仓 9 文件均以匿名 `api/models` 读回清单核过。

## 5. 遗留

- 根目录 MODEL_CARD/README（git 仓）仍指向 v2e —— 另议（owner 未授权本项）；
- 身份改写小轮（"我是 minimind"→ZhenLM）仍为可选未做；
- v2e（3B 底座）双仓未动，继续在线。
