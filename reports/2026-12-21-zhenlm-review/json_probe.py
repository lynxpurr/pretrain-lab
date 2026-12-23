"""Local Q8 chat diagnostic. No setup, model changes or external services."""
import json
import random
import sys
import urllib.request

HOST = "http://127.0.0.1:11434"
MODEL = "zhenlm-140m-sft-v2e-30b-q8"
SCHEMA = {"type": "object", "properties": {"id": {"type": "string"}, "city": {"type": "string"}},
          "required": ["id", "city"], "additionalProperties": False}


def request(path, obj=None):
    body = json.dumps(obj).encode() if obj else None
    req = urllib.request.Request(HOST+"/api/"+path, data=body, headers={"Content-Type":"application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=60) as resp:
        return json.load(resp)


def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError("duplicate property")
    return dict(pairs)


def main():
    rng = random.Random(20261221)
    cities = "成都 杭州 广州 长沙 西安 合肥 昆明 南宁 福州 厦门 深圳 湛江 苏州 郑州 青岛 太原".split()
    ids = rng.sample([f"{letter}{i}" for i in range(10,100) for letter in "ABCDEFGHJKMNPRSTUVWXYZ"],48)
    version = request("version")["version"]
    info = request("show",{"model":MODEL})
    print(version,MODEL,info["details"]["quantization_level"],file=sys.stderr)
    for i,code in enumerate(ids):
        city = cities[i%16]
        source = [f"单号 {code}，城市 {city}",f"发往{city}的单号是{code}。",
                  f"目的地是{city}。请登记这件货物，编号为 {code}。"][i//16]
        prompt = f"把下面记录中的编号和城市提取为 JSON，键名分别是 id 和 city。只输出 JSON。\n{source}"
        expected = {"id":code,"city":city}
        for method,fmt in (("free",None),("json","json"),("schema",SCHEMA)):
            obj = {"model":MODEL,"stream":False,"messages":[{"role":"user","content":prompt}],
                   "options":{"temperature":0,"seed":42,"num_ctx":1024,"num_predict":80,"stop":["<|im_end|>"]}}
            if fmt:
                obj["format"]=fmt
            resp = request("chat",obj)
            text = resp["message"]["content"]
            try:
                parsed = json.loads(text, object_pairs_hook=unique)
                valid = True
            except ValueError:
                parsed,valid = None,False
            shape = isinstance(parsed,dict) and set(parsed)==set(expected) and all(
                type(x)==str for x in parsed.values())
            print(json.dumps(dict(i=i, method=method, prompt=prompt, expected=expected,
                    answer=text, valid=valid, shape=shape, exact=shape and parsed==expected,
                    id_ok=isinstance(parsed,dict) and parsed.get("id")==code,
                    city_ok=isinstance(parsed,dict) and parsed.get("city")==city,
                    stop=resp.get("done_reason")),ensure_ascii=False),flush=True)


if __name__ == "__main__":
    main()
