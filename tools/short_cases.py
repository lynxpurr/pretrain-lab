"""Build the development-only short-answer suite. No blind prompts are materialized."""
import argparse
import json
from pathlib import Path
import random
import re

TASKS = ("copy", "lookup", "changed", "unchanged")
# Family, entity bank, copy, lookup, history, acknowledgement, update, query
FAMILIES = [
    ("zh_kites", "鹤 鸢 蝶 鲤 鹭 鸥 燕 雁",
     "风筝展的签号是{v}。请抄下签号，不要加任何字。",
     "风筝签号表为{table}。只给出「{key}」的签号。",
     "请记下参展风筝和签号。{table}。", "签号表已记下。",
     "{key}的签号换成{v}。", "请只写{target}现在的签号。"),
    ("zh_cast", "阿澜 乔安 云姨 乐叔 小瑶 以冬 何婶 星哥",
     "剧团发给演员的胸牌写着【{v}】。只发胸牌上的内容。",
     "按剧团胸牌名单（{table}），{key}佩戴哪块？答案只含牌号。",
     "演员今天的胸牌登记如下，{table}。", "我会按这份登记表查询。",
     "给{key}重发胸牌{v}。", "查询{target}的牌号，只要牌号本身。"),
    ("zh_sheet", "微光 春雷 沙丘 远山 海浪 星河 萤火 白露",
     "曲谱条码 {v}。原样返回条码，不作说明。",
     "乐谱目录中，{table}。提取《{key}》的条码，仅输出该值。",
     "我按曲名整理了条码。{table}。", "曲目和条码已登记。",
     "更正《{key}》的条码为 {v}。", "《{target}》的条码是什么？只回条码。"),
    ("zh_pottery", "青瓷 釉陶 粗陶 彩瓷 石器 茶具 花器 陶板",
     "展品标签上的一串字符为 {v}，仅复制这串字符。",
     "展签清单（{table}）。查找{key}的展签，只输出展签号。",
     "陶艺馆的分类展签是{table}。请保留这些信息。", "好的，展签信息已记录。",
     "把{key}的展签改为{v}。", "当前{target}的展签号？只填编号。"),
    ("en_trail", "Fern Hazel Oak Pine Reed Maple Ash Elm",
     "A trail marker reads {v}. Copy just the marker code.",
     "Trail guide: {table}. Return only the code for {key}.",
     "Here are the trail markers. {table}. Remember them.", "I have the trail list.",
     "The marker for {key} is now {v}. ", "What is the code for {target}? Code only."),
    ("en_kitchen", "Basil Juniper Sage Dill Cumin Mint Clove Thyme",
     "The spice jar has label {v}. Write the label alone.",
     "Jar labels are {table}. Supply the label of {key} without commentary.",
     "My spice labels are {table}.", "I have recorded the jar labels.",
     "Relabel {key} as {v}. ", "Give the current label on {target} and nothing else."),
    ("en_racing", "Tory Byron Theo Joelle Cory Adele Nina Mika",
     "Race bib {v} is ready. Repeat the bib ID with no extra text.",
     "Racing roster: {table}. Which bib belongs to {key}? Output only its ID.",
     "Remember the bibs assigned to these runners: {table}.", "The roster is noted.",
     "Reassign {key} to bib {v}. ", "Reply with just the bib ID for {target}."),
    ("en_gallery", "Tide Echo Dusk Dawn Drift Fog Mirage Stream",
     "Transcribe the exhibit tag <{v}>. Omit brackets and all other text.",
     "In the catalogue, {table}. Extract just the tag of the work called {key}.",
     "Use these painting tags for my next question: {table}.", "I have the catalogue.",
     "Replace the tag on {key} with {v}. ", "For {target}, print its tag alone."),
]
PILOT = [
    ("zh_pilot", "鲸鱼 海豚 海豹 水母 章鱼 海星",
     "请直接输出票根上的 {v}，不要说明。", "水族馆票根如下，{table}。{key}票根？只写代号。",
     "记录票根，{table}。", "我记好了票根。", "{key}换成{v}。", "仅报{target}的票根代号。"),
    ("en_pilot", "Ivy Iris Holly Violet Lily Lilybell",
     "Write {v} and stop.", "Plant pots: {table}. Which ID goes with {key}? Only the ID.",
     "The garden pots are marked {table}.", "I noted the pots.", "Give {key} pot {v}. ",
     "Identify the pot of {target} with the ID alone."),
]
RESERVED = ["zh_cable", "zh_ferry", "zh_sky", "zh_post", "en_orchestra",
            "en_rail", "en_carving", "en_seating"]
TRAIN_DOMAINS = ["ink", "robots", "lockers", "workshop", "tiles", "crates"]


def save_rows(path, rows):
    with path.open("x", encoding="utf-8") as f:
        for r in rows:
            print(json.dumps(r, ensure_ascii=False), file=f)


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def code(rng, style, used):
    for _ in range(2000):
        n = [3,4,5,4,6,8][style]
        if style < 3:
            s = "".join(rng.choices("0123456789", k=n))
            if style==1:
                s = "0"+s[1:]
        else:
            s = "".join(rng.choice("ABCDEFGHKMNPRSTWX" if j%2==0 else "0123456789")
                        for j in range(n))
        if s not in used:
            used.add(s)
            return s
    raise RuntimeError("unique code space exhausted")


def generate(families, seed, per_family, used):
    rng = random.Random(seed)
    for f, spec in enumerate(families):
        family, bank, copy, lookup, intro, ack, change, question = spec
        lang = family[:2]
        sep = "，" if lang=="zh" else ", "
        def render(items):
            return sep.join(k+"="+v for k,v in items)
        for i in range(per_family):
            group = f"{family}-{i:02d}"
            names = rng.sample(bank.split(), 6)
            style = (i + f) % 6
            values = [code(rng,style,used) for _ in range(8)]
            a, b = names[:2]
            slot = (i//2 + f)%2
            changed, kept = ((a,b) if slot==0 else (b,a))
            old = {a:values[0], b:values[1]}
            new = values[2]
            order = [a,b][::(-1)**(i%2)]
            history = intro.format(table=render([(k,old[k]) for k in order]))
            record = change.format(key=changed,v=new)
            table = dict(zip(names[2:], values[3:7]))
            j = (i+f)%4
            key = names[j+2]
            for task in TASKS:
                messages = []
                if task=="copy":
                    prompt, expected, target = copy.format(v=values[7]),values[7],""
                    source = {"literal":expected}
                elif task=="lookup":
                    prompt = lookup.format(table=render(table.items()),key=key)
                    expected, target, source = table[key],key,table
                else:
                    target = changed if task=="changed" else kept
                    prompt = record+question.format(target=target)
                    messages = [dict(role="user",content=history),dict(role="assistant",content=ack)]
                    expected = new if target==changed else old[target]
                    source = dict(history=old,change={changed:new})
                messages.append(dict(role="user",content=prompt))
                yield dict(family_id=family,group_id=group,case_id=group+"-"+task,
                           lang=lang, task=task,target=target,source=source,messages=messages,
                           expected=expected)


def validate(rows):
    assert len(set(r["case_id"] for r in rows)) == len(rows)
    groups = {}
    for r in rows:
        groups.setdefault(r["group_id"],{})[r["task"]]=r
    assert len(groups)*4 == len(rows)
    for group in groups.values():
        assert set(group)==set(TASKS)
        a,b=group["changed"],group["unchanged"]
        assert a["messages"][:-1]==b["messages"][:-1] and a["source"]==b["source"]
        initial=a["source"]["history"]
        delta=a["source"]["change"]
        assert a["target"] in delta and b["target"] not in delta
        assert a["expected"]==delta[a["target"]] and b["expected"]==initial[b["target"]]
        assert a["messages"][-1]["content"].endswith(b["messages"][-1]["content"].rsplit(b['target'],1)[-1])
        q=b["messages"][-1]["content"]
        assert q.replace(b["target"],a["target"])==a["messages"][-1]["content"]
        assert b["expected"] not in q and b["expected"] in b["messages"][0]["content"]
        lookup,copy=group["lookup"],group["copy"]
        assert lookup["expected"]==lookup["source"][lookup["target"]]
        assert copy["expected"]==copy["source"]["literal"]
        assert len(set([*initial.values(),*delta.values(),*lookup["source"].values(),copy["expected"]]))==8
        assert all(re.fullmatch("[A-Z0-9]+", c["expected"]) for c in group.values())


def main(dest):
    dest.mkdir(parents=True,exist_ok=True)
    used=set()
    for name,fams,seed,n in [("pilot",PILOT,97521,8),("dev",FAMILIES,236019,12)]:
        rows=list(generate(fams,seed,n,used))
        validate(rows)
        save_rows(dest/f"{name}.jsonl",rows)
    plan = {"dev":[s[0] for s in FAMILIES],"pilot":[s[0] for s in PILOT],
            "blind_reserved":RESERVED,"training_domains":TRAIN_DOMAINS,
            "pilot_seed":97521,"dev_seed":236019}
    (dest/"families.json").write_text(json.dumps(plan,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path)
    main(p.parse_args().dest)
