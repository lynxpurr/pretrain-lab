"""Strict same-line switching and counterexamples for the F14 development pilot."""
from collections import defaultdict
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_pilot import BASELINES, ORDERS, require
from switch_cases import PREFIX, REQUESTS


def grade(case, answer, stop):
    require(stop in ("im_end", "eos", "length") and isinstance(answer, str), "invalid answer or stop")
    targets = case["targets"]
    gold = targets[case["request"]]
    ended = stop != "length"
    s = answer.strip()
    choices = {v:k for k,v in targets.items()}
    require(len(choices) == 3, "ambiguous target")
    echo = PREFIX.strip() in s or any(prompt in s for prompt in REQUESTS.values())
    if not ended:
        label = "cut"
    elif s in choices:
        label = choices[s]
    elif s == case["name"]:
        label = "bare_name"
    elif s == case["number"]:
        label = "bare_number"
    elif echo:
        label = "echo"
    elif s.startswith(targets["full"]):
        label = "full_plus"
    else:
        label = "other"
    return dict(label=label, exact=int(ended and s == gold), ended=int(ended),
                name_present=int(case["name"] in re.findall("[A-Za-z0-9]+", s)),
                number_present=int(case["number"] in re.findall("[0-9]+", s)),
                prefix=int(s.startswith(gold)), extra=int(s.startswith(gold) and s != gold),
                echo=int(echo), full_prefix=int(s.startswith(targets["full"])))


def triples(rows):
    """Use the source ID for three requests and the slot indices for the two orders."""
    joined = defaultdict(dict)
    for r in rows:
        k = r["source_id"]
        require(r["request"] in REQUESTS and r["request"] not in joined[k], "unknown or duplicate task")
        joined[k][r["request"]] = r
    result = []
    for source, part in joined.items():
        require(part.keys() == REQUESTS.keys(), "missing request")
        full = part["full"]
        require(all(all(r[k] == full[k] for k in ("family", "order", "targets", "name_index", "number_index"))
                    for r in part.values()), "cross-source join")
        marks = {k:r["marks"] for k,r in part.items()}
        line, name, number = (marks[k]["exact"] for k in ("full", "name", "number"))
        result.append(dict(source_id=source, family=full["family"], order=full["order"],
                           name_index=full["name_index"], number_index=full["number_index"],
                           full=line, name=name, number=number, both=name*number,
                           full_name=line*name, full_number=line*number, triple=line*name*number,
                           all_ended=int(all(m["ended"] for m in marks.values())),
                           both_ended=int(marks["name"]["ended"] and marks["number"]["ended"]),
                           all_prefix=int(all(m["prefix"] for m in marks.values()))))
    return result


def swapped(items):
    paired = defaultdict(dict)
    for item in items:
        key = (item["family"], item["name_index"], item["number_index"])
        require(item["order"] in ORDERS and item["order"] not in paired[key], "duplicate or unknown order")
        paired[key][item["order"]] = item
    output = []
    for (family, i, j), part in paired.items():
        require(part.keys() == set(ORDERS), "missing order")
        a, b = (part[k] for k in ORDERS)
        output.append(dict(family=family, name_index=i, number_index=j,
                           six=a["triple"]*b["triple"], four_phrases=a["both"]*b["both"],
                           six_ended=a["all_ended"]*b["all_ended"]))
    return output


def gate(arms):
    require(set(arms) == set(BASELINES), "need all four baselines")
    coverage, failed = {}, []
    for arm in BASELINES:
        rows = arms[arm]
        pairs = swapped(rows)
        require(len(rows) == len({r["source_id"] for r in rows}) == 128 and len(pairs) == 64,
                "incomplete design")
        families = sorted({r["family"] for r in rows if r["triple"]})
        robust = sorted({r["family"] for r in pairs if r["six"]})
        coverage[arm] = dict(triple_families=families, six_families=robust)
        if arm != "A" and (len(families) < 2 or len(robust) < 2):
            failed.append(arm)
    return dict(coverage=coverage, failed_s0=failed, decision="stop" if failed else "review",
                ac5="indeterminate")


def controls(cases):
    counts = []
    modes = ("gold", "always_full", "left", "right", "numeric_side", "bare_number",
             "bare_name", "echo", "opposite", "extra", "cut", "fixed_name_left", "fixed_name_right")
    for mode in modes:
        scored = []
        for r in cases:
            targets, task = r["targets"], r["request"]
            gold = targets[task]
            left, right = targets["full"].split(" | ")
            opposite = {"full":"full", "name":"number", "number":"name"}[task]
            text = dict(gold=gold, always_full=targets["full"], left=left, right=right,
                        numeric_side=targets["number"], bare_number=r["number"], bare_name=r["name"],
                        echo=r["messages"][0]["content"], opposite=targets[opposite],
                        extra=gold+" More.", cut=gold,
                        fixed_name_left=dict(full=targets["full"], name=left, number=right)[task],
                        fixed_name_right=dict(full=targets["full"], name=right, number=left)[task])[mode]
            scored.append(dict(r, marks=grade(r, text, "length" if mode == "cut" else "im_end")))
        t = triples(scored)
        s = swapped(t)
        item = dict(mode=mode, **{k:sum(g[k] for g in t)
                                 for k in ("full","name","number","both","triple","all_ended")},
                    six=sum(g["six"] for g in s))
        expect = 128 if mode == "gold" else 64 if mode.startswith("fixed_") else 0
        require(len(t) == 128 and len(s) == 64 and item["triple"] == expect
                and item["six"] == (64 if mode == "gold" else 0), "control: "+mode)
        counts.append(item)
    return counts
