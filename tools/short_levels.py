"""Additional easier diagnostic after a floor on the paired score. Never pooled with dev."""
import argparse
from pathlib import Path
import random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from short_cases import TASKS, validate, save_rows

def generate():
    rng=random.Random(88423)
    used=set()
    for idx in range(32):
        lang="zh" if idx<16 else "en"
        zh=lang=="zh"
        family=lang+("_easy" if idx%2==0 else "_two_digits")
        group=f"{family}-{idx:02d}"
        a,b=(["杏仁","核桃"] if zh else ["Otter","Moose"])[::(-1)**(idx//2%2)]
        v=list(map(str,rng.sample(range(1,10) if idx%2==0 else range(10,100),8)))
        swap=next(j for j,z in enumerate(v) if (lang,z) not in used)
        v[0],v[swap]=v[swap],v[0]
        used.add((lang,v[0]))
        c,d=["红豆","绿豆"] if zh else ["Moth","Ox"]
        flag=(idx//4)%2
        target=[a,b][flag]
        table={a:v[1], b:v[2],c:v[6],d:v[7]}
        previous={a:v[3], b:v[4]}
        update=[a,b][(idx//8)%2]
        other=b if update==a else a
        new=v[5]
        history=(f"{a}得{v[3]}分，{b}得{v[4]}分。" if zh else
                 f"{a} scored {v[3]}. {b} scored {v[4]}.")
        for task in TASKS:
            key=""
            messages=[]
            if task=="copy":
                gold=v[0]
                src={"literal":gold}
                q=f"直接写数字{gold}。" if zh else f"Output the number {gold} only."
            elif task=="lookup":
                key=target
                src=table
                gold=table[key]
                q=(f"{c}得{v[6]}分，{a}得{v[1]}分，{b}得{v[2]}分，{d}得{v[7]}分。{key}几分？只答数字。" if zh else
                   f"{c} scored {v[6]}. {a} scored {v[1]}. {b} scored {v[2]}. {d} scored {v[7]}. Score for {key}? Just the number.")
            else:
                key=update if task=="changed" else other
                src={"history":previous,"change":{update:new}}
                gold=new if task=="changed" else previous[other]
                messages=[dict(role="user",content=history),dict(role="assistant",content="收到比分。" if zh else "Scores noted.")]
                q=(f"{update}改为{new}分。{key}几分？只答数字。" if zh else
                   f"{update} now has {new}. Score for {key}? Just the number.")
            messages.append(dict(role="user",content=q))
            yield dict(family_id=family,group_id=group,case_id=group+"-"+task,lang=lang,
                       task=task,target=key,source=src,messages=messages,expected=gold)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path)
    items=list(generate())
    validate(items)
    assert len({str(r["messages"]) for r in items})==128
    save_rows(p.parse_args().dest,items)
