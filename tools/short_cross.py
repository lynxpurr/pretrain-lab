"""Cross-lingual same-source diagnostic (V3-05e). Inference only; the frozen scorer is reused.

One underlying record (entities, values, table order, query target, change operation, factor
levels) is fixed first and then rendered separately in Chinese and English. The two language
variants of a record are one statistical unit and are never pooled as independent samples.
"""
import argparse
import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_cases import TASKS, read_rows, save_rows
from short_eval import TOKENIZER, digest, grade, infer, load_model
import short_eval

SEED = 20261222
BOOT = 10000
STYLES = ("d6", "d8")
WIDTH = {"d6": 6, "d8": 8}
PHRASINGS = ("P1", "P2")
POSITIONS = ("first", "middle", "last")
KS = (2, 3, 4, 6)

# Six new domains. Training domains and blind-reserved families are excluded.
DOMAINS = [
    ("灯具", "Lamp", "台灯 吊灯 壁灯 射灯 落地灯 筒灯 灯带 夜灯",
     "Desk Pendant Wall Spot Floor Tube Strip Night"),
    ("书签", "Bookmark", "枫叶 银杏 白桦 垂柳 山茶 木棉 茉莉 丁香",
     "Ginkgo Birch Willow Camellia Kapok Jasmine Lilac Acacia"),
    ("标本", "Specimen", "蜘蛛 甲虫 蜜蜂 蜻蜓 螳螂 蝉 瓢虫 蚂蚁",
     "Spider Beetle Bee Dragonfly Mantis Cicada Ladybug Ant"),
    ("温室", "Greenhouse", "番茄 黄瓜 茄子 辣椒 芹菜 菠菜 生菜 萝卜",
     "Tomato Cucumber Eggplant Pepper Celery Spinach Lettuce Radish"),
    ("渔具", "Tackle", "鱼钩 浮漂 鱼线 铅坠 鱼竿 抄网 鱼护 钓箱",
     "Hook Bobber Line Sinker Rod Landingnet Creel Tacklebox"),
    ("布料", "Fabric", "棉布 麻布 丝绸 呢绒 牛仔 雪纺 灯芯绒 羊绒",
     "Cotton Linen Silk Wool Denim Chiffon Corduroy Cashmere"),
]

# P1 and P2 are synonymous rewrites with identical information. Neither copies a training prompt.
TEXT = {
    "zh": {
        "P1": dict(history="先记下这两项：{table}。", ack="记下了。",
                   change="把{key}改成{new}。",
                   lookup="{d}清单：{table}。{key}对应的值是什么？只写这个值。",
                   query="{key}现在对应什么值？只写这个值。",
                   copy="原样抄下这段代号 {v}，不要加任何字。"),
        "P2": dict(history="登记如下：{table}。", ack="已登记。",
                   change="{key}改记为{new}。",
                   lookup="{d}登记：{table}。查{key}，只回它的值。",
                   query="查{key}，只回它的值。",
                   copy="只输出这段代号 {v}。"),
    },
    "en": {
        "P1": dict(history="Note these two entries: {table}.", ack="Noted.",
                   change="Change {key} to {new}. ",
                   lookup="{d} list: {table}. What value belongs to {key}? Write that value alone.",
                   query="What value does {key} have now? Write that value alone.",
                   copy="Copy this code {v} exactly, with no other text."),
        "P2": dict(history="Register: {table}.", ack="Registered.",
                   change="Update {key} to {new}. ",
                   lookup="{d} register: {table}. Look up {key} and reply with its value only.",
                   query="Look up {key} and reply with its value only.",
                   copy="Output just this code {v}."),
    },
}


def cells(subset):
    out = []
    for k in KS:
        for pos in POSITIONS:
            if k == 2 and pos == "middle":
                continue
            for ph in PHRASINGS:
                for style in STYLES:
                    out.append((k, pos, ph, style))
    if subset == "pilot":
        return [c for c in out if c[2] == "P1" and c[3] == STYLES[0]]
    if subset != "full":
        raise ValueError(subset)
    return out


def code(rng, style, used, blocked):
    for _ in range(4000):
        s = "".join(rng.choices("0123456789", k=WIDTH[style]))
        if s not in used and s not in blocked:
            used.add(s)
            return s
    raise RuntimeError("code space exhausted")


def blocked_set():
    """Protected tokens and raw text. Values must be absent everywhere; names only from the
    synthetic short-answer units, which are the closest training distribution."""
    tokens, texts, unit_tokens, unit_texts = set(), [], set(), []
    units = Path("out/v3-short/20261221-p1/s2/units.jsonl")
    if units.exists():
        for line in units.read_text().splitlines():
            unit = json.loads(line)
            for conv in unit["conversations"]:
                for _, question, _, value in conv:
                    unit_texts.append(question)
                    unit_tokens.update(re.findall("[A-Za-z0-9]{3,}", question))
                    unit_tokens.add(str(value).upper())
    for path in sorted(Path("reports/v3-replication-20261221-r1/cases").glob("*.jsonl")):
        for case in read_rows(path):
            for m in case["messages"]:
                texts.append(m["content"])
                tokens.update(re.findall("[A-Za-z0-9]{3,}", m["content"]))
            tokens.add(str(case.get("expected", "")).upper())
    from short_audit import legacy
    for _, _, text in legacy():
        texts.append(text)
        tokens.update(re.findall("[A-Za-z0-9]{3,}", text))
    tokens |= unit_tokens
    return dict(tokens={t.upper() for t in tokens}, raw="\n".join(texts + unit_texts),
                unit_tokens={t.upper() for t in unit_tokens}, unit_raw="\n".join(unit_texts))


def check_names(protected):
    """Names and domain words must be absent from the synthetic units. Corpus-wide hits on
    ordinary words are reported, not gated."""
    seen = Counter()
    for zh_d, en_d, zh_bank, en_bank in DOMAINS:
        for word in (zh_d, en_d, *zh_bank.split(), *en_bank.split()):
            if re.fullmatch("[A-Za-z0-9]+", word):
                assert word.upper() not in protected["unit_tokens"], f"unit token {word}"
            else:
                assert word not in protected["unit_raw"], f"unit token {word}"
            if word in protected["raw"]:
                seen[word] += 1
    return dict(seen)


def make_record(rng, index, k, pos, ph, style, used, blocked):
    domain = index % len(DOMAINS)
    idx = rng.sample(range(8), k + 2)
    hist, table = idx[:2], idx[2:]
    vals = [code(rng, style, used, blocked) for _ in range(k + 4)]
    old = {hist[0]: vals[0], hist[1]: vals[1]}
    new = vals[2]
    table_map = dict(zip(table, vals[3:3 + k]))
    literal = vals[3 + k]
    slot = {"first": 0, "middle": k // 2, "last": k - 1}[pos]
    target = table[slot]
    rest = [e for e in table if e != target]
    table_order = rest[:slot] + [target] + rest[slot:]
    hist_order = hist if index % 2 == 0 else hist[::-1]
    changed, kept = (hist[0], hist[1]) if (index // 2) % 2 == 0 else (hist[1], hist[0])
    return dict(record_id=f"r{index:03d}", cell=f"k{k}-{pos}-{ph}-{style}", domain=domain,
                k=k, position=pos, phrasing=ph, style=style, hist_order=hist_order,
                table_order=table_order, old=old, new=new, table_map=table_map,
                literal=literal, target=target, changed=changed, kept=kept)


def render(record, lang):
    zh = lang == "zh"
    names = DOMAINS[record["domain"]][2 if zh else 3].split()
    word = DOMAINS[record["domain"]][0 if zh else 1]
    text = TEXT[lang][record["phrasing"]]
    sep = "，" if zh else ", "

    def items(pairs):
        return sep.join(names[i] + "=" + v for i, v in pairs)

    old, new, table_map = record["old"], record["new"], record["table_map"]
    hist_pairs = [(i, old[i]) for i in record["hist_order"]]
    table_pairs = [(i, table_map[i]) for i in record["table_order"]]
    history = text["history"].format(table=items(hist_pairs))
    change = text["change"].format(key=names[record["changed"]], new=new)
    base = dict(record_id=record["record_id"], cell=record["cell"], k=record["k"],
                position=record["position"], phrasing=record["phrasing"], style=record["style"],
                domain=DOMAINS[record["domain"]][0], family_id=f"{lang}_{DOMAINS[record['domain']][0]}",
                group_id=f"{record['record_id']}-{lang}", lang=lang)
    rows = []
    for task in TASKS:
        row = dict(base, task=task, case_id=f"{record['record_id']}-{lang}-{task}")
        if task == "copy":
            row.update(messages=[dict(role="user", content=text["copy"].format(v=record["literal"]))],
                       expected=record["literal"], target="", slot=-1,
                       source={"literal": record["literal"]})
        elif task == "lookup":
            row.update(messages=[dict(role="user", content=text["lookup"].format(
                           d=word, table=items(table_pairs), key=names[record["target"]]))],
                       expected=table_map[record["target"]], target=names[record["target"]],
                       slot=record["table_order"].index(record["target"]),
                       source={names[i]: v for i, v in table_pairs})
        else:
            entity = record["changed"] if task == "changed" else record["kept"]
            expected = new if task == "changed" else old[entity]
            row.update(messages=[dict(role="user", content=history),
                                 dict(role="assistant", content=text["ack"]),
                                 dict(role="user", content=change + text["query"].format(key=names[entity]))],
                       expected=expected, target=names[entity],
                       slot=record["hist_order"].index(entity),
                       source={"history": {names[i]: old[i] for i in record["hist_order"]},
                               "change": {names[record["changed"]]: new}})
        rows.append(row)
    return rows


def generate(subset, per_cell, seed):
    rng = random.Random(seed)
    protected = blocked_set()
    name_hits = check_names(protected)
    blocked = protected["tokens"]
    used, rows, plan = set(), [], []
    for _ in range(per_cell):
        for k, pos, ph, style in cells(subset):
            record = make_record(rng, len(plan), k, pos, ph, style, used, blocked)
            plan.append({key: record[key] for key in
                         ("record_id", "cell", "domain", "k", "position", "phrasing", "style")})
            for lang in ("zh", "en"):
                rows.extend(render(record, lang))
    return rows, plan, name_hits


def validate(rows):
    assert rows and len({r["case_id"] for r in rows}) == len(rows)
    groups = defaultdict(dict)
    for r in rows:
        groups[r["record_id"]][(r["lang"], r["task"])] = r
    for rid, group in groups.items():
        assert len(group) == 8, rid
        for lang in ("zh", "en"):
            g = {t: group[(lang, t)] for t in TASKS}
            a, b, look, copy = g["changed"], g["unchanged"], g["lookup"], g["copy"]
            assert a["messages"][:-1] == b["messages"][:-1] and a["source"] == b["source"]
            hist, delta = a["source"]["history"], a["source"]["change"]
            assert len(hist) == 2 and len(delta) == 1
            assert a["target"] in delta and b["target"] not in delta
            assert a["expected"] == delta[a["target"]] and b["expected"] == hist[b["target"]]
            qa, qb = a["messages"][-1]["content"], b["messages"][-1]["content"]
            assert qb.replace(b["target"], a["target"]) == qa
            assert b["expected"] not in qb and b["expected"] in b["messages"][0]["content"]
            assert look["expected"] == look["source"][look["target"]]
            assert len(look["source"]) == look["k"]
            assert look["slot"] == {"first": 0, "middle": look["k"] // 2, "last": look["k"] - 1}[look["position"]]
            assert copy["expected"] == copy["source"]["literal"]
            values = [*hist.values(), *delta.values(), *look["source"].values(), copy["expected"]]
            assert len(set(values)) == len(values)
            assert all(re.fullmatch("[0-9]+", v) for v in values)
            assert all(len(r["messages"]) == (1 if r["task"] in ("copy", "lookup") else 3) for r in g.values())
        for task in TASKS:
            z, e = group[("zh", task)], group[("en", task)]
            assert z["expected"] == e["expected"] and z["slot"] == e["slot"]
            assert z["cell"] == e["cell"] and z["k"] == e["k"]
            assert len(z["messages"]) == len(e["messages"])
    return len(groups)


def controls(rows):
    """Four rule-based virtual answers with exactly predictable scores."""
    recent = {}
    for r in rows:
        if r["task"] == "changed":
            recent[r["record_id"]] = r["expected"]
    counts, pairs = {}, {}
    for rule in ("copy_first", "recent", "table_echo", "oracle"):
        marks = []
        for r in rows:
            if rule == "oracle":
                text = r["expected"]
            elif rule == "recent":
                text = recent[r["record_id"]]
            elif rule == "table_echo":
                text = r["messages"][-1]["content"]
            else:
                text = (re.findall("[0-9]{6,8}", r["messages"][-1]["content"]) or [""])[0]
            marks.append((r, grade(r, text, "im_end")))
        counts[rule] = sum(m["strict"] for _, m in marks)
        got = defaultdict(dict)
        for r, m in marks:
            got[r["group_id"]][r["task"]] = m["strict"]
        pairs[rule] = sum(g["changed"] and g["unchanged"] for g in got.values())
    n_records = len({r["record_id"] for r in rows})
    first_slot = sum(1 for r in rows if r["task"] == "lookup" and r["slot"] == 0)
    n_copy = sum(1 for r in rows if r["task"] == "copy")
    n_changed = sum(1 for r in rows if r["task"] == "changed")
    assert counts["oracle"] == len(rows) and pairs["oracle"] == 2 * n_records
    assert counts["table_echo"] == 0 and pairs["table_echo"] == 0
    assert counts["recent"] == n_changed and pairs["recent"] == 0
    assert counts["copy_first"] == n_changed + first_slot + n_copy and pairs["copy_first"] == 0
    return dict(counts=counts, pairs=pairs, n_records=n_records)


def write_table(path, rows):
    with path.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def aggregate(rows, keys, label):
    out = []
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    for key, part in sorted(groups.items()):
        row = dict(zip(keys, key), **label, n=len(part),
                   strict=sum(r["strict"] for r in part),
                   ended=sum(r["ended"] for r in part),
                   shape=sum(r["shape"] for r in part),
                   overwritten=sum(r["overwritten"] for r in part))
        if "task" not in keys:
            got = defaultdict(dict)
            for r in part:
                got[r["group_id"]][r["task"]] = r["strict"]
            row.update(pairs=len(got),
                       pair_success=sum(1 for g in got.values()
                                        if g.get("changed") and g.get("unchanged")))
        out.append(row)
    return out


def paired_language(rows):
    """Within-record zh minus en, resampled over records only."""
    data = defaultdict(dict)
    for r in rows:
        data[r["record_id"]][(r["lang"], r["task"])] = int(r["strict"])
    records = sorted(data)
    metrics = [*TASKS, "pair_success"]
    deltas = np.zeros((len(records), len(metrics)), dtype=np.int64)
    for i, rid in enumerate(records):
        d = data[rid]
        for j, task in enumerate(TASKS):
            deltas[i, j] = d[("zh", task)] - d[("en", task)]
        zh = d[("zh", "changed")] and d[("zh", "unchanged")]
        en = d[("en", "changed")] and d[("en", "unchanged")]
        deltas[i, len(TASKS)] = int(zh) - int(en)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(len(records), size=(BOOT, len(records)))
    boot = deltas[idx].sum(axis=1)
    return [dict(metric=m, n_records=len(records), delta=int(deltas[:, j].sum()),
                 low=float(np.percentile(boot[:, j], 2.5)), high=float(np.percentile(boot[:, j], 97.5)))
            for j, m in enumerate(metrics)]


def report(folder, split, arms):
    from short_cases import read_rows as _read
    lang_rows, task_rows, cell_rows, paired_rows = [], [], [], []
    for arm in arms:
        rows = _read(folder / f"{arm}-{split}.jsonl")
        assert all(r["strict"] == grade(r, r["answer"], r["stop"])["strict"] for r in rows)
        lang_rows += aggregate(rows, ("lang",), dict(arm=arm))
        task_rows += aggregate(rows, ("lang", "task"), dict(arm=arm))
        cell_rows += aggregate(rows, ("lang", "k", "position", "phrasing", "style", "task"), dict(arm=arm))
        for subset, part in (("all", rows), *[("k=%d" % k, [r for r in rows if r["k"] == k]) for k in KS]):
            if not part:
                continue
            paired_rows += [dict(arm=arm, subset=subset, **d) for d in paired_language(part)]
    write_table(folder / f"{split}-by_lang.csv", lang_rows)
    write_table(folder / f"{split}-by_lang_task.csv", task_rows)
    write_table(folder / f"{split}-by_cell.csv", cell_rows)
    write_table(folder / f"{split}-paired_lang.csv", paired_rows)
    return lang_rows, task_rows, paired_rows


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
        save_rows(folder / f"{name}-{split}.jsonl", result)
        meta = dict(model=name, checkpoint=str(path), sha256=digest(Path(path)),
                    tokenizer=digest(TOKENIZER), step=step, precision="fp32", greedy=True,
                    system=False, stop_ids=[0, 2], short_limit=64,
                    scorer=digest(Path(short_eval.__file__)), generator=digest(Path(__file__)),
                    cases=digest(folder / "cases" / f"{split}.jsonl"),
                    outputs=digest(folder / f"{name}-{split}.jsonl"),
                    seconds=round(time.time() - started, 1))
        (folder / f"{name}-{split}.json").write_text(json.dumps(meta, indent=2) + "\n")
        print(name, len(result), Counter(r["stop"] for r in result), meta["seconds"], "s", flush=True)
        del model


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen")
    g.add_argument("folder", type=Path)
    g.add_argument("--split", default="pilot")
    g.add_argument("--subset", default="pilot", choices=["pilot", "full"])
    g.add_argument("--per-cell", type=int, default=1)
    g.add_argument("--seed", type=int, default=SEED)
    a = sub.add_parser("check")
    a.add_argument("folder", type=Path)
    a.add_argument("--split", default="pilot")
    r = sub.add_parser("run")
    r.add_argument("folder", type=Path)
    r.add_argument("--split", default="pilot")
    r.add_argument("--arm", action="append", required=True, help="name=checkpoint")
    t = sub.add_parser("report")
    t.add_argument("folder", type=Path)
    t.add_argument("--split", default="pilot")
    t.add_argument("--arms", nargs="+", required=True)
    args = p.parse_args()

    if args.cmd == "gen":
        rows, plan, name_hits = generate(args.subset, args.per_cell, args.seed)
        n = validate(rows)
        result = controls(rows)
        cases = args.folder / "cases"
        cases.mkdir(parents=True, exist_ok=True)
        save_rows(cases / f"{args.split}.jsonl", rows)
        (cases / f"{args.split}-plan.json").write_text(json.dumps(
            dict(subset=args.subset, per_cell=args.per_cell, seed=args.seed, records=n,
                 items=len(rows), controls=result, corpus_name_hits=dict(name_hits),
                 plan=plan), ensure_ascii=False, indent=2) + "\n")
        print("records", n, "items", len(rows), "controls", result, flush=True)
        print("corpus name hits (informational)", dict(name_hits), flush=True)
    elif args.cmd == "check":
        rows = read_rows(args.folder / "cases" / f"{args.split}.jsonl")
        n = validate(rows)
        print("records", n, "items", len(rows), "controls", controls(rows), flush=True)
    elif args.cmd == "run":
        run(args.folder, args.split, [tuple(a.split("=", 1)) for a in args.arm])
    else:
        lang_rows, task_rows, paired_rows = report(args.folder, args.split, args.arms)
        for row in lang_rows:
            print(row)
        for row in task_rows:
            print(row)
        for row in paired_rows:
            if row["subset"] == "all":
                print(row)


if __name__ == "__main__":
    main()
