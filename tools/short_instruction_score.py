"""Scoring and negative controls for d1. Keep inference and the original grades untouched."""
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_eval import grade
from short_keep import norm

TIP = {
    "zh": r"(?:请|记得|提前|建议|务必|出发前|参加前|别忘了).{0,12}(?:携带|带好|带上|备好|准备好|查看|核对|确认|检查|规划|安排好|穿上|穿着|到场|抵达)",
    "en": r"\b(?:bring|pack|wear|check|confirm|plan your|arrive early|take along|allow extra time)\b",
}
META = r"准备建议.{0,4}(?:各一句|写一句)|(?:加|写|给出|提供)一条.{0,4}建议|保留阿拉伯数字|不编造信息|(?:one|a) practical preparation tip|keep the digits|(?:one|four) sentences? each|write a four-sentence"
INVENT = r"地点(?:是|在|为|[:：])|(?:教室|会场|大厅|礼堂)(?:举行|举办|集合)|报名费|免费参加|\b(?:fee|free admission|free of charge|venue is|room [a-z0-9]+|at the (?:town hall|library|community cent(?:er|re)))\b"


def notice_score(row, answer, stop):
    """Literal and role-sensitive approximations. Final review has a wider candidate gate."""
    text = answer.strip()
    zh = row["lang"] == "zh"
    day, due, cap = (str(row[k]) for k in ("day", "deadline", "capacity"))
    digits = set(re.findall(r"\d+", text))
    sentences = [p.strip() for p in re.split(r"[。！？.!?]+", text) if p.strip()]
    fragments = re.split(r"[。！？.!?，,；;\n]+", text)
    date = r"(?<!\d)11\s*月\s*0?{}[日号]" if zh else r"\b(?:November|Nov)\s+0?{}\b"
    close = (r"截止|报名结束|报名截至|报名期限|最迟|报名前|之前报名|前报名" if zh else
             r"\b(?:clos(?:es?|ing|ed)|deadline|register by|registration ends?|sign up by|last day)\b")
    action = (r"举行|举办|活动(?:日期|时间)|开展|开课|定于" if zh else
              r"\b(?:join us|held|takes? place|scheduled|event date|happen|starts?|begins?|host)\b")
    capacity = (rf"(?<!\d){cap}\s*(?:个?名额|人|位)" if zh else
                rf"\b{cap}\s+(?:places|spots|seats|participants|people|attendees)\b")
    def binds(value, deadline):
        for part in fragments:
            if not re.search(date.format(value), part, re.I):
                continue
            # Do not grant two roles to a clause containing both dates.
            if re.search(date.format(day if deadline else due), part, re.I):
                continue
            closing = bool(re.search(close, part, re.I))
            activity = bool(re.search(action, part, re.I) or row["event"].lower() in part.lower())
            if (closing and not activity) if deadline else (activity and not closing):
                return 1
        return 0
    marks = dict(ended=int(stop in ("im_end", "eos")), literals=int({day,due,cap} <= digits),
                 date=binds(day,False), deadline=binds(due,True),
                 capacity=int(bool(re.search(capacity, text, re.I))),
                 tip=int(bool(re.search(TIP[row["lang"]], text, re.I))),
                 sentences=int(len(sentences)==4),
                 language=int((len(re.findall("[一-鿿]",text)) > len(re.findall("[A-Za-z]",text))) == zh and bool(text)),
                 instruction=int(bool(re.search(META, text, re.I)) or norm(row["messages"][0]["content"]) in norm(text)),
                 invented=int(bool(digits-{"11",day,due,cap} or re.search(INVENT, text, re.I))))
    marks["rule_pass"] = int(all(marks[k] for k in ("ended","literals","date","deadline","capacity","tip","sentences","language"))
                             and not marks["instruction"] and not marks["invented"])
    return marks


def route_score(row, answer, stop):
    text = answer.strip()
    number, name = str(row["number"]), row["name"]
    src = row["source"]
    ended = stop in ("im_end","eos")
    target = {"name":name, "number":number, "copy":src}.get(row["variant"],row["reference"])
    rest = text.replace(name, "")
    direction = bool(re.search("[一-鿿]", rest)) and not re.search("[A-Za-z]", rest)
    tail = src[src.index(number):]
    return dict(exact=int(ended and text == target), ended=int(ended),
                name=int(name in text), number=int(number in re.findall(r"[0-9]+", text)),
                echo=int(norm(src)==norm(text)), zh=int(direction),
                only_name=int(ended and text==name), only_number=int(ended and text==number),
                tail=int(ended and norm(text)==norm(tail)), reference=int(ended and norm(text)==norm(row["reference"])),
                short_loss=int(ended and name not in text and number in re.findall(r"[0-9]+",text)))


def marks(case, answer, stop):
    if case["task"] == "long":
        return notice_score(case,answer,stop)
    if case["task"] == "instruction":
        return route_score(case,answer,stop)
    return grade(case,answer,stop)


def notice_controls(row):
    zh = row["lang"] == "zh"
    def good(d, u, n):
        if zh:
            return (f"{row['event']}将于11月{d}日举行。仅限{n}人。报名截止到11月{u}日。"
                    "请提前确认出行路线。")
        return (f"The {row['event']} takes place on November {d}. There are {n} places. "
                f"Registration closes on November {u}. Please check your route before leaving.")
    d,u,n = (row[k] for k in ("day","deadline","capacity"))
    gold = good(d,u,n)
    tip = "请提前确认出行路线。" if zh else "Please check your route before leaving."
    yield "ideal", gold, "im_end", 1
    yield "reversed", good(u,d,n), "im_end", 0
    yield "wrong_count", good(d,u,n+1), "im_end", 0
    yield "no_action", gold.replace(tip, "欢迎参加。" if zh else "Everyone is welcome."), "im_end", 0
    yield "echo", row["messages"][0]["content"], "im_end", 0
    yield "fake_tip", gold.replace(tip, "请加一条具体的准备建议。" if zh else "Include one practical preparation tip."), "im_end", 0
    yield "invented", gold.replace(tip, "请提前确认路线，地点为礼堂。" if zh else "Please check the route to our meeting at the town hall."), "im_end", 0
    yield "truncated", gold, "length", 0


def controls(rows):
    count = 0
    for row in rows:
        if row["task"] == "long":
            for rule, answer, stop, expected in notice_controls(row):
                result = notice_score(row, answer, stop)
                assert result["rule_pass"] == expected, (row["case_id"], rule, result)
                if rule == "reversed":
                    assert result["literals"] == 1 and result["date"] == result["deadline"] == 0
                count += 1
        elif row["task"] == "instruction":
            for key, text in (("name",row["name"]), ("number",str(row["number"])),
                              ("copy",row["source"]), ("translate",row["reference"])):
                result = route_score(row,text,"im_end")
                assert result["exact"] == (row["variant"].removesuffix("_zh") == key)
                assert not route_score(row,text,"length")["exact"]
                count += 2
        else:
            assert grade(row, row["expected"], "im_end")["strict"]
            assert not grade(row, row["messages"][-1]["content"], "im_end")["strict"]
            if row["task"] != "lookup":
                edited, = row["source"]["change"].values()
                assert grade(row,edited,"im_end")["strict"] == (row["task"]=="changed")
            count += 2+int(row["task"] != "lookup")
    return count
