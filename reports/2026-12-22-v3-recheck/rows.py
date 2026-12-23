"""Run from the repository root with .venv-pre/bin/python -IB."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import json
import sys

sys.path.insert(0, str(Path("tools").resolve()))
from short_cases import read_rows, save_rows
import short_cross as cross
import short_keep as keep
from short_eval import TOKENIZER, digest, grade, paired, scores, table

r = Path("reports/v3-replication-20261221-r1")
p = Path("reports/v3-short-20261221-p1")
old = Path("reports/2026-12-21-s2-review")
new = Path("reports/2026-12-22-v3-replication-review")
arms = ["A", "S0_42", "S2_42", "S0_43", "S2_43", "S0_44", "S2_44"]
def csvrows(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def checked(path, name, split, score):
    src = path/"cases"/f"{split}.jsonl"
    out = path/f"{name}-{split}.jsonl"
    meta = json.loads(out.with_suffix(".json").read_text())
    assert meta["model"] == name and meta["cases"] == digest(src) and meta["outputs"] == digest(out)
    assert meta["tokenizer"] == digest(TOKENIZER) and meta["step"] == 3815
    assert meta["precision"] == "fp32" and not meta["system"] and meta["greedy"] and meta["stop_ids"] == [0,2]
    assert meta.get("base_scorer",meta["scorer"]) == digest("tools/short_eval.py")
    rows = read_rows(out)
    for case, row in zip(read_rows(src), rows, strict=True):
        assert all(row[k] == v for k,v in case.items())
        assert row["stop"] in {"length","eos","im_end"}
        if score:
            assert all(row[k] == v for k,v in score(case,row["answer"],row["stop"]).items())
    return meta, rows

pending = {r["uid"] for r in csvrows(r/"review/anonymous.csv") if r["screen"]=="inspect"}
judged = {a["uid"]:a["judgment"] for a in csvrows(old/"decisions.csv")}
labels = csvrows(new/"decisions.csv")
assert pending == {a["uid"] for a in labels} and len(labels) == len(pending) == 56
assert all(a["judgment"] == judged.get(a["uid"],a["judgment"]) and a["reason"] for a in labels)
assert len(pending & judged.keys()) == 5
print("UID: 56/56, 5 reused identically, 51 further decisions, 480 labels")
for arm in arms[3:]:
    rows = [a for a in csvrows(new/"labels.csv") if a["model"] == arm]
    assert len(rows)==120 and not any(int(a["pass"]) for a in rows)
    refs = csvrows(r/f"{arm}-reference.csv")
    assert {a["case_id"] for a in refs} == {a["case_id"] for a in rows} and len(refs)==120
    print(arm, Counter(a["screen"] for a in rows), "ended", sum(a["screen"]!="cut" for a in rows))
    for task in ("translate","long"):
        part=[a for a in refs if a["task"]==task]
        print(task, "reference preferred",sum(int(a["lower_reference_nll"]) for a in part),
              "mean nll",round(sum(float(a["loss"]) for a in part)/len(part),5))
keys, dev = {}, {}
for arm in arms:
    name = arm.removesuffix("_42")
    path = r if name==arm and arm!="A" else p
    for split in ("dev","pilot","levels","guards"):
        meta,rows=checked(path,name,split,grade if split!="guards" else None)
        ck=(meta["checkpoint"],meta["sha256"])
        assert keys.setdefault(arm,ck)==ck
        if split!="guards":
            assert scores(rows)==meta["metrics"]
        if split=="dev":
            dev[arm]=rows
    print(arm,"checked 384+64+128+120")
print("S2_44 - S2_43",paired(dev["S2_44"],dev["S2_43"]))
for split,path,models,report in [
    ("main",Path("out/v3-cross/20261222-e1"),arms,Path("reports/v3-cross-20261222-e1")),
    ("pilot",Path("out/v3-cross/20261222-e1"),["A","S0_44","S2_44"],Path("out/v3-cross/20261222-e1")),
    ("k1",Path("out/v3-keep/20261222-k1"),["A","S0_42","S2_44"],Path("reports/v3-keep-20261222-k1"))]:
    cases=read_rows(path/"cases"/f"{split}.jsonl")
    k1=split=="k1"
    if k1:
        assert keep.validate(cases)==120 and cases==keep.generate()
    else:
        plan=json.loads((path/"cases"/f"{split}-plan.json").read_text())
        assert cross.validate(cases)==plan["records"] and cross.controls(cases)==plan["controls"]
        generated,design,hits=cross.generate(plan["subset"],plan["per_cell"],plan["seed"])
        assert cases==generated and design==plan["plan"] and hits==plan["corpus_name_hits"]
    with TemporaryDirectory() as dest:
        tmp=Path(dest)
        for arm in models:
            meta,rows=checked(path,arm,split,keep.score if k1 else grade)
            assert keys[arm]==(meta["checkpoint"],meta["sha256"])
            assert meta["scorer" if k1 else "generator"]==digest(keep.__file__ if k1 else cross.__file__)
            (tmp/f"{arm}-{split}.jsonl").symlink_to((path/f"{arm}-{split}.jsonl").resolve())
        (keep if k1 else cross).report(tmp,split,models)
        for f in tmp.glob("*.csv"):
            assert f.read_bytes()==(report/f.name).read_bytes()
        print(split,len(models)*len(cases),"rows, generation, metadata, scoring and tables OK")
