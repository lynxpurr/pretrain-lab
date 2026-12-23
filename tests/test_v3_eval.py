"""Frozen synthetic screen, scoring controls and a small end-to-end comparison."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from v3_cases import TASKS, make_cases
from v3_eval import grade, compare, passes


def main():
    cases = make_cases()
    encoded = "".join(json.dumps(c, ensure_ascii=False)+"\n" for c in cases)
    assert hashlib.sha256(encoded.encode()).hexdigest() == (
        "893a0644e9d8c5b3a93d382dd3ce8cf64f012f4de0ce895b92ddea6256faac4d")
    assert len(cases)==192
    for r in cases:
        gold=r["expected"]
        text = gold if isinstance(gold,str) else json.dumps(gold)
        assert all(grade(r,text,"im_end").values())
        assert not grade(r,text,"length")["strict"]
        assert not grade(r,r["messages"][-1]["content"],"im_end")["strict"]
        if r["task"]=="json":
            assert grade(r,"```json\n"+text+"\n```","im_end")==dict(strict=False,content=True,format=False)
            assert not grade(r,'{"id":"bad",'+text[1:],"im_end")["content"]
            assert not grade(r,json.dumps(dict(gold,city="other")),"im_end")["strict"]
        elif gold.isdigit():
            assert grade(r, "答案为"+gold+"。","im_end")==dict(strict=False,content=True,format=False)
            assert not grade(r,gold+" 和 3333","im_end")["content"]
    ref = dict(strict=0,content=0,rep4=.1,sft_ppl=4.,old_ppl=16.,new_ppl=20.,
               **dict.fromkeys(TASKS,0))
    assert not passes(ref,dict(ref,strict=5))
    assert passes(ref,dict(ref,strict=6))
    assert not passes(ref,dict(ref,strict=6,new_ppl=22.))
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for name in "ABC":
            perfect=name=="B"
            scores=dict(ref,arm=name,strict=192*perfect,content=192*perfect,format=192*perfect)
            scores.update(dict.fromkeys(TASKS,32*perfect))
            (d/f"{name}.metrics.json").write_text(json.dumps(scores))
            with (d/f"{name}.jsonl").open("w") as f:
                for r in cases:
                    answer = r["expected"] if perfect else ""
                    if isinstance(answer,dict):
                        answer=json.dumps(answer)
                    f.write(json.dumps(dict(**r,answer=answer,stop="eos",**grade(r,answer,"eos")))+"\n")
            for suffix,n in [("eval-dev",18),("holdout-v3",90)]:
                (d/f"{name}-{suffix}.csv").write_text("model,pass,rep4\n"+f"{name},0,0.1\n"*n)
        compare(d)
        with (d/"summary.csv").open() as f:
            assert [r["decision"] for r in csv.DictReader(f)]==["reference","retest","retain A"]
    print("OK v3 scoring, echo rejection, JSON, truncation and paired comparison (fixtures only)")


if __name__=="__main__":
    main()
