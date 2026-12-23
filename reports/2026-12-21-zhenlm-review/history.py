"""Matched two-turn Q8 replay. Compare /chat with explicit serializations via /generate."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from json_probe import MODEL, request


def main():
    template=request("show",{"model":MODEL})["template"]
    sys_prompt=template.split("<|im_start|>user")[0]
    rng=random.Random(867532)
    vals = rng.sample(range(10,100),48)
    forms = [
        ("我的编号是{}，请记住。","好的，我记住了。","我刚才说的编号是多少？只回答数字。"),
        ("请记住，包裹号是{}。","好的。","包裹号是多少？只写数字。"),
        ("我抽到了{}号签。","知道了。","我抽到的是几号？请直接写数字。"),
    ]
    for i,num in enumerate(vals):
        q1,reply,q2=forms[i//16]
        q1=q1.format(num)
        conv=[{"role":"user","content":q1},{"role":"assistant","content":reply},{"role":"user","content":q2}]
        turn1=template.replace("{{ .Prompt }}",q1)
        turn2=template.replace("{{ .Prompt }}",q2)
        compact=turn1+reply+"<|im_end|>\n"+turn2[len(sys_prompt):]
        for k,prompt in [("chat",None),("concatenated",turn1+reply+turn2),
                         ("one_system",compact),("no_system",compact[len(sys_prompt):])]:
            obj={"model":MODEL,"stream":False,"options":{"temperature":0,"seed":42,"num_ctx":1024,
                 "num_predict":40,"stop":["<|im_end|>"]}}
            if prompt is None:
                result=request("chat",{**obj,"messages":conv})
                answer=result["message"]["content"]
            else:
                result=request("generate",{**obj,"raw":True,"prompt":prompt})
                answer=result["response"]
            print(json.dumps(dict(i=i,method=k,conversation=conv,expected=str(num),
                  answer=answer,n=result["prompt_eval_count"],stop=result.get("done_reason")),
                  ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
