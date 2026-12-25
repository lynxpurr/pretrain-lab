"""F19 post-hoc inspection queues. Flags never drop records or certify a translation."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality_design import require, read_csv, write_csv
from quality_delta import cues
from retention_checks import normalized

ASK = re.compile(r"(?:请|可以|能否|需要|麻烦).{0,12}(?:提供|告诉我|发给我|输入|贴出|分享|粘贴).{0,42}"
                 r"(?:内容|原文|句子|文字|文本|段落|英文|中文|短文|短语|翻译|材料|歌词)|"
                 r"\b(?:provide|share|paste|send|enter|give|let me know)\b.{0,80}"
                 r"\b(?:text|sentence|passage|paragraph|article|word|phrase|content|translat\w*)\b",re.I|re.S)
EXTRA = re.compile(r"举例|例如|示例|比如|例子|原文[：:]|译文[：:]|翻译如下|"
                   r"\b(?:example|e\.g\.|for instance|here is the translation)\b",re.I)
RESTATEMENT = re.compile(r"^(?:请|please )?(?:将|把|translate).{0,40}(?:翻译|into|to )",re.I)
QUEUES = ("prior_context","ask_cue","ask_with_extra","instruction_cue","inspect_other")


def route(question, answer, history):
    """Conservatively separate context and mixed cues before any follow-up inspection."""
    if "missing_hint" not in cues(question):
        return "outside"
    if any(m["content"].strip() for m in history):
        return "prior_context"
    cue = ASK.search(answer)
    if cue:
        return "ask_with_extra" if EXTRA.search(answer) or len(answer.strip())>250 else "ask_cue"
    if normalized(answer)==normalized(question) or (
            len(answer.strip())<=65 and RESTATEMENT.search(answer.strip())):
        return "instruction_cue"
    return "inspect_other"


def report(root, dest):
    labels = {r["id"]:r for r in read_csv(root/"review.csv")}
    reviewed = {m["key"]:labels[m["id"]]["outcome"] for m in read_csv(root/"frame/link.csv")
                if m["pool"]=="missing"}
    counters = {q:Counter() for q in QUEUES}
    repeats = defaultdict(set)
    seen = set()
    with (root/"frame/rows.jsonl").open() as f:
        for r in map(json.loads,f):
            tag = route(r["question"], r["answer"], r["earlier"])
            require((tag!="outside")== (r["pool"]=="missing"), "changed F18 selection")
            if tag=="outside":
                continue
            s = counters[tag]
            repeats[tag].add(r["pair"])
            s["writes"] += 1
            s["labels"] += r["labels"]
            if r["eligible"] and r["pair"] in reviewed and r["pair"] not in seen:
                seen.add(r["pair"])
                s[reviewed[r["pair"]]] += 1
    require(seen==reviewed.keys(), "unlinked sample")
    out = []
    for queue, c in counters.items():
        out.append(dict(queue=queue, pairs=len(repeats[queue]),
                        **{k:c[k] for k in ("writes","labels","ask","ask_extra","restate",
                                           "unsupported","other","uncertain")}))
    write_csv(dest,out)


if __name__=="__main__":
    report(Path(sys.argv[1]),Path(sys.argv[2]))
