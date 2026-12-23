"""Matched follow-up. Prefix one fixed example to all prior schema prompts."""
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from json_probe import MODEL, SCHEMA, request, unique

DEMO = '示例输入：单号 Q07，城市 济南\n示例输出：{"id":"Q07","city":"济南"}\n'
HERE = Path(__file__).resolve().parent


def main():
    for path in (HERE/"json_probe.jsonl",HERE/"order.jsonl"):
        for line in path.read_text().splitlines():
            row = json.loads(line)
            if row["method"] in ["free","json"]:
                continue
            prompt = DEMO + row["prompt"]
            obj = {"model":MODEL,"stream":False,"messages":[{"role":"user","content":prompt}],
                   "options":{"temperature":0,"seed":42,"num_ctx":1024,"num_predict":80,"stop":["<|im_end|>"]},
                   "format":SCHEMA}
            resp = request("chat",obj)
            text = resp["message"]["content"]
            try:
                parsed = json.loads(text,object_pairs_hook=unique)
            except ValueError:
                parsed = None
            print(json.dumps(dict(i=row["i"],method=row["method"],prompt=prompt,expected=row["expected"],
                answer=text,baseline=row["exact"],exact=parsed==row["expected"],
                demo_leak="Q07" in text or "济南" in text,stop=resp.get("done_reason")),
                ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
