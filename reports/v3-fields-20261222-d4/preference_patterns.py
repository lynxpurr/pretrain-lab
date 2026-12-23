"""Post-hoc preferences on the balanced two-role task, without model calls."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import json
import sys

ROOT=Path(__file__).resolve().parent
ARMS=("A","S0_42","S0_43","S0_44")


def classify(rows):
    assert len(rows)==8 and len({(c["role"],c["reverse"],c["swaps"]) for c,_ in rows})==8
    matches=[]
    for c,nll in rows:
        if nll["target"]==nll["other"]:
            return "tie"
        alt="A" if c["role"]=="B" else "B"
        role=c["role"] if nll["target"]<nll["other"] else alt
        matches.append((role, c["bindings"][role]["value"], int(role=="B") ^ c["reverse"], role==c["role"]))
    roles,values,positions,queries=map(set,zip(*matches))
    if len(queries)==1:
        return "target" if True in queries else "opposite"
    if len(roles)==1:
        return "role_"+next(iter(roles))
    if len(values)==1:
        return "fixed_value"
    if len(positions)==1:
        return "last" if 1 in positions else "first"
    return "mixed"


def controls(rows):
    tests={"target":lambda c:c["role"], "opposite":lambda c:"B" if c["role"]=="A" else "A",
           "role_A":lambda c:"A","role_B":lambda c:"B",
           "first":lambda c:"B" if c["reverse"] else "A","last":lambda c:"A" if c["reverse"] else "B",
           "fixed_value":lambda c:min(c["bindings"],key=lambda k:c["bindings"][k]["value"])}
    for name,select in tests.items():
        assert classify([(c,dict(target=int(select(c)!=c["role"]),other=int(select(c)==c["role"])))
                         for c,_ in rows])==name
    assert classify([(c,dict(target=1,other=1)) for c,_ in rows])=="tie"


def main(dest):
    cases=list(map(json.loads,(ROOT/"cases/pilot.jsonl").read_text().splitlines()))
    out=[]
    for arm in ARMS:
        data=defaultdict(list)
        for c,a in zip(cases,map(json.loads,(ROOT/f"{arm}.jsonl").read_text().splitlines()),strict=True):
            assert c["case_id"]==a["case_id"]
            if c["task"] in ("names","codes"):
                data[c["task"],c["lang"],c["unit"]].append((c,a["nll"]))
        for (task,lang,unit),rows in data.items():
            controls(rows)
            out.append(dict(arm=arm,task=task,lang=lang,unit=unit,pattern=classify(rows)))
    assert len(out)==128
    with dest.open("x",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=out[0].keys(),lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    for arm in ARMS:
        for task in ("names","codes"):
            for lang in ("zh","en"):
                cnt=Counter(r["pattern"] for r in out if (r["arm"],r["task"],r["lang"])==(arm,task,lang))
                print(arm,task,lang,dict(cnt))


if __name__=="__main__":
    main(Path(sys.argv[1]))
