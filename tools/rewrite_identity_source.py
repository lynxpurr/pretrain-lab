r"""rewrite_identity_source.py — v2j 源侧身份改写（sft_t2t_mini 助手轮 minimind→ZhenLM）。

规则（specs/2026-12-18-sft-v2j-30b-identity.md §1）：
- 仅处理"身份类对话"：任一轮命中触发词，或助手轮直接自述（我是/我叫/I am/My name is + minimind）；
- 在这些对话内只改**助手轮**的名字/作者形（用户轮与第三方讨论不动 = 出处诚实）；
- 替换表（顺序敏感）：
    github.com/jingyaogong/minimind → github.com/lynxpurr/pretrain-lab
    jingyaogong                     → lynxpurr
    mini[-\s]?mind  (任意大小写)     → ZhenLM
    名字里有个mini                  → 名字里有个Zhen   （在名字替换前先做）
- 修正规则：用户轮问"你是minimind吗"而助手以"是的/对/没错，我是…"开头 → 肯定前缀改"不是，"
  （替换后语义才成立）；
- 输出 data/sft-source-v2j/sft_t2t_mini.zhenlm.jsonl + 逐规则计数 + 残留校验
  （触发对话的助手轮残留 minimind 形必须 = 0）。

用法：.venv-pre/bin/python -I tools/rewrite_identity_source.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SRC = Path("data/raw/minimind_dataset/sft_t2t_mini.jsonl")
OUT_DIR = Path("data/sft-source-v2k")
OUT = OUT_DIR / "sft_t2t_mini.zhenlm.jsonl"

# v2k 追加（规则补全轮，owner 'b'，specs/2026-12-18-sft-v2k-30b-identity2.md）：
# Qwen/阿里云自称对话整条丢弃——名字来历/云公司长篇做字符串手术会产生垃圾句，
# 这些问题由增补重盖。GPT 自称实测 0 条。丢弃计数进 counts["qwen_self_dropped"]。
QWEN_SELF = re.compile(
    r"(?i)(i('m| am)?\s+qwen|qwen is (my|the|both)|my name is qwen|我是qwen|我是通义"
    r"|由阿里云(研发|推出|开发|训练)|是阿里云推出|(created|developed|made|built|trained)\s+by\s+alibaba"
    r"|based on[^.]{0,60}(alibaba|qwen)|模型基于[^。]{0,30}(qwen|阿里云|通义)"
    r"|阿里云[^。]{0,12}(实验室|团队|主导)|(in my name,? qwen|qwen[^.]{0,40}(derived|comes from|stands for|通义)"
    r"|my name,?\s*qwen|the name .qwen. is a blend))"
)

TRIGGER = re.compile(
    r"你是谁|自我介绍|介绍你自己|介绍自己|介绍一下自己|你的名字|你叫什么|叫什么名字|"
    r"名字是什么|开发者|谁训练|谁开发|谁创造|你的作者|你是哪个|什么模型|哪个AI|哪个AI助手|"
    r"who are you|your name|introduce yourself|who made you|who created you|who developed you|"
    r"what model are you|are you an ai",
    re.I,
)
NAME = re.compile(r"mini[-\s]?mind", re.I)
SELF_CLAIM = re.compile(
    r"(我是|我叫|我的名字是|my name is|i am|i'm|call me)\s*[^\n。！？]{0,20}mini[-\s]?mind",
    re.I,
)
ASK_YOU_MINIMIND = re.compile(r"(你是|叫)(?!不)[^\n？?]{0,6}mini[-\s]?mind|are you\s+mini[-\s]?mind", re.I)
AFFIRM = re.compile(r"^(是的[，。!！]?|对[，。!！]?|没错[，。!！]?|是的，|是呀[，。]?)\s*")

REWRITES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"github\.com/jingyaogong/minimind", re.I), "github.com/lynxpurr/pretrain-lab"),
    (re.compile(r"jingyaogong", re.I), "lynxpurr"),
    (re.compile(r"名字里有个mini", re.I), "名字里有个Zhen"),
    (NAME, "ZhenLM"),
]


def rewrite_assistant(text: str, asked_you_minimind: bool, counts: dict) -> str:
    out = text
    if asked_you_minimind:
        new = AFFIRM.sub("不是，", out, count=1)
        if new != out:
            counts["affirm_fix"] += 1
            out = new
    for pat, rep in REWRITES:
        new, n = pat.subn(rep, out)
        if n:
            counts[pat.pattern[:28]] = counts.get(pat.pattern[:28], 0) + n
            out = new
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    counts: dict = {}
    rows = trigger_rows = rewritten_rows = 0
    residual = 0
    with open(SRC, encoding="utf-8") as f, open(OUT, "w", encoding="utf-8") as fo:
        for line in f:
            rows += 1
            d = json.loads(line)
            conv = d.get("conversations", [])
            texts = [m.get("content", "") for m in conv]
            is_trigger = any(TRIGGER.search(t) for t in texts) or any(
                m.get("role") == "assistant" and SELF_CLAIM.search(m.get("content", "")) for m in conv
            )
            if not is_trigger:
                fo.write(line)
                continue
            if any(m.get("role") == "assistant" and QWEN_SELF.search(m.get("content", "")) for m in conv):
                counts["qwen_self_dropped"] = counts.get("qwen_self_dropped", 0) + 1
                continue
            trigger_rows += 1
            asked = False
            changed = False
            for i, m in enumerate(conv):
                if m.get("role") != "assistant":
                    asked = bool(ASK_YOU_MINIMIND.search(m.get("content", "")))
                    continue
                new = rewrite_assistant(m.get("content", ""), asked, counts)
                if new != m.get("content", ""):
                    m["content"] = new
                    changed = True
                if NAME.search(new):
                    residual += 1
            if changed:
                rewritten_rows += 1
            fo.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"[rows] total={rows} trigger={trigger_rows} rewritten={rewritten_rows}")
    print(f"[counts] {json.dumps(counts, ensure_ascii=False)}")
    print(f"[verify] residual name-forms in trigger-dialog assistant turns: {residual}")
    if residual:
        sys.exit(1)
    print("[ok] output:", OUT)


if __name__ == "__main__":
    main()
