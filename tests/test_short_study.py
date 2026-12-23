"""Model-free controls for measurement, family separation and appended labels."""
from pathlib import Path
import random
import sys


sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from short_cases import generate, FAMILIES, PILOT, RESERVED, validate
from short_eval import controls, grade, scores, paired
from short_guards import guards
from short_levels import generate as levels
from short_audit import control
from short_data import validate_unit, make_unit


def test_measurement():
    used=set()
    trial=list(generate(PILOT,97521,8,used))
    dev=list(generate(FAMILIES,236019,12,used))
    easy=list(levels())
    assert len(dev)==384 and len(trial)==64 and len(easy)==128
    assert not {r["expected"] for r in dev}&{r["expected"] for r in trial}
    assert not set(RESERVED)&{r["family_id"] for r in dev+trial+easy}
    assert len({r["case_id"] for r in dev+trial+easy+guards()})==696
    for items in (trial,dev,easy):
        validate(items)
        controls(items)
        ok=[{**r,**grade(r,r["expected"],"im_end")} for r in items]
        fail=[{**r,**grade(r,"","length")} for r in items]
        assert scores(ok)["pair_success"]==len(items)//4
        delta=paired(ok,fail)
        assert delta[0]["delta"]==delta[0]["low"]==delta[0]["high"]==len(items)//4
    r=next(r for r in dev if r["task"]=="unchanged" and r["expected"][0]=="0")
    q=r["messages"][-1]["content"]
    gold=r["expected"]
    for text in ["", "未知","抱歉，无法回答", gold[1:],gold+"号",q,gold+" 0000",
                 "包含"+gold+"但不确定", "结果："+gold, "结果不是"+gold]:
        assert not grade(r,text,"im_end")["strict"]
    assert grade(r,"  "+gold+" ","eos")["strict"]
    assert not grade(r,gold,"length")["strict"]
    wrong=next(iter(r["source"]["change"].values()))
    assert grade(r,wrong,"im_end")["overwritten"]
    assert not grade(r,wrong,"im_end")["strict"]
    entity=next(iter(r["source"]["change"]))
    both=f"{entity}={wrong}，{r['target']}={gold}"
    assert grade(r,both,"im_end")["diagnostic"]=="target_slot"
    assert not grade(r,both,"im_end")["strict"]
    assert grade(r,both.replace(wrong,"abc"),"im_end")["diagnostic"]=="review"
    obj={"expected":{"id":"012","city":"宁波"}}
    assert grade(obj,'{"id":"012","city":"宁波"}',"im_end")["strict"]
    assert not grade(obj,'{"id":"456","id":"012","city":"宁波"}',"im_end")["strict"]
    assert not grade(obj,'{"id":"012","city":"温州"}',"im_end")["strict"]
    assert not grade(obj,'{"id":12,"city":"宁波"}',"im_end")["shape"]
    assert not grade(obj,'{"city":"宁波","id":"012"}',"length")["strict"]


if __name__=="__main__":
    test_measurement()
    control()
    rng=random.Random(1234)
    for i in range(200):
        u=make_unit(rng,set(),i)
        validate_unit(u)
        for conv in u["conversations"]:
            if len(conv)==3:
                old=conv[1]
                conv[1]=(*old[:3],"bad")
        try:
            validate_unit(u)
        except AssertionError:
            continue
        raise AssertionError("corrupt update accepted")
    print("OK pilot, dev, graded, paired controls, leading zero, conflict, JSON, overlap and bad labels")
