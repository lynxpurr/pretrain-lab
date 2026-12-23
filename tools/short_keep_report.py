"""Item-level paired retention comparisons and a separate, deduplicated review."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_cases import read_rows
from short_cross_report import checked, paired_counts
from short_eval import digest, table
from short_keep import generate, ITEMS, norm, score
from short_paired_cases import ARMS, SEEDS, K2, translations

LONG = (*ITEMS["long"], "ended", "pass")
TR = (*ITEMS["translate"], "ended", "pass", "echo")
PREF = ("both", "hits", "margin")


def candidate(row):
    """High-recall screen within the frozen literal, sentence and language gates."""
    return (not row["item_fabricated"] and all(row["item_"+k] == 1 for k in
            ("ended", "date", "capacity", "sentences", "language")) and row["item_deadline"] != 0)


def uid(row):
    fields = [row["case_id"], row["answer"], row["stop"]]
    return hashlib.sha256(json.dumps(fields, ensure_ascii=False).encode()).hexdigest()[:16]


def ballots(notices):
    pool = {}
    for rows in notices.values():
        for row in rows:
            if candidate(row):
                entry = dict(uid=uid(row), question=row["messages"][0]["content"], answer=row["answer"])
                assert pool.setdefault(uid(row), entry) == entry
    return [pool[key] for key in sorted(pool)]


def adjudicate(notices, path, dest):
    with path.open() as f:
        labels = list(csv.DictReader(f))
    answers = {r["uid"]: r["judgment"] for r in labels}
    if (len(answers) != len(labels) or any(not r["reason"].strip() or not r["judgment"].strip() for r in labels)
            or set(answers) != {r["uid"] for r in ballots(notices)}):
        raise ValueError("Missing, duplicate or invalid review decision")
    mapping = []
    for (arm, limit), rows in notices.items():
        for r in rows:
            assert not r["item_pass"] or candidate(r)
            judgment = answers.get(uid(r), "screened_out")
            r["item_review"] = int(judgment == "pass")
            if candidate(r):
                mapping.append(dict(arm=arm, limit=limit, uid=uid(r), case_id=r["case_id"],
                                    rule_pass=r["item_pass"], judgment=judgment))
    table(dest/"reviewed.csv", mapping)


def preferences(rows):
    """Require the preferred candidate to switch when the source changes."""
    pairs = defaultdict(dict)
    for row in rows:
        key = (row["base"], row["factor"], row["lang"])
        assert row["side"] not in pairs[key]
        pairs[key][row["side"]] = row
    for (i, factor, lang), pair in pairs.items():
        a, b = pair[0], pair[1]
        assert a["reference"] == b["foil"] and b["reference"] == a["foil"]
        assert a["source"] != b["source"] and a["reference"] != b["reference"]
        margins = [r["foil_loss"]-r["loss"] for r in (a, b)]
        assert all(math.isfinite(n) for n in margins)
        hits = sum(d > 0 for d in margins)
        yield dict(base=i, factor=factor, lang=lang, case_id=f"{i}-{lang}-{factor}",
                   item_both=int(hits == 2), item_hits=hits, item_margin=sum(margins)/2)


def read(folder, extended=True):
    cases = generate()
    assert read_rows(folder/"cases/k1.jsonl") == cases
    notices, translations_k1, prefs = {}, {}, {}
    for arm in ARMS:
        meta, rows = checked(folder, arm, "k1", cases, score)
        assert meta["long_limit"] == 128 and meta["translate_limit"] == 64
        notices[arm, 128] = [r for r in rows.values() if r["task"] == "long"]
        translations_k1[arm] = [dict(**r, item_echo=int(norm(r["answer"]) == norm(r["source"])))
                                for r in rows.values() if r["task"] == "translate"]
        if not extended:
            continue
        probe = json.loads((folder/f"{arm}-probe.json").read_text())
        assert probe["model"] == arm and probe["sha256"] == meta["sha256"]
        assert probe["tokenizer"] == meta["tokenizer"] and probe["long_limit"] == 256
        for name, sha in probe["hashes"].items():
            path = folder/name
            if name == "contrast.jsonl":
                path = folder/"cases"/name
            elif name.endswith(".py"):
                path = Path(__file__).with_name(name)
            assert digest(path) == sha
        long = read_rows(folder/f"{arm}-zh256.jsonl")
        zh = [r for r in notices[arm, 128] if r["lang"] == "zh"]
        for r, prev in zip(long, zh, strict=True):
            marks = score(prev, r["answer"], r["stop"])
            assert all(prev[k] == v for k, v in r["prefix128"].items())
            assert all(r[k] == v for k, v in marks.items())
            assert all(r[k] == v for k, v in prev.items() if k not in marks and k not in r["prefix128"])
            if prev["stop"] != "length":
                assert all(r[k] == v for k, v in prev.items())
        notices[arm, 256] = long
        tr = read_rows(folder/f"{arm}-contrast.jsonl")
        for case, row in zip(translations(), tr, strict=True):
            assert all(row[k] == v for k, v in case.items())
        prefs[arm] = list(preferences(tr))
    return notices, translations_k1, prefs


def groups(notices, tr, prefs, reviewed):
    for (arm, limit), rows in notices.items():
        metrics = LONG + (("review",) if reviewed else ())
        yield "notice", arm, limit, "all", rows, metrics
        for level in (1, 2, 3):
            yield "notice", arm, limit, f"L{level}", [r for r in rows if r["level"] == level], metrics
    for arm, rows in tr.items():
        yield "generate", arm, 64, "all", rows, TR
        yield "generate", arm, 64, "no_tomorrow", [
            r for r in rows if r["time_target"] not in ("明天", "tomorrow")], TR
    for arm, rows in prefs.items():
        for factor in ("number", "negation", "time"):
            yield "contrast", arm, 0, factor, [r for r in rows if r["factor"] == factor], PREF


def summarize(notices, tr, prefs, dest, reviewed):
    summary, effects, obs = [], [], {}
    for task, arm, limit, subset, rows, metrics in groups(notices, tr, prefs, reviewed):
        for lang in ("zh", "en", "both"):
            if (limit == 256 and lang != "zh") or (task == "contrast" and lang == "both"):
                continue
            group = [r for r in rows if lang in ("both",r["lang"])]
            for metric in metrics:
                part = [r for r in group if r["item_"+metric] is not None]
                if not part:
                    continue
                key = (task, arm, limit, subset, lang, metric)
                ids = [r["case_id"] for r in part]
                units = [r["base"] if task == "contrast" else int(r["case_id"].split("-")[2]) for r in part]
                vals = [r["item_"+metric] for r in part]
                obs[key] = ids, units, vals
                total = len(vals)*(2 if metric == "hits" else 1)
                summary.append(dict(task=task, arm=arm, limit=limit, subset=subset, lang=lang,
                                    metric=metric, units=len(set(units)), n=total,
                                    count="" if metric == "margin" else sum(vals),
                                    mean=round(sum(vals)/total, 6)))

    for key, (ids, units, vals) in obs.items():
        task, arm, limit, subset, lang, metric = key
        if metric in ("hits", "margin"):
            continue
        controls = []
        if arm.startswith("S2"):
            controls.append(("S0"+arm[2:],limit))
        if limit == 256:
            controls.append((arm,128))
        for baseline, budget in controls:
            ref_ids, blocks, ref = obs[task, baseline, budget, subset, lang, metric]
            assert ids == ref_ids and units == blocks
            effects.append(dict(task=task, lhs=arm, rhs=baseline, limit=limit, baseline_limit=budget,
                                subset=subset, lang=lang, metric=metric, **paired_counts(vals, ref, units)))
    table(dest/"items.csv", summary)
    table(dest/"paired.csv", effects)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=("baseline", "screen", "report"))
    p.add_argument("--folder", type=Path, default=K2)
    p.add_argument("--dest", type=Path, required=True)
    p.add_argument("--labels", type=Path)
    args = p.parse_args()
    args.dest.mkdir(exist_ok=True)
    notices, tr, prefs = read(args.folder, args.operation != "baseline")
    if args.operation == "screen":
        table(args.dest/"anonymous.csv", ballots(notices))
    else:
        if args.operation == "report":
            if not args.labels:
                p.error("report requires --labels")
            adjudicate(notices, args.labels, args.dest)
        summarize(notices, tr, prefs, args.dest, args.operation == "report")
