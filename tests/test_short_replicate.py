"""Local CPU controls for history interventions, paired screen and integrity checks."""
from copy import deepcopy
from pathlib import Path
import sys
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from short_cases import generate, FAMILIES
from short_eval import grade, paired
from short_order import variants, order_scores
from short_replicate import check_name, compare_state, verdict


def rejects(callback):
    try:
        callback()
    except (ValueError, AssertionError):
        return
    raise AssertionError("mismatch accepted")


def reply(cases,source):
    results=[]
    for row in cases:
        text=source(row)
        results.append({**row, "stop":"im_end", "answer":text, **grade(row,text,"im_end")})
    return results


def main():
    cases=list(generate(FAMILIES,236019,12,set()))
    untouched=deepcopy(cases)
    probes=variants(cases)
    assert cases==untouched
    oracle=lambda r:r["expected"]
    correct=reply(cases,oracle)
    truth=reply(probes,oracle)
    assert order_scores(cases,correct,truth)==dict(base=96,V=96,O=96,all_six=96)
    old={r["case_id"]:r["expected"] for r in cases}
    repeats=reply(probes,lambda r:old[r["source_id"]])
    assert order_scores(cases,correct,repeats)==dict(base=96,V=0,O=96,all_six=0)
    assert paired(correct,correct)[0]["delta"]==0
    rejects(lambda:order_scores(cases,correct,truth[1:]))
    tamper=deepcopy(truth)
    tamper[0]["strict"]=False
    rejects(lambda:order_scores(cases,correct,tamper))
    rejects(lambda:check_name("S0"))
    rejects(lambda:check_name("S0_42"))
    assert check_name("S0_43")==("S0",43) and check_name("S2_44")==("S2",44)
    x=dict(order=torch.tensor([2,1,0]),cursor=1)
    compare_state(x,deepcopy(x))
    rejects(lambda:compare_state(x,dict(x,cursor=2)))
    rejects(lambda:compare_state(x,dict(x,order=x["order"].flip(0))))
    base=dict(strict=1,pair_success=0,unchanged=0,rep4=.1,old_ppl=10.,new_ppl=10.,sft_ppl=4.)
    good=dict(base,strict=21,pair_success=10,unchanged=10)
    assert all(verdict(base,good).values())
    for k,v in [("strict",20),("pair_success",9),("sft_ppl",4.05),("old_ppl",10.51),
                ("new_ppl",10.51),("rep4",.151)]:
        assert not all(verdict(base,dict(good,**{k:v})).values())
    assert not all(verdict(dict(base,unchanged=11),good).values())
    print("OK paired gains, controls, swapped values vs order, case and sampler integrity")


if __name__=="__main__":
    main()
