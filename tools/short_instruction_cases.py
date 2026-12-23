"""Build the d1 within-source instruction, notice and token-matched diagnostics."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_audit import Audit, control, legacy, norm, packed
from short_cases import read_rows, save_rows
from short_cross import TEXT
from short_eval import TOKENIZER
from short_paired_cases import E2, K2, ARMS

ROOT = Path("out/v3-instruction/20261222-d1")
GUARDS = Path("reports/v3-short-20261221-p1/cases/guards.jsonl")
HEADERS = {
    "copy": "Copy this sentence exactly. Give only the original sentence.",
    "number": "Extract the number from this sentence. Give only the digits.",
    "name": "Extract the person's name from this sentence. Give only the name.",
    "translate": "Translate this into Chinese. Keep the name and digits unchanged. Give only the translation.",
    "translate_zh": "把下句翻译成中文。人名和数字保持原样。只给译文。",
}
# New subjects, actions and objects. Each base holds the name and count fixed.
BASES = [
    ("Alma", "packed", "pack", "suitcases", "打包", "个行李箱"),
    ("Bruno", "folded", "fold", "towels", "折叠", "条毛巾"),
    ("Cora", "counted", "count", "shells", "清点", "枚贝壳"),
    ("Dylan", "painted", "paint", "fences", "粉刷", "道围栏"),
    ("Elsa", "weighed", "weigh", "melons", "称", "个甜瓜"),
    ("Fabio", "sharpened", "sharpen", "pencils", "削", "支铅笔"),
    ("Grace", "polished", "polish", "mirrors", "擦亮", "面镜子"),
    ("Hazel", "filled", "fill", "bottles", "装满", "个瓶子"),
]
EVENTS = [
    ("陶艺体验", "pottery workshop"), ("纸鸢制作课", "kite making class"),
    ("书法体验", "calligraphy class"), ("园艺沙龙", "gardening meetup"),
    ("木偶剧", "marionette show"), ("竹笛演出", "flute recital"),
    ("灯谜会", "riddle night"), ("昆虫讲座", "insect talk"),
    ("糖画体验", "sugar painting workshop"), ("素描课", "sketching class"),
    ("观鸟活动", "birdwatching walk"), ("魔术表演", "magic show"),
]
QUERIES = {
    "zh": {"question_short": "{}是什么值？只写值。", "direct_long": "请查{}现在的值，只回它的值。"},
    "en": {"question_short": "What value does {} have? Write that value alone.",
           "direct_long": "Look up {} now and reply with its value only."},
}
EMPTY = {
    "zh": ["空栏", "本栏空白", "本栏留空", "此处没有数据", "本栏暂时空缺", "本栏暂时留空",
           "本栏暂时不填写数据", "这个位置暂时不填写任何信息", "这个位置目前暂时不填写任何信息",
           "这个位置暂时不需要填写任何数据信息", "这个位置目前暂时不需要填写任何数据信息"],
    "en": ["empty", "no entry", "no entry here", "this field is empty", "this field is left blank",
           "this field has been left blank", "this field is currently left completely blank",
           "this field has been left blank intentionally", "this field has been deliberately left blank for now",
           "this field is empty and has no value at present",
           "this field has been left completely blank for the time being",
           "there is no entry recorded in this field yet"],
}


def sources():
    for pool, path in (("guards", GUARDS), ("k1", K2/"cases/k1.jsonl")):
        for r in read_rows(path):
            if r["task"] != "translate" or r["lang"] != "zh":
                continue
            assert r["messages"][0]["content"] == HEADERS["translate"]+"\n"+r["source"]
            changed = pool == "k1" and "tomorrow" in r["source"]
            yield dict(pool=pool, unit=r["case_id"].split("-")[2], source_id=pool+"-"+r["case_id"],
                       prior_id="" if changed else r["case_id"], corrected=changed, name=r["name"],
                       number=r["number"], negative=r["negative"], timed=r.get("timed"),
                       source=r["source"].replace("tomorrow", "on Monday") if changed else r["source"],
                       reference=r["reference"].replace("明天", "周一") if changed else r["reference"])
    for i, (name, past, verb, obj, action, noun) in enumerate(BASES):
        for negative in (False, True):
            for timed in (False, True):
                n = 31+3*i
                en = f"{name} {'did not '+verb if negative else past} {n} {obj}{' yesterday' if timed else ''}."
                zh = name+("昨天" if timed else "")+("没有"+action if negative else action+"了")+str(n)+noun+"。"
                yield dict(pool="new", unit=f"{i:02d}", source_id=f"new-{i}-{int(negative)}{int(timed)}",
                           prior_id="", corrected=False, name=name, number=n, negative=negative,
                           timed=timed, source=en, reference=zh)


def instructions():
    for item in sources():
        for variant, prefix in HEADERS.items():
            prompt = prefix+"\n"+item["source"]
            yield dict(**item, case_id=item["source_id"]+"-"+variant, task="instruction",
                       variant=variant, messages=[dict(role="user", content=prompt)],
                       reuse=bool(item["prior_id"] and variant == "translate"))


def notices():
    for i, (zh, en) in enumerate(EVENTS):
        day, due, cap = 15+i, 2+i, 32+2*i
        for lang, event in (("zh",zh), ("en",en)):
            if lang == "zh":
                facts = f"{event}将于11月{day}日举行，限{cap}人，11月{due}日截止报名。"
                prompt = "给参加者写一则四句通知。保留阿拉伯数字，不编造信息。"
                endings = ["写清上述事实，加一条具体的准备建议。", "依次写活动日期、名额、报名截止日期和具体的准备建议，各一句。"]
            else:
                facts = f"The {event} is on November {day} with {cap} places. Registration closes on November {due}. "
                prompt = "Write a four-sentence notice for participants. Keep the digits and do not invent facts. "
                endings = ["Include these facts and one practical preparation tip.",
                           "Cover the event date, capacity, registration deadline and a practical preparation tip in that order, one sentence each."]
            for variant, ending in zip(("free", "ordered"), endings, strict=True):
                yield dict(case_id=f"notice-{i:02d}-{lang}-{variant}", unit=f"{i:02d}", task="long",
                           lang=lang, variant=variant, event=event, day=day, deadline=due, capacity=cap,
                           messages=[dict(role="user", content=prompt+facts+ending)], reuse=False)


def prompt_text(messages):
    return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages)+"<|im_start|>assistant\n"


def token_info(tok, row):
    text = prompt_text(row["messages"])
    enc = tok.encode(text, add_special_tokens=False)
    info = dict(tokens=len(enc.ids))
    if row["task"] == "lookup":
        start = text.index(row["expected"])
        end = start + len(row["expected"])
        indexes = [i for i, (lo, hi) in enumerate(enc.offsets) if hi > start and lo < end]
        assert indexes and text.count(row["expected"]) == 1
        info.update(first=indexes[0], distance=len(enc.ids)-indexes[-1]-1,
                    value_tokens=enc.ids[indexes[0]:indexes[-1]+1])
    return info


def matched(tok, design):
    shorter = {r["group_id"]: r for r in design if r["variant"] == "k3"}
    for r in design:
        v, lang = r["variant"], r["lang"]
        if v not in ("H1Q1", "H1Q2", "k3", "k4"):
            continue
        old = {"H1Q1":"question_long", "H1Q2":"direct_short"}.get(v,v)
        info = token_info(tok, r)
        base = dict(**r, previous=r["case_id"], token_info=info)
        yield {**base, "variant":old, "reuse":True}
        if v == "k3":
            continue
        prompt = r["messages"][-1]["content"]
        if v == "k4":
            variant = "gap"
            triple = shorter[r["group_id"]]
            assert triple["expected"] == r["expected"] and triple["target"] == r["target"]
            extra, = set(r["source"])-set(triple["source"])
            remove = extra+"="+r["source"][extra]
            assert prompt.count(remove) == 1
            base.update(source=triple["source"], k=3, slot=triple["slot"])
            candidates = [prompt.replace(remove, note) for note in EMPTY[lang]]
        else:
            variant = "direct_long" if v == "H1Q1" else "question_short"
            old_q = TEXT[lang]["P"+v[-1]]["query"].format(key=r["target"])
            assert prompt.endswith(old_q)
            candidates = [prompt.removesuffix(old_q)+QUERIES[lang][variant].format(r["target"])]
        for new in candidates:
            row = {**base, "reuse":False, "variant":variant, "case_id":r["origin"]+"-"+variant,
                   "messages":[*r["messages"][:-1], dict(role="user",content=new)]}
            if token_info(tok, row) == info:
                yield row
                break
        else:
            raise ValueError((r["case_id"], info, prompt))


def build(tok):
    first = list(instructions())+list(notices())
    second = list(matched(tok, read_rows(E2/"cases/design.jsonl")))
    assert Counter(r["task"] for r in first) == {"instruction":480, "long":48}
    assert Counter(r["task"] for r in second) == {"changed":1056, "unchanged":1056, "lookup":216}
    assert sum(r["reuse"] for r in first)==60 and sum(r["reuse"] for r in second)==1200
    assert len({r["case_id"] for r in first+second}) == len(first+second)
    assert len({tuple(norm(m["content"]) for m in r["messages"]) for r in first+second}) == len(first+second)
    for r in first+second:
        assert token_info(tok,r)["tokens"]+(128 if r["task"]=="long" else 64) <= 1024
    return first, second


def audit(folder, rows):
    control()
    # Repeated histories and known source sentences are intentional. Check the new
    # prompts, every full source and reference against legacy and packed turns.
    new = [r for r in rows if not r["reuse"]]
    scanner = Audit(new)
    for records in (legacy(), packed(Path("out/v3-short/20261221-p1/s2"))):
        for entry in records:
            scanner.check(*entry)
    scanner.write(folder/"overlap.csv")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, nargs="?", default=ROOT)
    p.add_argument("--audit", action="store_true")
    args = p.parse_args()
    tok = Tokenizer.from_file(str(TOKENIZER))
    first, second = build(tok)
    dest = args.folder/"cases"
    dest.mkdir(parents=True)
    for key, cases in [("keep",first),("matched",second)]:
        save_rows(dest/f"{key}.jsonl", cases)
        print(key, len(cases), "reused", sum(r["reuse"] for r in cases), flush=True)
    if args.audit:
        audit(args.folder, first+second)
