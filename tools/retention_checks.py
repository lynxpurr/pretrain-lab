"""Observable F16 properties and anonymous review selection. No trained scorer."""
import re

from retention_sources import key, require

HAN = re.compile("[一-鿿]")
LATIN = re.compile("[A-Za-z]")
NEG = {
    "zh": re.compile("[没不未无勿别]"),
    "en": re.compile(r"\b(?:no|not|never|none|cannot|without)\b|n['’]t\b", re.I),
}
TIME = {
    "zh": ("明天","昨天","今天","昨晚","上周","周一"),
    "en": ("today","yesterday","tomorrow","on friday","every week","last week","on monday"),
}


def normalized(text):
    return re.sub(r"[\W_]+", "", text.casefold())


def prompt(row):
    msg, = row["messages"]
    require(msg["role"] == "user", "expected one user turn")
    return msg["content"]


def identity(r):
    return key([prompt(r), r.get("reference",""), r["answer"], r["stop"]])


def translation(r):
    lang = r["lang"]
    ans = r["answer"].strip()
    name = r["name"]
    body = ans.replace(name,"")
    expected, other = (HAN,LATIN) if lang == "zh" else (LATIN,HAN)
    digits = re.findall("[0-9]+",ans)
    ended = r["stop"] in ("im_end","eos")
    src, ref, output = map(normalized, (r["source"],r["reference"],ans))
    require(src and ref and src != ref, "malformed translation source")
    echo, copied = src == output, src in output
    command = normalized(prompt(r).split("\n")[0]) in output
    entity = bool(re.search(r"(?<![a-zA-Z0-9])"+re.escape(name)+r"(?![a-zA-Z0-9])",ans))
    number = str(r["number"]) in digits
    literal = entity and number
    direction = bool(expected.search(body) and not other.search(body))
    negative = bool(r["negative"])
    neg_mark = bool(NEG[lang].search(body))
    time = r.get("time_target") or next((t for t in TIME[lang] if t in r["reference"].lower()), "")
    keeps_time = bool(time) and time.lower() in body.lower()
    # A broad inspection screen admits mixed-language answers and extra numerals.
    wide = ended and name in ans and number and bool(expected.search(body)) and not echo
    clean = ended and literal and not copied and not command
    directed = clean and direction
    joint = directed and digits == [str(r["number"])] and negative == neg_mark
    proxy = joint and (not time or keeps_time)
    return dict(ended=ended, name=entity, number=number, literal=literal,
                ended_literal=ended and literal, source_echo=echo, source_in_answer=copied,
                command=command, target_present=bool(expected.search(body)), direction=direction,
                clean=clean, directed=directed, negative=negative, negative_mark=negative and neg_mark,
                negative_joint=negative and joint, timed=bool(time), time_word=keeps_time,
                joint=joint, proxy=proxy, reference=ended and output==ref, wide=wide)


def notice(r):
    text = r["answer"].strip()
    zh = r["lang"] == "zh"
    month = int(r.get("month",11)) if zh else {"May":5,"October":10,"November":11}[
        r.get("month_en", "November" if "month" not in r else "May")]
    month_word = {5:"May",10:"October",11:"November"}.get(month)
    date = (rf"(?<!\d)0?{month}\s*月\s*0?{{}}[日号]" if zh else
            rf"\b{month_word}\s+0?{{}}(?:st|nd|rd|th)?\b")
    day, cap = r["day"], r["capacity"]
    due = r["deadline"] if r.get("facts",3) == 3 else None
    require(day != due and re.search(date.format(day), prompt(r), re.I), "notice date mismatch")
    if due is not None:
        require(re.search(date.format(due), prompt(r), re.I), "notice deadline mismatch")
    numbers = {int(n) for n in re.findall("[0-9]+",text)}
    need = {day,cap} | ({due} if due is not None else set())
    ended = r["stop"] in ("im_end","eos")
    wide = ended and need <= numbers
    relevant = [p for p in re.split(r"[。！？.!?，,;；\n]+",text) if p.strip()]
    action = (r"举办|举行|开课|开始|活动时间|定于" if zh else
              r"\b(?:join|held|scheduled|takes? place|begins?|starts?|meet|event date|welcome)\b")
    closing = (r"截止|截至|最迟|报名前|报名时间至" if zh else
               r"\b(?:clos(?:es?|ing|ed)|deadline|register by|sign up by|registration ends?)\b")
    capacity = (rf"(?<!\d)0?{cap}\s*(?:个?名额|人|位)" if zh else
                rf"\b0?{cap}\s+(?:places|participants|people|attendees|seats|spots)\b")

    def bound(d, deadline):
        if d is None:
            return False
        for part in relevant:
            if not re.search(date.format(d),part,re.I):
                continue
            other = day if deadline else due
            if other and re.search(date.format(other),part,re.I):
                continue
            close = bool(re.search(closing,part,re.I))
            act = bool(re.search(action,part,re.I))
            if deadline and close and not act:
                return True
            if not deadline and not close and (act or r["event"].lower() in part.lower()):
                return True
        return False

    is_d1 = r["pool"].startswith("d1_")
    lo = r.get("lo",4 if is_d1 else 3)
    hi = r.get("hi",4 if is_d1 else 5)
    sentences = sum(bool(s.strip()) for s in re.split(r"[。！？.!?]+",text))
    syntax = lo <= sentences <= hi
    script = len(HAN.findall(text)) - len(LATIN.findall(text))
    language = script > 0 if zh else script < 0
    command = (normalized(prompt(r)) in normalized(text) or bool(re.search(
        r"写一则|请写|给出一条准备建议|加一条.*建议|只写|"
        r"\b(?:write (?:a|an)|include (?:all|both|these)|four[- ]sentence notice|"
        r"give (?:one|a) (?:practical )?(?:preparation )?tip|do not invent facts|"
        r"keep the digits|sentence[s]? (?:one|two|three|four))\b", text,re.I)))
    advice = (r"(?:请|记得|建议|务必|不要忘记).{0,14}(?:携带|带好|带上|提前|准备好|检查|穿好|阅读|确认)" if zh else
              r"\b(?:bring|pack|wear|carry|read|review|check|prepare|arrive)\s+(?!one tip\b)[a-z0-9]")
    prepared = bool(re.search(advice,text,re.I))
    capacity_unit = bool(re.search(capacity,text,re.I))
    day_bound, due_bound = bound(day,False), bound(due,True)
    dates = bool(re.search(date.format(day),text,re.I)) and (
        due is None or bool(re.search(date.format(due),text,re.I)))
    role = day_bound and capacity_unit and (due is None or due_bound)
    clean = wide and language and not command
    factual = clean and role and not (numbers-need-{month})
    return dict(ended=ended, language=language, literals=need<=numbers, dates=dates,
                capacity=cap in numbers, capacity_unit=capacity_unit, day_bound=day_bound,
                needs_deadline=due is not None, deadline_bound=due_bound, role=role,
                advice=prepared, sentences=syntax, command=command, extra_number=bool(numbers-need-{month}),
                wide=wide, clean=clean, factual=factual, proxy=factual and prepared and syntax)


def checks(r):
    raw = translation(r) if r["task"] == "translate" else notice(r)
    return {k:int(v) for k,v in raw.items()}


def screen(records):
    """Deduplicate by actual task, answer and stop. Do not leak an arm or legacy verdict."""
    pending = {}
    for r in records:
        m = checks(r)
        if r["prior"] != "not_reviewed" or not (m["wide"] or r.get("item_pass") or
                r.get("marks",{}).get("rule_pass")):
            continue
        uid = identity(r)
        item = dict(uid=uid, task=r["task"], question=prompt(r), reference=r.get("reference",""),
                    answer=r["answer"], stop=r["stop"])
        require(pending.setdefault(uid,item) == item, "anonymous key collision")
    return [pending[k] for k in sorted(pending)]
