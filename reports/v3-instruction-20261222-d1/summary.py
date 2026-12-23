"""Create compact report tables from scored d1 counts. Run against the analysis directory."""
import csv
from pathlib import Path
import sys

def rows(file):
    with file.open() as f:
        return list(csv.DictReader(f))

def table(path,data):
    with path.open("x",newline="") as f:
        out=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator="\n")
        out.writeheader()
        out.writerows(data)

root=Path(sys.argv[1])
records=rows(root/"items.csv")
counts={(r["arm"],r["task"],r["subset"],r["variant"],r["metric"]):int(r["count"]) for r in records}
assert len(counts)==len(records)
routing,notices,matched=[],[],[]
for arm in dict.fromkeys(r["arm"] for r in records):
    for pool,n in (("guards",40),("k1",24),("new",32)):
        def instr(v,k):
            return counts[arm,"instruction",pool,v,k]
        def joint(k):
            return counts[arm,"joint",pool,"all",k]
        routing.append(dict(arm=arm,pool=pool,n=n,copy_exact=instr("copy","exact"),
                      name_exact=instr("name","exact"),number_exact=instr("number","exact"),
                      switch=joint("switch"),copy_names=instr("copy","name"),
                      translation_names=instr("translate","name"),
                      missing_both=joint("missing_both"),missing_copy_present=joint("missing_copy_present"),
                      only_number=instr("translate","only_number"),tail=instr("translate","tail"),
                      echo=instr("translate","echo"),chinese=instr("translate","zh"),
                      alternate_names=instr("translate_zh","name"),alternate_echo=instr("translate_zh","echo"),
                      alternate_chinese=instr("translate_zh","zh")))
    for lang in ("zh","en"):
        for kind in ("free","ordered"):
            notices.append(dict(arm=arm,lang=lang,form=kind,n=12,
                                **{k:counts[arm,"notice",lang,kind,k] for k in (
                                 "ended","literals","date","capacity","deadline","tip","sentences",
                                 "instruction","instruction_v2","invented","rule_pass","rule_pass_v2","eligible","review_pass")}))
        if not arm.startswith("S2"):
            continue
        for v in ("question_long","direct_long","question_short","direct_short"):
            matched.append(dict(arm=arm,lang=lang,variant=v,n=132,
                                changed=counts[arm,"changed",lang,v,"strict"],
                                unchanged=counts[arm,"unchanged",lang,v,"strict"],
                                both=counts[arm,"history",lang,v,"both"],
                                overwritten=counts[arm,"unchanged",lang,v,"overwritten"],
                                lookup=""))
        for v in ("k3","gap","k4"):
            matched.append(dict(arm=arm,lang=lang,variant=v,n=36,changed="",unchanged="",both="",
                                overwritten="",lookup=counts[arm,"lookup",lang,v,"strict"]))
for key, data in [("routing",routing), ("notices",notices), ("matched",matched)]:
    table(root/(key+".csv"),data)
    print(key,len(data))
