"""Follow-up Q8 test. Keep values constant while changing order, then add a distractor."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from json_probe import MODEL, SCHEMA, request, unique


def main():
    rng = random.Random(710021)
    cities = "成都 杭州 广州 长沙 西安 合肥 昆明 南宁 福州 厦门 深圳 湛江 苏州 郑州 青岛 太原".split()
    ids = rng.sample([f"{c}{i}" for i in range(10,100) for c in "ABCDEFGHJKMNPRSTUVWXYZ"],64)
    for i in range(32):
        code,other = ids[i],ids[i+32]
        city = cities[i%16]
        second = cities[(i+rng.randrange(1,16))%16]
        a,b = f"城市 {city}，单号 {code}", f"城市 {second}，单号 {other}"
        for key,record in [
            ("id_first",f"单号 {code}，城市 {city}"),
            ("city_first",a),
            ("target_first",f"甲：{a}。乙：{b}。"),
            ("target_last",f"乙：{b}。甲：{a}。")]:
            target = "甲的" if key.startswith("target") else ""
            content = f"把下面记录中{target if target else '的'}编号和城市提取为 JSON，键名分别是 id 和 city。只输出 JSON。\n{record}"
            obj = {"model":MODEL,"stream":False,"messages":[{"role":"user","content":content}],
                   "options":{"temperature":0,"seed":42,"num_ctx":1024,"num_predict":80,"stop":["<|im_end|>"]},
                   "format":SCHEMA}
            resp = request("chat",obj)
            text = resp["message"]["content"]
            try:
                parsed = json.loads(text, object_pairs_hook=unique)
            except ValueError:
                parsed = None
            expected = {"id":code,"city":city}
            print(json.dumps(dict(i=i,method=key,prompt=content,expected=expected,
                  answer=text,exact=parsed==expected,wrong_pair=parsed=={"id":other,"city":second},
                  stop=resp.get("done_reason")),ensure_ascii=False),flush=True)


if __name__ == "__main__":
    main()
