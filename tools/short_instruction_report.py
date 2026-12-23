"""Rescore d1 raw answers. Screen before review, then summarize with frozen decisions."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_cross_report import paired_counts
from short_eval import TOKENIZER, digest, table
from short_instruction_cases import ARMS, HEADERS, ROOT, read_rows
from short_instruction_run import OUTPUT, cases, prior, reuse, splits, validate_output
from short_instruction_score import marks

SKIP = {"diagnostic","opening","shape"}
MATCHED = ("question_long", "direct_long", "question_short", "direct_short")
LOOKUP = ("k3", "gap", "k4")


def verify(folder):
    tok = Tokenizer.from_file(str(TOKENIZER))
    design = cases(folder,tok)
    records = {}
    for arm in ARMS:
        data, info = prior(arm)
        records[arm] = []
        for split in splits(arm):
            path = folder/f"{arm}-{split}.jsonl"
            meta = json.loads(path.with_suffix(".json").read_text())
            assert all(meta[k]==v for k,v in info.items())
            assert meta["inputs"] == digest(folder/"inputs.sha256") and meta["model"] == arm
            assert meta["cases"] == digest(folder/f"cases/{split}.jsonl") and meta["outputs"] == digest(path)
            assert meta["precision"] == "fp32" and meta["greedy"] and not meta["system"]
            assert meta["step"] == 3815 and meta["stop_ids"] == [0,2] and meta["limits"] == [64,128]
            for r, result in zip(design[split],read_rows(path),strict=True):
                assert r["case_id"] == result["case_id"]
                validate_output(r,result,tok)
                if r["reuse"]:
                    assert reuse(r, data) == {k:result[k] for k in OUTPUT}
                scores = marks(r,result["answer"],result["stop"])
                if scores != result["marks"]:
                    raise ValueError(f"Score mismatch {arm} {r['case_id']}")
                if r["task"] == "long":
                    result["marks"] = supplement(scores, result["answer"])
                records[arm].append({**r,**result})
    return records


def supplement(frozen, answer):
    """Retain the frozen marks alongside the correction for the Chinese imperative."""
    echoed = frozen["instruction"] or bool(re.search(r"加一条(?:具体的?)?(?:准备)?建议", answer))
    return {**frozen, "instruction_v2":int(echoed),
            "rule_pass_v2":int(frozen["rule_pass"] and not echoed)}


def uid(r):
    text = json.dumps([r["case_id"],r["answer"],r["stop"]],ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def eligible(r):
    # Include zero-padded dates, even when the original literal heuristic rejects them.
    numbers = {s.lstrip("0") for s in re.findall(r"[0-9]+",r["answer"])}
    return r["marks"]["ended"] and all(str(r[k]) in numbers for k in ("day","deadline","capacity"))


def screen(records):
    sheet = {}
    for rows in records.values():
        for r in rows:
            if r["task"] != "long":
                continue
            assert not r["marks"]["rule_pass"] or eligible(r)
            if eligible(r):
                entry = dict(uid=uid(r), question=r["messages"][0]["content"],answer=r["answer"])
                assert sheet.setdefault(uid(r),entry)==entry
    return [sheet[k] for k in sorted(sheet)]


def adjudicate(records, labels):
    with labels.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    expected = {r["uid"] for r in screen(records)}
    decisions = {r["uid"]:r["judgment"] for r in rows}
    if (expected != decisions.keys() or len(rows)!=len(decisions) or
            any(not r["judgment"].strip() or not r["reason"].strip() for r in rows)):
        raise ValueError("Incomplete or duplicate decisions")
    mapping = []
    for arm, results in records.items():
        for r in results:
            if r["task"] == "long":
                result = decisions.get(uid(r),"screened_out")
                r["marks"]["review_pass"] = int(result=="pass")
                r["marks"]["eligible"] = int(bool(eligible(r)))
                if eligible(r):
                    mapping.append(dict(arm=arm,case_id=r["case_id"],uid=uid(r),
                                        rule=r["marks"]["rule_pass"], judgment=result))
    return mapping


def groups(rows):
    """Within-source joins. Pool, language, task and variant keys cannot cross units."""
    grouped = defaultdict(dict)
    for r in rows:
        task, v, m = r["task"],r["variant"],r["marks"]
        if task=="instruction":
            key = ("instruction",r["pool"],v)
            grouped[key][r["source_id"]] = (r["unit"],m)
            if r["pool"]=="new" and v in ("translate","translate_zh"):
                for factor in ("negative","timed"):
                    other = "negative" if factor=="timed" else "timed"
                    i = r["unit"]+str(int(r[other]))
                    grouped[factor,v,str(int(r[factor]))][i] = (r["unit"],m)
        elif task=="long":
            grouped["notice",r["lang"],v][r["unit"]] = (r["unit"],m)
        else:
            for lang in (r["lang"], r["lang"]+"_no_bookmark"):
                if lang != r["lang"] and r["domain"] == "书签":
                    continue
                grouped[task,lang,v][r["record_id"]] = (r["record_id"],m)
    for pool in ("guards","k1","new"):
        by_variant = {v:grouped["instruction",pool,v] for v in HEADERS}
        assert all(g.keys()==by_variant["name"].keys() for g in by_variant.values())
        for source, (unit,name) in by_variant["name"].items():
            def mark(v):
                return by_variant[v][source][1]
            switched = name["exact"] and mark("number")["exact"]
            t = mark("translate")
            indicators = dict(switch=switched,
                              switch_copy=int(switched and mark("copy")["exact"]),
                              missing_copy_present=int(not t["name"] and mark("copy")["name"]),
                              missing_can_extract=int(not t["name"] and name["exact"]),
                              missing_both=int(not t["name"] and not mark("copy")["name"]),
                              missing_zh_restores=int(not t["name"] and mark("translate_zh")["name"]))
            grouped["joint",pool,"all"][source] = (unit,indicators)
    for (task,lang,v), data in list(grouped.items()):
        if task=="unchanged":
            for rid,(unit,m) in data.items():
                other = grouped["changed",lang,v][rid][1]
                grouped["history",lang,v][rid] = (unit,dict(both=int(other["strict"] and m["strict"])))
    return grouped


def compare(parts, task, subset, left, right, dest):
    lhs, rhs = parts[left],parts[right]
    if not lhs or lhs.keys() != rhs.keys():
        raise ValueError(f"Unpaired rows {task} {subset} {left} {right}")
    keys = sorted(lhs)
    units = [lhs[k][0] for k in keys]
    assert units == [rhs[k][0] for k in keys]
    for metric in sorted(lhs[keys[0]][1].keys()-SKIP):
        stats = paired_counts([lhs[k][1][metric] for k in keys],
                              [rhs[k][1][metric] for k in keys],units)
        dest.append(dict(task=task,subset=subset,lhs=left,rhs=right,metric=metric,**stats))


def summarize(data):
    total, effects = [],[]
    by_key = defaultdict(dict)
    for arm, rows in data.items():
        for (task,scope,v),group in groups(rows).items():
            if not group:
                raise ValueError((arm,task,scope,v))
            key = arm+"/"+v
            by_key[task,scope][key]=group
            metrics = sorted(next(iter(group.values()))[1].keys()-SKIP)
            for metric in metrics:
                total.append(dict(arm=arm,task=task,subset=scope,variant=v,metric=metric,
                                  clusters=len({x for x,_ in group.values()}),n=len(group),
                                  count=sum(int(m[metric]) for _,m in group.values())))
    for (task,scope),parts in by_key.items():
        for key in parts:
            arm, v = key.split("/")
            control = key.replace("S2_", "S0_")
            if control != key and control in parts:
                compare(parts, task, scope, key, control, effects)
        pairs = []
        if task == "instruction":
            pairs = [("translate","copy"),("translate_zh","translate"),("translate_zh","copy")]
        elif task == "notice":
            pairs = [("ordered","free")]
        elif task in ("timed","negative"):
            pairs = [("1","0")]
        elif task == "lookup":
            pairs = [("gap","k4"),("k3","gap"),("k3","k4")]
        elif task in ("changed","unchanged","history"):
            pairs = [("direct_long","question_long"),("direct_short","question_short"),
                     ("question_short","question_long"),("direct_short","direct_long")]
        for arm in ARMS:
            for x,y in pairs:
                if arm+"/"+x in parts:
                    compare(parts, task, scope, arm+"/"+x, arm+"/"+y, effects)
    return total, effects


def write_sheet(path,rows,columns):
    with path.open("x",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=columns,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def report(args):
    records = verify(args.folder)
    print("Verified", sum(map(len,records.values())), "rows")
    args.dest.mkdir(parents=True,exist_ok=True)
    if args.operation == "screen":
        entries = screen(records)
        write_sheet(args.dest/"anonymous.csv",entries,["uid","question","answer"])
        print("Anonymous candidates",len(entries))
    else:
        reviewed = adjudicate(records,args.labels)
        write_sheet(args.dest/"reviewed.csv",reviewed,["arm","case_id","uid","rule","judgment"])
        items, paired = summarize(records)
        table(args.dest/"items.csv",items)
        table(args.dest/"paired.csv",paired)
        print("Counts",len(items),"comparisons",len(paired),"reviewed",len(reviewed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=["screen","report"])
    parser.add_argument("--folder",type=Path,default=ROOT)
    parser.add_argument("--dest",type=Path,required=True)
    parser.add_argument("--labels",type=Path)
    args=parser.parse_args()
    if args.operation=="report" and not args.labels:
        parser.error("report needs decisions")
    report(args)
