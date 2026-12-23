"""Within-record variants for V3-05e/e2 and crossed translation candidates for 05f/k2."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from short_audit import Audit, control, legacy, norm, packed
from short_cases import read_rows, save_rows
from short_cross import DOMAINS, TEXT, validate
from short_eval import grade
from short_keep import BASES, PEOPLE

E1 = Path("out/v3-cross/20261222-e1")
K1 = Path("out/v3-keep/20261222-k1")
E2 = Path("out/v3-cross/20261222-e2")
K2 = Path("out/v3-keep/20261222-k2")
SEEDS = (42, 43, 44)
ARMS = ["A"] + [f"S{s}_{seed}" for seed in SEEDS for s in (0, 2)]


def rewrite(row, variant, messages, **kwargs):
    """Retain e1 metadata as the join key. Only reuse a response for the identical prompt."""
    original = row["messages"] == messages
    return {**row, **kwargs, "messages": messages, "variant": variant,
            "original": original, "origin": row["case_id"], "case_id": row["case_id"]+"-"+variant}


def variants(row):
    lang = row["lang"]
    text = TEXT[lang]
    sep = "，" if lang == "zh" else ", "

    def table(items):
        return sep.join(f"{key}={value}" for key, value in items)

    if row["task"] in ("changed", "unchanged"):
        source = row["source"]
        (entity, value), = source["change"].items()
        for h in (1, 2):
            prefix = text[f"P{h}"]
            update = prefix["change"].format(key=entity, new=value)
            for q in (1, 2):
                query = text[f"P{q}"]["query"].format(key=row["target"])
                messages = [dict(role="user", content=prefix["history"].format(
                                table=table(source["history"].items()))),
                            dict(role="assistant", content=prefix["ack"]),
                            dict(role="user", content=update + query)]
                yield rewrite(row, f"H{h}Q{q}", messages)
    elif row["task"] == "lookup" and row["k"] == 6:
        domain = next(d for d in DOMAINS if d[0] == row["domain"])
        for k in (2, 3, 4, 6):
            if k == 2 and row["position"] == "middle":
                continue
            slot = {"first": 0, "middle": k // 2, "last": k - 1}[row["position"]]
            start = row["slot"] - slot
            items = list(row["source"].items())[start:start+k]
            assert len(items) == k and items[slot] == (row["target"], row["expected"])
            prompt = text[row["phrasing"]]["lookup"].format(
                d=domain[int(lang == "en")], table=table(items), key=row["target"])
            yield rewrite(row, f"k{k}", [dict(role="user", content=prompt)],
                          k=k, slot=slot, source=dict(items))


def crossed(cases):
    validate(cases)
    out = []
    for case in cases:
        rows = list(variants(case))
        if not rows:
            continue
        assert sum(r["original"] for r in rows) == 1
        for row in rows:
            def hit(answer):
                return grade(row, answer, "im_end")["strict"]
            assert hit(row["expected"]) and not hit(row["messages"][-1]["content"])
            if row["task"] != "lookup":
                new, = row["source"]["change"].values()
                assert hit(new) == (row["task"] == "changed")
        out.extend(rows)
    pairs = defaultdict(dict)
    for r in out:
        pairs[r["record_id"], r["variant"], r["task"]][r["lang"]] = r
    for group in pairs.values():
        zh, en = group["zh"], group["en"]
        assert zh["expected"] == en["expected"] and zh["slot"] == en["slot"]
        for key in (["history", "change"] if zh["task"] != "lookup" else [None]):
            def values(r):
                source = r["source"]
                return list((source if key is None else source[key]).values())
            assert values(zh) == values(en)
    assert len(pairs)*2 == len(out) == 2376
    assert sum(not r["original"] for r in out) == 1776
    return out


def translations():
    """Two source sentences and a fixed pair of targets, separately for each direction."""
    rows = []
    for i, (za, zn, ea, en, zo, eo) in enumerate(BASES):
        name = PEOPLE[i]
        for factor in ("number", "negation", "time"):
            pair = []
            for second in (False, True):
                negative = second and factor == "negation"
                number = 61 + 2*i + int(second and factor == "number")
                zt, et = ("上周", "last week") if second and factor == "time" else ("昨天", "yesterday")
                pair.append((f"{name}{zt}{zn if negative else za}{number}{zo}。",
                             f"{name} {en if negative else ea} {number} {eo} {et}."))
            for lang in ("zh", "en"):
                direction = int(lang == "en")
                prefix = ("将下句译成英文，只给译文，保留人名和数字原样。" if direction else
                          "Translate this into Chinese. Keep the name and digits unchanged. "
                          "Give only the translation.")
                for j in range(2):
                    src = pair[j][1-direction]
                    ref, foil = pair[j][direction], pair[1-j][direction]
                    assert ref != foil
                    rows.append(dict(case_id=f"tr-{i}-{lang}-{factor}-{j}", base=i,
                                     task="translate", lang=lang, factor=factor, side=j,
                                     source=src, reference=ref, foil=foil,
                                     messages=[dict(role="user", content=prefix+"\n"+src)]))
    return rows


def audit(rows, dest):
    """Shared first turns and source anchors are intentional. Check all new strings."""
    control()
    assert len({r["case_id"] for r in rows}) == len(rows)
    by_prompt = {}
    for r in rows:
        key = tuple(norm(m["content"]) for m in r["messages"])
        expected = r.get("expected", r.get("reference"))
        assert by_prompt.setdefault(key, expected) == expected
    print("Rows", len(rows), "distinct conversations", len(by_prompt), flush=True)
    audit = Audit(rows)
    for source in (legacy(), packed(Path("out/v3-short/20261221-p1/s2"))):
        for record in source:
            audit.check(*record)
    audit.write(dest)


def prepare(e2, k2):
    cases = crossed(read_rows(E1/"cases/main.jsonl"))
    additions = [r for r in cases if not r["original"]]
    tr = translations()
    for folder in (e2, k2):
        (folder/"cases").mkdir(parents=True, exist_ok=True)
    save_rows(e2/"cases/design.jsonl", cases)
    save_rows(e2/"cases/added.jsonl", additions)
    save_rows(k2/"cases/contrast.jsonl", tr)
    print("e2", Counter(r["variant"] for r in cases), "k2", len(tr), flush=True)
    audit(additions + tr, e2/"overlap.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cross", type=Path, default=E2)
    parser.add_argument("--keep", type=Path, default=K2)
    args = parser.parse_args()
    prepare(args.cross, args.keep)
