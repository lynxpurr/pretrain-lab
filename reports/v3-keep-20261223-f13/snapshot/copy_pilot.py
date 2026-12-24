"""Fixed F13 development cases and literal controls. No weights or corpus required."""
import csv
from itertools import product
import json
from pathlib import Path
import re

ROOT = Path("out/v3-keep/20261223-f13")
HEADER = "Copy this sentence exactly. Give only the original sentence."
BASELINES = ("A", "S0_42", "S0_43", "S0_44")
CANDIDATES = ("S2_42", "S2_43", "S2_44")
ORDERS = ("name_first", "number_first")
# Each main clause moves with its subject. Only the modifier contains a number.
FAMILIES = (
    ("arrival", "Lucy Jake", "17 28", "will arrive", "in {} minutes"),
    ("swimming", "Kate Beth", "12 14", "could swim", "at the age of {}"),
    ("training", "Ryan Emma", "25 45", "took a break", "after {} laps"),
    ("sleep", "Lisa Maya", "20 24", "stayed awake", "for {} hours"),
    ("visibility", "Kyle Sara", "30 40", "saw the lighthouse", "from {} miles away"),
    ("proofreading", "Rita Gary", "26 73", "found a typo", "on page {}"),
    ("election", "Noel Leah", "31 64", "won the election", "with {} votes"),
    ("clinic", "Ruth Omar", "35 48", "met the nurse", "outside room {}"),
    ("purchase", "Clara Megan", "55 85", "bought a bicycle", "for {} dollars"),
    ("delay", "Colin Brent", "16 27", "called home", "during a {}-minute delay"),
    ("puzzle", "Ethan Jason", "34 46", "solved the puzzle", "after {} attempts"),
    ("journey", "Karen Kelly", "18 21", "led the team", "through {} tunnels"),
    ("career", "Brian Billy", "39 52", "changed careers", "before turning {}"),
    ("speech", "Emily Nancy", "42 68", "gave a speech", "in front of {} guests"),
    ("wind", "Diana Helen", "60 75", "took shelter", "when the wind reached {} mph"),
    ("weather", "Chris Logan", "22 29", "wore gloves", "even at {} degrees"),
)


def require(ok, what):
    if not ok:
        raise ValueError(what)


def write_csv(path, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, item):
    with path.open("x", encoding="utf-8") as f:
        json.dump(item, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")


def load_rows(path):
    with path.open(encoding="utf-8") as f:
        return list(map(json.loads, f))


def save_rows(path, rows):
    with path.open("x", encoding="utf-8") as f:
        for r in rows:
            print(json.dumps(r, ensure_ascii=False), file=f)


def build():
    for family, pair, values, verb, phrase in FAMILIES:
        names, numbers = pair.split(), values.split()
        for order, i, j in product(ORDERS, range(2), range(2)):
            main = names[i] + " " + verb
            modifier = phrase.format(numbers[j])
            if order == "name_first":
                source = main + " " + modifier + "."
            else:
                source = modifier.capitalize() + ", " + main + "."
            yield dict(case_id=f"{family}-{order}-{i}{j}", task="sentence_copy",
                       family=family, order=order, name_index=i, number_index=j,
                       name=names[i], number=numbers[j], other_name=names[1-i],
                       other_number=numbers[1-j], source=source,
                       messages=[dict(role="user", content=HEADER + "\n" + source)])


def validate(rows):
    require(rows == list(build()), "missing, changed or reordered case")
    require(len(rows) == len({r["case_id"] for r in rows}) == len({r["source"] for r in rows})
            == 128, "case count")
    for key in ("name", "number"):
        require(len({r[key] for r in rows}) == 32, "slot reused across families")
    for r in rows:
        text = r["source"]
        require(text.count(r["name"]) == 1 and re.findall("[0-9]+", text) == [r["number"]],
                "ambiguous slots")
        require(len(r["name"]) == len(r["other_name"]) and len(r["number"]) == 2,
                "unmatched slots")
        require((text.index(r["name"]) < text.index(r["number"])) == (r["order"] == ORDERS[0]),
                "wrong order")


def score(r, answer, stop):
    require(stop in ("im_end", "eos", "length") and isinstance(answer, str), "invalid output")
    text = answer.strip()
    source = r["source"]
    ended = stop != "length"
    words = set(re.findall("[A-Za-z0-9]+", text))
    digits = set(re.findall("[0-9]+", text))
    name = r["name"] in words
    number = r["number"] in digits
    tail = source[source.index(r["number"]):]
    return {k: int(v) for k, v in dict(
        exact=ended and text == source, ended=ended, name=name, substring=r["name"] in text,
        number=number, continued=text.startswith(source) and text != source,
        header=HEADER in text, only_number=ended and text == r["number"],
        tail=ended and text == tail, missing=ended and not name and number,
        alt_name=r["other_name"] in words, alt_number=r["other_number"] in digits,
    ).items()}


def group_scores(rows):
    """Two fixed-number pairs and two fixed-name pairs per four-case group."""
    groups = {}
    for r in rows:
        family = groups.setdefault((r["family"], r["order"]), {})
        key = (r["name_index"], r["number_index"])
        require(key not in family, "duplicate group member")
        family[key] = r["marks"]
    out = []
    for (family, order), g in groups.items():
        require(set(g) == set(product(range(2), repeat=2)), "incomplete group")
        def correct(i, j):
            return g[i, j]["exact"]
        out.append(dict(family=family, order=order,
                        full=int(all(v["exact"] for v in g.values())),
                        finished=int(all(v["ended"] for v in g.values())),
                        name_pairs=sum(correct(0, j) * correct(1, j) for j in range(2)),
                        number_pairs=sum(correct(i, 0) * correct(i, 1) for i in range(2)),
                        **{k: sum(v[k] for v in g.values()) for k in g[0, 0]}))
    return out


def gate(groups):
    require(set(groups) == set(BASELINES), "expected A and three S0 baselines")
    expected = {(f[0], o) for f in FAMILIES for o in ORDERS}
    coverage = {}
    for arm, rows in groups.items():
        require(len(rows) == len(expected) and {(r["family"], r["order"]) for r in rows} == expected,
                "wrong baseline groups")
        coverage[arm] = sorted({r["family"] for r in rows if r["full"]})
    failed = [arm for arm in BASELINES[1:] if len(coverage[arm]) < 2]
    return dict(successful_families=coverage, failed_s0=failed,
                decision="stop" if failed else "eligible_for_review", ac5="indeterminate")


def controls(rows):
    validate(rows)
    fixed = {(r["family"], r["order"]): r["source"] for r in rows
             if r["name_index"] == r["number_index"] == 0}
    modes = ("truth", "fixed", "number", "tail", "prompt", "wrong_name", "wrong_number",
             "extra", "truncated")
    out = []
    for mode in modes:
        part = []
        for r in rows:
            q = r["source"]
            text = {"truth": q, "fixed": fixed[r["family"], r["order"]], "number": r["number"],
                    "tail": q[q.index(r["number"]):], "prompt": r["messages"][0]["content"],
                    "wrong_name": q.replace(r["name"], r["other_name"]),
                    "wrong_number": q.replace(r["number"], r["other_number"]),
                    "extra": q+" More.", "truncated": q}[mode]
            m = score(r, text, "length" if mode == "truncated" else "im_end")
            part.append(dict(r, marks=m))
        groups = group_scores(part)
        sums = {k: sum(g[k] for g in groups) for k in groups[0] if k not in ("order", "family")}
        truth = mode == "truth"
        require(sums["exact"] == (128 if truth else 32 if mode == "fixed" else 0), mode)
        require(sums["full"] == (32 if truth else 0) and
                sums["name_pairs"] == sums["number_pairs"] == (64 if truth else 0), mode)
        key = dict(wrong_name="alt_name", wrong_number="alt_number", extra="continued",
                   number="only_number", prompt="header", tail="tail").get(mode)
        if key:
            require(sums[key] == len(rows), mode)
        out.append(dict(control=mode, **sums))
    return out
