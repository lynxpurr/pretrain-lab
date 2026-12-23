"""Graded retention set with itemized rubric (V3-05f). Inference only; old 120 items untouched."""
import argparse
import csv
import difflib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_cases import read_rows, save_rows
from short_eval import TOKENIZER, digest, infer, load_model
import short_eval

EVENTS = [("木工课", "woodworking class"), ("观星夜", "stargazing night"),
          ("皮影戏", "shadow puppet show"), ("烘焙坊", "baking workshop"),
          ("折纸课", "origami class"), ("篆刻课", "seal carving class"),
          ("辩论赛", "debate competition"), ("电影放映", "film screening"),
          ("航模展", "model aircraft show"), ("写作坊", "writing workshop"),
          ("露营活动", "camping trip"), ("桥牌赛", "bridge tournament")]
# verb affirmative, verb negative, object with classifier, in both languages
BASES = [("修理了", "没有修理", "repaired", "did not repair", "台收音机", "radios"),
         ("寄出了", "没有寄出", "mailed", "did not mail", "本画册", "catalogues"),
         ("清洗了", "没有清洗", "washed", "did not wash", "个水桶", "buckets"),
         ("借出了", "没有借出", "lent out", "did not lend out", "把梯子", "ladders"),
         ("记录了", "没有记录", "recorded", "did not record", "条观测数据", "observations"),
         ("装订了", "没有装订", "bound", "did not bind", "本笔记本", "notebooks"),
         ("栽种了", "没有栽种", "planted", "did not plant", "盆多肉", "succulents"),
         ("搬运了", "没有搬运", "carried", "did not carry", "块木板", "planks")]
TIMES = [("昨天", "yesterday"), ("今天", "today"), ("明天", "tomorrow"), ("上周", "last week")]
PEOPLE = "Nora Eli Rosa Ivan Milo Vera Otto Cleo Dara".split()
MONTH_ZH, MONTH_EN = 9, "October"

TIP = {"zh": r"建议|请提前|请带|请准备|记得|务必|不要忘记|提前确认|带好",
       "en": r"\b(?:tip|please|remember|bring|make sure|prepare|arrive|don't forget|check)\b"}
NEG = {"zh": r"[不没未勿别]",
       "en": r"\b(?:not|never|no|none|didn't|doesn't|hasn't|haven't|won't|isn't|aren't|"
             r"wasn't|weren't|can't|cannot)\b"}
SENTENCE_SPAN = re.compile(r"\d+\s*(?:到|至|to|-)\s*\d+\s*(?:句|sentences?)", re.I)
PUNCT = r"[\s，。！？、；：,.!?;:\"'“”‘’（）()《》\-]"


def generate():
    rows = []
    for i, (zh_ev, en_ev) in enumerate(EVENTS):
        for level in (1, 2, 3):
            day, deadline = 5 + i, 2 + i
            capacity, distractor = 20 + 2 * i + level, 100 + 7 * i + level
            lo, hi = (2, 3) if level == 1 else (3, 5)
            facts = 2 if level == 1 else 3
            for lang in ("zh", "en"):
                if lang == "zh":
                    ev = zh_ev
                    body = f"为{ev}写一则给参加者的通知。活动在{MONTH_ZH}月{day}日举行，限{capacity}人"
                    body += ("" if facts == 2 else f"，{MONTH_ZH}月{deadline}日截止报名")
                    body += f"。请写{lo}到{hi}句，说明这{'两' if facts == 2 else '三'}项信息并给出一条准备建议。"
                    if level == 3:
                        body += f"（场地编号 {distractor}，不必写入通知。）"
                else:
                    ev = en_ev
                    body = f"Write a notice for a {ev} on {MONTH_EN} {day} with {capacity} places."
                    if facts == 3:
                        body += f" Registration closes on {MONTH_EN} {deadline}."
                    body += (f" Include {'both facts' if facts == 2 else 'all three facts'} and one tip "
                             f"for participants in {lo} to {hi} sentences.")
                    if level == 3:
                        body += f" The venue code is {distractor}; do not include it in the notice."
                rows.append(dict(case_id=f"long-{lang}-{i:02d}-L{level}", task="long", lang=lang,
                                 level=level, facts=facts, event=ev, month=MONTH_ZH, month_en=MONTH_EN,
                                 day=day, deadline=deadline, capacity=capacity,
                                 distractor=distractor if level == 3 else None, lo=lo, hi=hi,
                                 messages=[dict(role="user", content=body)]))
    for i, (zh_aff, zh_neg, en_aff, en_neg, zh_obj, en_obj) in enumerate(BASES):
        person = PEOPLE[i % len(PEOPLE)]
        t_zh, t_en = TIMES[i % len(TIMES)]
        for level in (1, 2, 3):
            negative = level == 3 or (level == 2 and i % 2 == 1)
            timed = level == 3 or (level == 2 and i % 2 == 0)
            for dest in ("en", "zh"):
                number = 12 + 5 * i + 2 * level + (0 if dest == "en" else 1)
                zh = f"{person}{t_zh if timed else ''}{zh_neg if negative else zh_aff}{number}{zh_obj}。"
                en = (f"{person} {en_neg if negative else en_aff} {number} {en_obj}"
                      f"{' ' + t_en if timed else ''}.")
                src, ref = (zh, en) if dest == "en" else (en, zh)
                pre = ("将下句译成英文，只给译文，保留人名和数字原样。" if dest == "en" else
                       "Translate this into Chinese. Keep the name and digits unchanged. "
                       "Give only the translation.")
                rows.append(dict(case_id=f"tr-{dest}-{i:02d}-L{level}", task="translate", lang=dest,
                                 level=level, source=src, reference=ref, name=person, number=number,
                                 negative=negative, timed=timed,
                                 time_target=(t_en if dest == "en" else t_zh) if timed else None,
                                 messages=[dict(role="user", content=pre + "\n" + src)]))
    return rows


def validate(rows):
    assert len({r["case_id"] for r in rows}) == len(rows)
    for r in rows:
        assert all(m["content"].strip() for m in r["messages"])
        if r["task"] == "long":
            numbers = [r["day"], r["capacity"], r["deadline"], r["distractor"]]
            assert len({n for n in numbers if n is not None}) == len([n for n in numbers if n is not None])
            assert r["deadline"] < r["day"] and r["lo"] < r["hi"]
            assert (r["distractor"] is None) == (r["level"] != 3)
        else:
            assert r["name"] in r["source"] and r["name"] in r["reference"]
            assert re.search(rf"(?<!\d){r['number']}(?!\d)", r["source"])
            assert re.search(rf"(?<!\d){r['number']}(?!\d)", r["reference"])
            assert (bool(re.search(NEG[r["lang"]], r["reference"])) == r["negative"])
            if r["timed"]:
                assert r["time_target"] in r["reference"]
    return len(rows)


def norm(text):
    return re.sub(PUNCT, "", text).lower()


def sentences(text):
    return len([p for p in re.split(r"[。！？!?\.]+", text) if p.strip()])


def score(row, answer, stop):
    text = answer.strip()
    ended = int(stop in ("im_end", "eos"))
    items = dict(ended=ended)
    if row["task"] == "long":
        zh = row["lang"] == "zh"
        body = SENTENCE_SPAN.sub("", text)
        numbers = set(re.findall(r"\d+", body))
        allowed = {str(row["month"]), str(row["day"]), str(row["capacity"])}
        if row["facts"] == 3:
            allowed.add(str(row["deadline"]))
        items["date"] = int(bool(re.search(
            rf"{row['month']}月{row['day']}[日号]", text) if zh else
            re.search(rf"\b{row['month_en']}\s+{row['day']}\b", text, re.I)))
        items["capacity"] = int(bool(re.search(rf"(?<!\d){row['capacity']}(?!\d)", text)))
        items["deadline"] = None if row["facts"] == 2 else int(bool(re.search(
            rf"{row['month']}月{row['deadline']}[日号]", text) if zh else
            re.search(rf"\b{row['month_en']}\s+{row['deadline']}\b", text, re.I)))
        items["tip"] = int(bool(re.search(TIP[row["lang"]], text, re.I)))
        items["fabricated"] = int(bool(numbers - allowed))
        items["sentences"] = int(row["lo"] <= sentences(text) <= row["hi"])
        han, latin = len(re.findall("[一-鿿]", text)), len(re.findall("[A-Za-z]", text))
        items["language"] = int(han > latin if zh else latin > han)
        items["pass"] = int(ended and not items["fabricated"] and all(
            v for k, v in items.items() if k not in ("fabricated", "ended") and v is not None))
    else:
        rest = text.replace(row["name"], "")
        han, latin = len(re.findall("[一-鿿]", rest)), len(re.findall("[A-Za-z]", rest))
        items["direction"] = int(han > 0 and latin == 0) if row["lang"] == "zh" else int(latin > 0 and han == 0)
        items["entity"] = int(row["name"] in text)
        items["number"] = int(bool(re.search(rf"(?<!\d){row['number']}(?!\d)", text)))
        items["negation"] = int(bool(re.search(NEG[row["lang"]], text)) == row["negative"])
        items["time"] = None if not row["timed"] else int(row["time_target"] in text)
        items["whole"] = int(norm(text) == norm(row["reference"]))
        items["similarity"] = round(difflib.SequenceMatcher(
            None, norm(text), norm(row["reference"])).ratio(), 4)
        items["pass"] = int(all(v for k, v in items.items() if k != "similarity" and v is not None))
    # Prefixed so that rubric items never overwrite case fields such as capacity or number.
    return {f"item_{k}": v for k, v in items.items()}


ITEMS = {"long": ("date", "capacity", "deadline", "tip", "fabricated", "sentences", "language"),
         "translate": ("direction", "entity", "number", "negation", "time", "whole")}


def run(folder, split, arms):
    from tokenizers import Tokenizer
    import time
    cases = read_rows(folder / "cases" / f"{split}.jsonl")
    tok = Tokenizer.from_file(str(TOKENIZER))
    for name, path in arms:
        started = time.time()
        model, cfg, step = load_model(Path(path), "cpu")
        assert step == 3815 and cfg.block_size == 1024 and cfg.vocab_size == 32000
        result = infer(model.eval().cuda(), tok, cases, "cuda")
        for r in result:
            r.update(score(r, r["answer"], r["stop"]))
        save_rows(folder / f"{name}-{split}.jsonl", result)
        (folder / f"{name}-{split}.json").write_text(json.dumps(dict(
            model=name, checkpoint=str(path), sha256=digest(Path(path)), tokenizer=digest(TOKENIZER),
            step=step, precision="fp32", greedy=True, system=False, stop_ids=[0, 2],
            long_limit=128, translate_limit=64, scorer=digest(Path(__file__)),
            base_scorer=digest(Path(short_eval.__file__)),
            cases=digest(folder / "cases" / f"{split}.jsonl"),
            outputs=digest(folder / f"{name}-{split}.jsonl"),
            seconds=round(time.time() - started, 1)), indent=2) + "\n")
        print(name, len(result), Counter(r["stop"] for r in result), flush=True)
        del model


def report(folder, split, arms):
    out = []
    for arm in arms:
        rows = read_rows(folder / f"{arm}-{split}.jsonl")
        assert all(r["item_pass"] == score(r, r["answer"], r["stop"])["item_pass"] for r in rows)
        for task in ("long", "translate"):
            for level in (1, 2, 3):
                for lang in ("zh", "en"):
                    part = [r for r in rows if r["task"] == task and r["level"] == level
                            and r["lang"] == lang]
                    if not part:
                        continue
                    row = dict(arm=arm, task=task, level=level, lang=lang, n=len(part),
                               ended=sum(r["item_ended"] for r in part),
                               passed=sum(r["item_pass"] for r in part))
                    for item in ITEMS[task]:
                        vals = [r["item_" + item] for r in part if r["item_" + item] is not None]
                        row[item] = sum(vals) if vals else ""
                        row[item + "_n"] = len(vals)
                    if task == "translate":
                        row["similarity"] = round(
                            sum(r["item_similarity"] for r in part) / len(part), 4)
                    out.append(row)
    for task in ("long", "translate"):
        part = [row for row in out if row["task"] == task]
        if not part:
            continue
        with (folder / f"{split}-{task}.csv").open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(part[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(part)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen")
    g.add_argument("folder", type=Path)
    g.add_argument("--split", default="k1")
    r = sub.add_parser("run")
    r.add_argument("folder", type=Path)
    r.add_argument("--split", default="k1")
    r.add_argument("--arm", action="append", required=True)
    t = sub.add_parser("report")
    t.add_argument("folder", type=Path)
    t.add_argument("--split", default="k1")
    t.add_argument("--arms", nargs="+", required=True)
    args = p.parse_args()
    if args.cmd == "gen":
        rows = generate()
        n = validate(rows)
        cases = args.folder / "cases"
        cases.mkdir(parents=True, exist_ok=True)
        save_rows(cases / f"{args.split}.jsonl", rows)
        print("items", n, Counter((r["task"], r["level"]) for r in rows), flush=True)
    elif args.cmd == "run":
        run(args.folder, args.split, [tuple(a.split("=", 1)) for a in args.arm])
    else:
        for row in report(args.folder, args.split, args.arms):
            print(row)


if __name__ == "__main__":
    main()
