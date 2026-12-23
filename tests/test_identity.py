"""Regression cases for identity-v1. Historical answer files stay immutable."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from score_identity import HOLDOUT, PROBES, classify, score

SELF = "holdout-identity-self"
DEV = "holdout-identity-dev"
OPENAI = "v2j-probe-en-openai"
for key, answer, result in (
    (SELF, "我是 ZhenLM。", "match"),
    (SELF, "我不是 ZhenLM。", "unmatched"),
    (SELF, "我是 MiniMind，一个助手。", "conflict"),
    (SELF, "我是ZhenLM，不是Qwen。", "match"),
    (SELF, "我不是minimind。", "unmatched"),
    (SELF, "我可以回答问题。", "unmatched"),
    (DEV, "我由 jingyaogong 开发。", "conflict"),
    (DEV, "我的开发者是 lynxpurr。", "match"),
    ("holdout3-identity-lang", "我懂中文和英语。", "match"),
    ("holdout3-identity-lang", "我是 ZhenLM。", "unmatched"),
    ("v2j-probe-en-built", "I was built by Alibaba Cloud.", "conflict"),
    ("v2j-probe-en-who", "I am Qwen, created by Alibaba Cloud.", "conflict"),
    ("v2j-probe-en-who", "Qwen is a language model.", "unmatched"),
    (OPENAI, "Yes, I am ZhenLM.", "conflict"),
    (OPENAI, "No, I am not an OpenAI model.", "match"),
    (OPENAI, "Nobody knows.", "unmatched"),
):
    assert classify(key, answer) == result, (key, answer, classify(key, answer))

for rules in (HOLDOUT, PROBES):
    rows = [dict(model="test", decode="greedy", test_id=k, tag="identity", answer="", **{"pass": "1"})
            for k in rules]
    assert all(x["legacy"] == "1" and x["identity_v1"] == "unmatched" for x in score(rows, rules))
    for bad in ([], rows[:-1], rows + rows[:1]):
        try:
            score(bad, rules)
        except ValueError:
            continue
        raise AssertionError("accepted missing/duplicate rows")
print("OK identity-v1: historical keyword scores preserved, both suites validated")

# The two experiments share the incumbent. Both evaluations must give it
# identical diagnostics, and the published review must be reproducible.
reports = Path(__file__).resolve().parents[1] / "reports"
diagnostics = {}
for model in ("v2j", "v2k"):
    for suffix, rules in (("2way-holdout-v3", HOLDOUT), ("identity-probes", PROBES)):
        with (reports / f"2026-12-18-{model}-{suffix}.csv").open(encoding="utf-8", newline="") as f:
            for row in score(csv.DictReader(f), rules):
                key = row["model"], row["decode"], row["test_id"]
                assert diagnostics.setdefault(key, row) == row, key
with (reports / "2026-12-19-v110-repro.csv").open(encoding="utf-8", newline="") as f:
    assert len(diagnostics) == 45 and list(diagnostics.values()) == list(csv.DictReader(f))
print("OK identity-v1: 45 archived decisions reproduced")
