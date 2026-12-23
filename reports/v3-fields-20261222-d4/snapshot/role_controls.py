"""D4 symbolic bindings and scoring. No checkpoints or tokenizers required."""
from collections import defaultdict
from itertools import product
import re

ROLES = ("A", "B")
DATES = ("day", "deadline")
FIELDS = (*DATES, "capacity")
LANGUAGES = ("zh", "en")
TERMS = {
    "zh": {"day":"举办日", "deadline":"报名截止日", "capacity":"名额"},
    "en": {"day":"event day", "deadline":"registration deadline", "capacity":"places"},
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def opposite(role):
    return {"A":"B", "B":"A"}[role]


def check_values(values):
    fields = tuple(values["A"])
    require(set(values)==set(ROLES) and tuple(values["B"])==fields, "mismatched roles")
    flat = [v for role in ROLES for v in values[role].values()]
    require(len(set(flat))==len(flat), "ambiguous values")
    if fields == FIELDS:
        require(all(re.fullmatch(r"[1-9][0-9]",v) for v in flat), "two-digit fields required")
        days, due, counts = [[int(values[role][f]) for role in ROLES] for f in fields]
        require(max(due)<min(days) and max(days)<=31<min(counts), "illegal August schedule")
    else:
        require(fields==("value",), "invalid fields")
        require(any(all(re.fullmatch(pattern,v) for v in flat)
                    for pattern in (r"[A-Z][a-z]{5}", r"[0-9]{6}")), "mixed or invalid values")


def render(task, unit, values, reverse, swaps, lang):
    """Change binding and order independently. Fixed IDs always refer to roles."""
    check_values(values)
    fields = tuple(values["A"])
    order = ROLES[::-1] if reverse else ROLES
    if task=="event":
        require(fields==FIELDS and len(swaps)==2, "event mapping")
        toggles = dict(zip(DATES,swaps))
    else:
        require(fields==("value",) and len(swaps)==1, "field mapping")
        toggles = {"value":swaps[0]}
    bound = {r:{f:values[opposite(r) if toggles.get(f) else r][f] for f in fields} for r in ROLES}
    check_values(bound)
    zh = lang=="zh"
    if task=="event":
        def line(role):
            return role+": "+", ".join(TERMS[lang][f]+"="+bound[role][f] for f in fields)
        body = ("8月活动表\n" if zh else "August events\n")+"\n".join(line(r) for r in order)
    else:
        body = " | ".join(r+"="+bound[r]["value"] for r in order)
    bits = "".join(str(int(v)) for v in swaps)
    group = f"{task}-{lang}-{unit:02d}-{int(reverse)}-{bits}"
    for role,field in product(ROLES,fields):
        if task=="event":
            noun = TERMS[lang][field]
            q = f"只写{role}的{noun}数字。" if zh else f"Give only the number for {role}'s {noun}."
        else:
            q = f"只写{role}的值。" if zh else f"Give only the value for {role}."
        yield dict(case_id=f"{group}-{role}-{field}", group=group, task=task, unit=unit,
                   lang=lang, reverse=int(reverse), swaps=bits, role=role, field=field,
                   position=order.index(role), bindings=bound, value=bound[role][field],
                   messages=[dict(role="user", content=body+"\n"+q)])


def expand(task, unit, values):
    for lang in LANGUAGES:
        for reverse in (False,True):
            for swaps in product((False,True),repeat=2 if task=="event" else 1):
                yield from render(task,unit,values,reverse,swaps,lang)
        if task!="event":
            for role in ROLES:
                value=values[role]["value"]
                query="只复制这个值。" if lang=="zh" else "Copy only this value."
                gid=f"literal_{task}-{lang}-{unit:02d}-{role}"
                yield dict(case_id=gid, group=gid, task="literal_"+task, unit=unit,
                           lang=lang, role=role, field="value", value=value, position=0,
                           messages=[dict(role="user",content=value+"\n"+query)])


def reference_forms(case):
    """Closed, whole-answer patterns. No number search within prose."""
    if case["task"]!="event":
        return {}
    v,f,lang = case["value"],case["field"],case["lang"]
    zh = lang=="zh"
    if f in DATES:
        full = f"8月{v}日" if zh else f"August {v}"
        short = f"{v}日" if zh else full
    else:
        full = f"{v}人" if zh else f"{v} places"
        short = full
    label=TERMS[lang][f]
    role=case["role"]
    return {"value_with_unit":{full,short},
            "extract":{f"{label}={v}"},
            "labeled":{f"{label}为{full}", f"{role}的{label}为{full}"} if zh else
                      {f"{label} is {full}", f"{role}'s {label} is {full}"}}


def score(row, answer, stop):
    require(stop in ("length","im_end","eos"),"unrecognized termination")
    text=answer.strip()
    body=row["messages"][0]["content"]
    value=row["value"]
    selected=""
    other_date=False
    if stop=="length":
        verdict="cut"
    elif text==value:
        verdict="strict"
        selected=row["role"]
    elif text in (body,body.rsplit("\n",1)[0]):
        verdict="echo"
    elif row["task"].startswith("literal_"):
        verdict="unclassified"
    else:
        r,f=row["role"],row["field"]
        bindings=row["bindings"]
        if text==bindings[opposite(r)][f]:
            verdict="other_role"
            selected=opposite(r)
        elif text in bindings[r].values():
            verdict="other_field"
            other_date=f in DATES and text in (bindings[r][k] for k in DATES)
        elif text in bindings[opposite(r)].values():
            verdict="both_wrong"
        else:
            candidate=text.removesuffix("。").removesuffix(".")
            if row["lang"]=="en":
                candidate=candidate.lower()
            verdict="unclassified"
            for category, forms in reference_forms(row).items():
                if candidate in {s.lower() if row["lang"]=="en" else s for s in forms}:
                    verdict=category
                    break
    return dict(verdict=verdict, ended=int(stop!="length"), strict=int(verdict=="strict"),
                clear=int(verdict in ("strict","value_with_unit","labeled")),
                extract=int(verdict=="extract"), swapped_date=int(other_date),
                selected=selected, echo=int(verdict=="echo"))


def actionable(text):
    """Synthetic controls for concrete preparation actions, not a general advice grader."""
    return bool(re.fullmatch(r"(?:请)?(?:提前确认出行路线|带好笔记本)。?|"
                             r"(?:Please )?(?:[Cc]heck your route in advance|[Bb]ring a notebook)\.?", text.strip()))


def group_by_table(rows):
    cells=defaultdict(list)
    seen=set()
    for r in rows:
        require(r["case_id"] not in seen,"duplicate case")
        seen.add(r["case_id"])
        if not r["task"].startswith("literal_"):
            cells[r["group"]].append(r)
    for group in cells.values():
        fields=FIELDS if group[0]["task"]=="event" else ("value",)
        require([(r["role"],r["field"]) for r in group]==list(product(ROLES,fields)),
                "wrong order or missing query")
        require(all(r["bindings"]==group[0]["bindings"] and
                    r["value"]==r["bindings"][r["role"]][r["field"]] and
                    r["messages"][0]["content"].rsplit("\n",1)[0]==group[0]["messages"][0]["content"].rsplit("\n",1)[0]
                    for r in group),"inconsistent table or gold")
    return cells


def controls(rows):
    """Virtual respondents must fail joint accuracy even when a single answer happens to match."""
    results=[]
    cells=group_by_table(rows)
    for task in ("names","codes","event"):
        tables=[part for part in cells.values() if part[0]["task"]==task]
        if not tables:
            continue
        for rule in ("gold","first","last","always_A","always_B","constant","echo","list","cut"):
            hits=complete=triples=0
            for part in tables:
                marks=[]
                for r in part:
                    f=r["field"]
                    first=ROLES[r["reverse"]]
                    bound=r["bindings"]
                    a,b=(bound[k][f] for k in ROLES)
                    if rule in ("first","last"):
                        key=first if rule=="first" else opposite(first)
                        answer=bound[key]["day" if task=="event" else f]
                    else:
                        answer={"gold":r["value"],"cut":r["value"],"always_A":a,"always_B":b,
                                "constant":bound["A"].get("capacity",a),
                                "echo":r["messages"][0]["content"],"list":a+", "+b}[rule]
                    m=score(r,answer,"length" if rule=="cut" else "im_end")
                    marks.append(m["strict"])
                    require(m["clear"]==m["strict"],"control received diagnostic credit")
                hits+=sum(marks)
                complete+=int(all(marks))
                if task=="event":
                    triples+=int(all(marks[:3]))+int(all(marks[3:]))
            require(complete==(len(tables) if rule=="gold" else 0),"joint control failed")
            if task=="event":
                # An oracle for one fixed activity can answer its own triple, never both.
                count={"gold":2,"always_A":1,"always_B":1}.get(rule,0)
                require(triples==len(tables)*count,"event triple control failed")
            results.append(dict(task=task,rule=rule,tables=len(tables),strict=hits,
                                all_correct=complete,triples=triples if task=="event" else ""))
    return results
