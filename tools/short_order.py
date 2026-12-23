"""Post-screen paired checks that perturb only the initial two-entity record."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys

import torch
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_cases import read_rows, save_rows, validate
from short_eval import TOKENIZER, grade, infer, load_model


def variants(cases):
    validate(cases)
    result = []
    for row in cases:
        if row["task"] not in ("changed", "unchanged"):
            continue
        old, change = row["source"]["history"], row["source"]["change"]
        (a, x), (b, y) = old.items()
        before = row["messages"][0]["content"]
        sep = "，" if row["lang"] == "zh" else ", "
        normal = f"{a}={x}{sep}{b}={y}"
        reverse = f"{b}={y}{sep}{a}={x}"
        assert before.count(normal) + before.count(reverse) == 1
        first, second = ((a, b) if normal in before else (b, a))
        for mode in ("V", "O"):
            mapping = {a: y, b: x} if mode == "V" else dict(old)
            order = (first, second) if mode == "V" else (second, first)
            table = sep.join(f"{k}={mapping[k]}" for k in order)
            updated = before.replace(normal if normal in before else reverse, table)
            assert before != updated
            expected = {**mapping, **change}[row["target"]]
            assert (row["expected"] != expected) == (mode == "V" and row["task"] == "unchanged")
            result.append({**row, "case_id": mode+"-"+row["case_id"], "source_id": row["case_id"],
                           "mode": mode, "source": dict(history=mapping, change=change),
                           "messages": [dict(role="user", content=updated), *row["messages"][1:]],
                           "expected": expected})
    assert len({r["case_id"] for r in result}) == len(cases) == 384
    for mode in ("V", "O"):
        pairs = defaultdict(list)
        for r in result:
            if r["mode"] == mode:
                pairs[r["group_id"]].append(r)
        assert len(pairs) == 96
        for r, s in pairs.values():
            assert r["messages"][:-1] == s["messages"][:-1]
            assert r["expected"] != s["expected"]
            assert all(not grade(e, e["messages"][-1]["content"], "im_end")["strict"] for e in (r, s))
            assert all(grade(e, e["expected"], "im_end")["strict"] for e in (r, s))
            recent, = r["source"]["change"].values()
            assert sum(grade(e, recent, "im_end")["strict"] for e in (r, s)) == 1
    return result


def order_scores(cases, original, extra):
    sets = defaultdict(dict)
    for mode, truth, rows in (("base", cases, original), ("extra", variants(cases), extra)):
        for case, row in zip(truth, rows, strict=True):
            assert all(row[k] == v for k, v in case.items())
            if case["task"] not in ("changed", "unchanged"):
                continue
            assert row["stop"] in ("im_end", "eos", "length")
            marks = grade(case, row["answer"], row["stop"])
            assert all(row[k] == v for k, v in marks.items())
            key = (case.get("mode", mode), case["task"])
            group = sets[case["group_id"]]
            assert key not in group
            group[key] = marks["strict"]
    assert len(sets) == 96 and all(len(r) == 6 for r in sets.values())
    result = {m: sum(g[m, "changed"] and g[m, "unchanged"] for g in sets.values())
              for m in ("base", "V", "O")}
    result["all_six"] = sum(all(g.values()) for g in sets.values())
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    items = variants(read_rows(args.cases))
    model, cfg, step = load_model(args.checkpoint, "cpu")
    assert step == 3815 and cfg.block_size == 1024
    tok = Tokenizer.from_file(str(TOKENIZER))
    answers = infer(model.eval().cuda(), tok, items, "cuda")
    save_rows(args.dest, answers)
    print("Order probes", len(answers), args.dest)
