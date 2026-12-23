"""Recompute the retrospective tables from the archived CSV/JSONL files only."""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

SOURCE = Path("reports/v3-sampler-20261221-s42")
ARMS = "ABC"
TASKS = ("copy", "lookup", "update", "json", "add", "evidence")


def save(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def classify(row):
    """Literal observations only. Do not replace the frozen content or strict flags."""
    ans = row["answer"].strip()
    task, expected = row["task"], row["expected"]
    allowed = "{" if task == "json" else "缺" if expected == "缺失" else "0123456789"
    compatible = not ans or ans[0] in allowed
    cut = row["stop"] == "length"
    case = task
    recent_only = ""
    if task == "update":
        current = row["messages"][-1]["content"]
        new, = re.findall("[0-9]+", current)
        old, other = re.findall("[0-9]+", row["messages"][0]["content"])
        assert len({old, other, new}) == 3 and expected in (other, new)
        case = "changed" if expected == new else "unchanged"
        numbers = re.findall("[0-9]+", ans)
        recent_only = int(set(numbers) == {new})
        if row["content"]:
            note = "唯一房号正确，含其他文字"
        elif numbers and numbers[-1] == expected:
            note = "末个房号正确，出现多次数值"
        elif recent_only:
            note = "只提到刚修改的房号，未给出保留值"
        else:
            note = "其他房号表现"
    elif cut:
        note = "截断且含目标值" if row["content"] else "截断，内容规则未命中"
    elif task == "add":
        note = "已结束，末个数字与和不符"
        assert re.findall("[0-9]+", ans)[-1] != expected
    elif task == "lookup" and "答案" in ans and expected in ans.rsplit("答案", 1)[-1]:
        note = "末句含正确仓位，之前复述多项"
    else:
        note = "已结束，未按要求给出唯一目标值"
    return dict(id=row["id"], task=task, subset=case, stop=row["stop"],
                strict=int(row["strict"]), format=int(row["format"]), content=int(row["content"]),
                ended_content=int(row["content"] and not cut), compatible_open=int(compatible),
                only_latest_number=recent_only, note=note)


def audit(dest):
    manifest = (SOURCE/"SHA256SUMS").read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == "d89846ad76814d256bdd0757faddab55586757bf8ccb7b0e5e40ece8b5206062"
    for line in manifest.decode().splitlines():
        digest, name = line.split("  ", 1)
        assert hashlib.sha256((SOURCE/name).read_bytes()).hexdigest() == digest, name
    cases = [json.loads(x) for x in (SOURCE/"cases.jsonl").read_text().splitlines()]
    assert len(cases) == len({r["id"] for r in cases}) == 192
    details, summary, flips = [], [], []
    for arm in ARMS:
        answers = [json.loads(x) for x in (SOURCE/f"{arm}.jsonl").read_text().splitlines()]
        for item, case in zip(answers, cases, strict=True):
            assert all(item[k] == v for k, v in case.items())
            assert item["stop"] in {"im_end", "eos", "length"}
            assert (item["answer_tokens"] == 64) == (item["stop"] == "length")
            details.append(dict(arm=arm, **classify(item)))
        for key in ("all", *TASKS, "changed", "unchanged"):
            rows = [r for r in details if r["arm"] == arm and key in ("all", r["task"], r["subset"])]
            assert len(rows) == (192 if key == "all" else 16 if key in ("changed","unchanged") else 32)
            line = dict(arm=arm, subset=key, n=len(rows))
            for metric in ("strict","format","content","ended_content","compatible_open"):
                line[metric] = sum(r[metric] for r in rows)
            line["truncated"] = sum(r["stop"] == "length" for r in rows)
            line["only_latest_number"] = sum(r["only_latest_number"] for r in rows) if key=="unchanged" else ""
            summary.append(line)
    for suite, n in [("eval-dev", 18), ("holdout-v3", 90)]:
        tables = {}
        for arm in ARMS:
            with (SOURCE/f"{arm}-{suite}.csv").open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            tables[arm] = {r["test_id"]: r for r in rows}
            assert len(tables[arm]) == len(rows) == n
            assert tables[arm].keys() == tables["A"].keys()
        for key, item in tables["A"].items():
            marks = {arm: tables[arm][key]["pass"] for arm in ARMS}
            if len(set(marks.values())) > 1:
                flips.append(dict(suite=suite, id=key, tag=item["tag"], **marks))
    save(dest/"items.csv", details)
    save(dest/"by-task.csv", summary)
    save(dest/"legacy-changes.csv", flips)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    audit(folder)
