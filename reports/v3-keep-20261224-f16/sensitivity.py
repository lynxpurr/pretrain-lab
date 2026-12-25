"""Independent ledger counts and post-hoc sensitivity checks. No model dependencies."""
from collections import Counter
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def table(name):
    with (ROOT/name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with path.open("x",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def check(condition):
    if not condition:
        raise ValueError("inconsistent F16 ledger")


def part(rows, spec):
    sel = [r for r in rows if r["pool"] == spec["pool"] and r["lang"] == spec["lang"] and
           r["status"] not in ("extended","reused")]
    if spec["subset"] == "clean_time":
        sel = [r for r in sel if r["conflict"] == "0"]
    elif spec["subset"] == "corrected":
        sel = [r for r in sel if r["status"] == "corrected"]
    else:
        check(spec["subset"] == "all")
    return sel


def main(dest):
    ledgers = {task:table("tables/"+task+"_ledger.csv") for task in ("translate","long")}
    rows = ledgers["translate"] + ledgers["long"]
    check(len({(r["arm"],r["pool"],r["case_id"]) for r in rows}) == len(rows) == 3612)
    check(Counter(r["status"] for r in rows) == dict(extended=252,reused=420,corrected=56,original=2884))
    verified = {(d["uid"],d["judgment"]) for d in table("decisions.csv")}
    check(len(verified) == 90 and verified ==
          {(r["uid"], r["verdict"]) for r in rows if r["review"]=="additional"})
    for r in rows:
        check((r["verdict"] == "pass") == (r["confirmed"] == "1"))
        if r["wide"] == "1" or r["proxy"] == "1":
            check(r["review"] in ("additional","historical"))
    counts = []
    for task, ledger in ledgers.items():
        fields = (["ended","literal","ended_literal","source_echo","source_in_answer","clean",
                   "directed","negative","negative_joint","joint","proxy","reference"]
                  if task=="translate" else
                  ["ended","literals","clean","role","factual","advice","proxy"])
        for view in ("nonrepeat", "without_conflicts"):
            for lang in ("en","zh","both"):
                sub = [r for r in ledger if r["status"] not in ("extended","reused") and
                       (view=="nonrepeat" or r["conflict"]=="0") and lang in ("both",r["lang"])]
                counts.append(dict(task=task,view=view,lang=lang,n=len(sub),
                                   **{k:sum(int(r[k]) for r in sub) if k in fields else ""
                                      for k in ("ended","literal","ended_literal","source_echo",
                                                "source_in_answer","literals","clean","directed","negative",
                                                "negative_joint","joint","reference","role","factual",
                                                "advice","proxy")},
                                   wide=sum(int(r["wide"]) for r in sub),
                                   reviewed=sum(int(r["reviewed"]) for r in sub),
                                   confirmed=sum(r["verdict"]=="pass" for r in sub)))
    gates = table("tables/feasibility.csv")
    check(len(gates) == 17)
    limits = []
    for spec in gates:
        sample = part(ledgers[spec["task"]], spec)
        for definition, accepted in (("recorded", {"pass"}),
                                     ("allow_extra_sentences", {"pass","content_only"}),
                                     ("remove_borderline", {"pass"})):
            row = {k:spec[k] for k in ("task","pool","lang","subset")}
            row["variant"] = definition
            for seed in ("42","43","44"):
                subset = [r for r in sample if r["arm"]=="S0_"+seed]
                check(len(subset) == int(spec["n"]) and len({r["unit"] for r in subset}) == int(spec["units"]))
                supported = {r["unit"] for r in subset if r["verdict"] in accepted and not
                             (definition=="remove_borderline" and r["pool"]=="k1" and
                              r["case_id"]=="long-en-03-L2")}
                row["families_"+seed] = len(supported)
                if definition == "recorded":
                    check(len(supported) == int(spec["success_units_"+seed]))
            ok = all(row["families_"+seed] >= 2 for seed in ("42","43","44"))
            row["eligible"] = int(ok)
            if definition == "recorded":
                check((spec["decision"] == "review_design") == ok)
            limits.append(row)
    dest.mkdir()
    save(dest/"counts.csv", counts)
    save(dest/"sensitivity.csv", limits)
    print("Independent review, nonrepeat counts and", len(limits), "feasibility checks verified")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
