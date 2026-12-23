"""Additional CPU controls for the literal last date and the within-event role reversal."""
from pathlib import Path
import sys
import json

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/"snapshot"))
from role_controls import DATES, ROLES, group_by_table, require, score

rows=list(map(json.loads,(root/"cases/pilot.jsonl").read_text().splitlines()))
tables=[g for g in group_by_table(rows).values() if g[0]["task"]=="event"]
require(len(tables)==96,"event count")
for rule in ("first_date","last_date","last_number","reversed_dates"):
    total=triples=complete=0
    for group in tables:
        marks=[]
        for row in group:
            first=ROLES[row["reverse"]]
            last=ROLES[1-row["reverse"]]
            values=row["bindings"]
            f=row["field"]
            swapped=DATES[1-DATES.index(f)] if f in DATES else f
            text={"first_date":values[first]["day"],"last_date":values[last]["deadline"],
                  "last_number":values[last]["capacity"],"reversed_dates":values[row["role"]][swapped]}[rule]
            m=score(row,text,"im_end")
            if rule=="reversed_dates":
                require(m["swapped_date"]==(f in DATES),"incorrect date-swap detection")
            marks.append(m["clear"])
        total+=sum(marks)
        triples+=int(all(marks[:3]))+int(all(marks[3:]))
        complete+=int(all(marks))
    require(not triples and not complete,"shortcut passed a group")
    print(rule,"hits",total,"triples",triples,"tables",complete)
