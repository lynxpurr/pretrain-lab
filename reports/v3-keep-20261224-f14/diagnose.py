"""F14 independent replay of grades and exploratory checks for invariant answers."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
TASKS = ("full", "name", "number")
ARMS = ("A", "S0_42", "S0_43", "S0_44")


def rows(path):
    with (HERE/path).open(encoding="utf-8") as f:
        parsed = list(map(json.loads, f))
    keyed = {r["case_id"]:r for r in parsed}
    if len(parsed) != len(keyed) or len(parsed) != 384:
        raise ValueError(path)
    return keyed


def words(s):
    return re.findall("[a-z0-9]+", s.lower())


def compatible(answer, target):
    """A continuation can never undo existing non-target text."""
    return target.startswith(answer.lstrip()) or answer.strip() == target


def diagnostic(queries, answers):
    # Recover both targets from the input, without using the stored labels as gold.
    lines = {q["messages"][0]["content"].splitlines()[-1] for q in queries.values()}
    if len(lines) != 1 or set(queries) != set(TASKS):
        raise ValueError("not a triple")
    line, = lines
    left, right = line.split(" | ")
    if bool(re.search("[0-9]",left)) == bool(re.search("[0-9]",right)):
        raise ValueError("ambiguous line")
    number, name = (left, right) if re.search("[0-9]",left) else (right, left)
    gold = dict(full=line, number=number, name=name)
    text = {k:a["answer"].strip() for k,a in answers.items()}
    ended = {k:a["stop"] in ("im_end","eos") for k,a in answers.items()}
    ok = {k:ended[k] and text[k] == gold[k] for k in TASKS}
    for key in TASKS:
        if answers[key]["marks"]["exact"] != ok[key] or queries[key]["targets"] != gold:
            raise ValueError("inconsistent exact scores or targets")
    a, b = text["name"], text["number"]
    same = a == b
    ended_pair = ended["name"] and ended["number"]
    def slots(s):
        user = queries["full"]
        return (user["name"] in re.findall("[a-zA-Z0-9]+", s),
                user["number"] in re.findall("[0-9]+", s))
    left_marks, right_marks = slots(a), slots(b)
    selected = left_marks == (True,False) and right_marks == (False,True)
    return dict(**ok, triple=all(ok.values()), both=ok["name"] and ok["number"],
                cut=sum(not ended[k] for k in TASKS),
                cut_recoverable=sum(not ended[k] and compatible(answers[k]["answer"], gold[k])
                                    for k in TASKS),
                python_or_fence=sum(bool(re.search(r"\bpython\b|```", s, re.I)) for s in text.values()),
                words_full=ended["full"] and words(text["full"]) == words(line),
                words_name=ended["name"] and words(a) == words(name),
                words_number=ended["number"] and words(b) == words(number),
                full_with_bar="|" in text["full"], full_in_answer=line in text["full"],
                name_only_given_name=left_marks == (True,False),
                number_only_given_number=right_marks == (False,True),
                switched_values=selected, switched_values_ended=selected and ended_pair,
                both_repeat_both=left_marks == right_marks == (True,True),
                both_omit_both=left_marks == right_marks == (False,False),
                matching_name_span=name in a, matching_number_span=number in b,
                both_spans_anywhere=name in a and number in b,
                both_spans_exclusive=name in a and number in b and selected,
                same_fragments=same, same_fragments_ended=same and ended_pair,
                same_all=len(set(text.values())) == 1, both_return_line=a == b == line and ended_pair,
                both_start_line=a.startswith(line) and b.startswith(line),
                both_ended=ended_pair, distinct_ended=ended_pair and not same,
                all_distinct_ended=all(ended.values()) and len(set(text.values())) == 3,
                words_both=ended_pair and words(a) == words(name) and words(b) == words(number),
                words_triple=all(ended.values()) and all(words(text[k]) == words(gold[k]) for k in TASKS))


def main(dest):
    if not compatible("   A ", "A B") or compatible("A B, x", "A B") or not compatible(" A B ", "A B"):
        raise ValueError("invalid continuation checks")
    cases = rows("prepared/cases.jsonl")
    with (HERE/"baseline/summary.csv").open(newline="") as f:
        summary = {(r["arm"],r["subset"]): r for r in csv.DictReader(f)}
    totals = []
    families = {}
    for arm in ARMS:
        answers = rows(f"raw/{arm}.jsonl")
        if answers.keys() != cases.keys():
            raise ValueError("missing raw results")
        groups = defaultdict(dict)
        for key, c in cases.items():
            groups[c["source_id"]][c["request"]] = c
        values = {}
        pairs = defaultdict(dict)
        for key, group in groups.items():
            q = group["full"]
            by_task = {k:answers[c["case_id"]] for k,c in group.items()}
            values[key] = diagnostic(group, by_task)
            pairs[q["family"], q["name"], q["number"]][q["order"]] = values[key]["triple"]
        if len(pairs) != 64 or any(len(d) != 2 for d in pairs.values()):
            raise ValueError("invalid swap units")
        passing = {k[0] for k,d in pairs.items() if all(d.values())}
        families[arm] = sorted(passing)
        for order in ("all","name_first","number_first"):
            subset = [r for k,r in values.items() if order == "all" or groups[k]["full"]["order"] == order]
            result = {k:sum(r[k] for r in subset) for k in subset[0]}
            for k in ("full","number","name","triple","both","both_ended"):
                if result[k] != int(summary[arm,order][k]):
                    raise ValueError("summary mismatch")
            totals.append(dict(arm=arm, subset=order, n=len(subset), **result))
    gate = json.loads((HERE/"baseline/decision.json").read_text())
    if families != {k:v["six_families"] for k,v in gate["coverage"].items()}:
        raise ValueError("different success families")
    failed = [a for a in ARMS[1:] if len(families[a]) < 2]
    if failed != gate["failed_s0"] or gate["decision"] != ("stop" if failed else "review"):
        raise ValueError("gate mismatch")
    with dest.open("x",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=totals[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(totals)
    print("Independent triple, swap and decision checks passed.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
