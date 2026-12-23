"""Post-hoc surface checks over d4. Uses no tokenizer or model."""
from collections import defaultdict
from pathlib import Path
import csv
import json
import sys

ROOT=Path(__file__).resolve().parents[1]/"v3-fields-20261222-d4"


def inspect(c,a):
    if a["case_id"]!=c["case_id"]:
        raise ValueError("changed order")
    raw=a["answer"].strip()
    gold=c["value"]
    ended=a["stop"] in ("im_end","eos")
    query=c["messages"][0]["content"].splitlines()[-1]
    candidates={x for row in c.get("bindings",{}).values() for x in row.values()}|{gold}
    strict=int(ended and raw==gold)
    if strict!=a["marks"]["strict"]:
        raise ValueError("original score mismatch")
    return dict(ended=int(ended),strict=strict,empty=int(not raw),first_char=int(raw.startswith(gold[0])),
                start_target=int(raw.startswith(gold)),start_any=int(any(raw.startswith(v) for v in candidates)),
                starts_then_extra=int(raw.startswith(gold) and len(raw)>len(gold)),
                starts_then_cut=int(not ended and raw.startswith(gold)),query_present=int(query in raw),
                ended_query_present=int(ended and query in raw),
                eligible_continuation=int(not ended and gold.startswith(raw)))


def main(dest):
    cases=list(map(json.loads,(ROOT/"cases/pilot.jsonl").read_text().splitlines()))
    assert len(cases)==len({r["case_id"] for r in cases})==896
    rows=[]
    for arm in ("A","S0_42","S0_43","S0_44"):
        outputs=map(json.loads,(ROOT/f"{arm}.jsonl").read_text().splitlines())
        groups=defaultdict(list)
        for c,a in zip(cases,outputs,strict=True):
            m=inspect(c,a)
            task=c["task"]
            scope="copy" if task.startswith("literal_") else "event" if task=="event" else "binding"
            groups[task,c["lang"]].append(m)
            groups[scope,"all"].append(m)
        for (task,lang),part in sorted(groups.items()):
            totals={k:sum(r[k] for r in part) for k in part[0]}
            rows.append(dict(arm=arm,task=task,lang=lang,n=len(part),**totals))
    with dest.open("x",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    main(Path(sys.argv[1]))
