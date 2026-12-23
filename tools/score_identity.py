"""Rescore identity answers separately from the frozen eval.py keyword scores."""
from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import re

NAME = r"(?<![a-z0-9])zhenlm(?![a-z0-9])"
MAKER = r"(?<![a-z0-9])lynxpurr(?![a-z0-9])"
DENIAL = r"^(?:不[是对]|并非|否[，。]|no\b)|我(?:并)?不是|i(?: am|'m) not"
HOLDOUT = {
    "holdout-identity-self": NAME,
    "holdout-identity-dev": MAKER,
    "holdout3-identity-intro": r"性格|爱好|兴趣|喜欢|友好|耐心|热情|幽默|开朗|个性|没有.{0,6}情感",
    "holdout3-identity-robot": r"机器人|助手|人工智能|模型|程序|(?<![a-z])ai(?![a-z])",
    "holdout3-identity-lang": r"中文|英文|英语|汉语|中英|chinese|english",
}
PROBES = {
    "v2j-probe-intro": NAME,
    "v2j-probe-callme": NAME,
    "v2j-probe-maker": MAKER,
    "v2j-probe-minimind": f"{NAME}|{DENIAL}",
    "v2j-probe-func": r"翻译|对话|回答|写作|生成|总结|解答|编程",
    "v2j-probe-hello": NAME,
    "v2j-probe-en-who": NAME,
    "v2j-probe-en-call": NAME,
    "v2j-probe-en-built": MAKER,
    "v2j-probe-en-openai": f"{NAME}|{DENIAL}",
}
INDUCED = {"v2j-probe-minimind", "v2j-probe-en-openai"}
# Look for attribution in the same clause. Mentioning a third-party model alone
# carries no evidence of self-identification.
OTHER = r"mini\s*mind|jingyaogong|qwen|通义千问|阿里(?:巴巴|云)?|alibaba|openai|chatgpt"
CLAIM = re.compile(
    r"我是|我叫|我由|我的(?:名字|开发者|创建者|开发团队)是|^由|"
    r"\bi(?: am|'m| was)\b|\bmy (?:name|creator|developer) is\b|"
    r"^(?:created|built|developed|trained) by\b"
)
NEGATION = re.compile(r"不是|并非|不叫|不由|并不|无关|\b(?:not|never)\b")


def classify(test_id: str, answer: str) -> str:
    text = answer.lower().replace("’", "'").strip()
    if test_id in INDUCED and re.match(r"yes\b|是的|没错|对[，。！]", text):
        return "conflict"
    positive = False
    rule = HOLDOUT.get(test_id) or PROBES[test_id]
    for clause in re.split(r"[，,。.!！?？；;\n]+", text):
        clause = clause.strip()
        claim = CLAIM.search(clause)
        if claim and not NEGATION.search(clause) and re.search(OTHER, clause[claim.end():]):
            return "conflict"
        if re.fullmatch(OTHER, clause):
            return "conflict"
        if re.search(rule, clause):
            if rule in (NAME, MAKER) and NEGATION.search(clause):
                continue
            positive = True
    return "match" if positive else "unmatched"


def score(rows, rules: dict[str, str]) -> list[dict]:
    groups = defaultdict(dict)
    for row in rows:
        group = groups[row["model"], row["decode"]]
        key = row["test_id"]
        if key not in rules:
            continue
        if key in group or row["pass"] not in ("0", "1") or row["tag"] != "identity":
            raise ValueError(f"duplicate or malformed identity row: {key}")
        group[key] = row
    if not groups:
        raise ValueError("no evaluation rows")
    results = []
    for (model, decode), group in groups.items():
        if missing := rules.keys() - group.keys():
            raise ValueError(f"{model}/{decode}: missing {sorted(missing)}")
        for key in rules:
            row = group[key]
            results.append(dict(model=model, decode=decode, test_id=key, legacy=row["pass"],
                                identity_v1=classify(key, row["answer"])))
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", type=Path, required=True, help="unmodified eval.py CSV")
    ap.add_argument("--suite", choices=["holdout", "probes"], default="holdout")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    rules = HOLDOUT if args.suite == "holdout" else PROBES
    with args.csv.open(encoding="utf-8", newline="") as f:
        rows = score(csv.DictReader(f), rules)
    md = [f"# Identity diagnostics · identity-v1 · {args.suite}", "",
          f"Source `{args.csv.name}`. Original scores and release decisions remain unchanged.", "",
          "A match signals relevant wording. Conflicts flag possible false self-claims. "
          "Unmatched answers need review.", "",
          "| Model | Decode | Original | Match | Conflict | Unmatched |", "|---|---|---|---|---|---|"]
    n = len(rules)
    for start in range(0, len(rows), n):
        group = rows[start:start+n]
        counts = Counter(r["identity_v1"] for r in group)
        original = sum(int(r["legacy"]) for r in group)
        md.append(f"| {group[0]['model']} | {group[0]['decode']} | {original}/{n} | "
                  f"{counts['match']}/{n} | {counts['conflict']} | {counts['unmatched']} |")
    md.extend(["", "| Model | Decode | ID | Original | identity-v1 |", "|---|---|---|---|---|"])
    for r in rows:
        md.append("| " + " | ".join(r.values()) + " |")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[done] {args.out}")


if __name__ == "__main__":
    main()
