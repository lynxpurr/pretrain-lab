"""Check saved model diagnostics and compute grouped counts. Does not load model weights."""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def records(file, size):
    rows = [json.loads(s) for s in (HERE / file).read_text().splitlines()]
    assert len(rows)==size and len({(r["method"],r["i"]) for r in rows})==size
    return rows


def grouped(rows, field):
    groups = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    return groups


def main():
    with (HERE/"probes.csv").open() as f:
        probes = list(csv.DictReader(f))
    assert len(probes)==1728
    print("Native, model/system/task/n/first restricted to 4/first unrestricted/exact/unique prompts")
    groups = defaultdict(list)
    for r in probes:
        assert r["options"].split()[int(r["slot"])]==r["gold"]
        assert int(r["exact"])==(r["answer"].strip()==r["gold"] and int(r["stopped"])==1)
        groups[r["model"],r["system"],r["task"]].append(r)
    for key,items in groups.items():
        assert all(n==len(items)//4 for n in Counter(r["slot"] for r in items).values())
        print(*key,len(items),sum(r["gold"]==r["top4"] for r in items),
              sum(r["gold"]==r["top1"] for r in items),sum(int(r["exact"]) for r in items),
              len({r["prompt"] for r in items}))
        if key==("sft30","0","copy"):
            print("Copy contains expected",sum(r["gold"] in r["answer"] for r in items))
    print("\nJSON, n/parse/shape/content/id/city")
    base = records("json_probe.jsonl",144)
    for method,rows in grouped(base,"method").items():
        for subset in [rows]+[[r for r in rows if r["i"]//16==i] for i in range(3)]:
            print(method,len(subset),*(sum(r[key] for r in subset)
                  for key in ("valid","shape","exact","id_ok","city_ok")))
    order = records("order.jsonl",128)
    print("\nOrder, n/content/id/city")
    for k,rows in grouped(order,"method").items():
        print(k,len(rows),sum(r["exact"] for r in rows),
              *(sum(json.loads(r["answer"])[key]==r["expected"][key] for r in rows) for key in ("id","city")))
    demo = records("example.jsonl",176)
    print("\nFixed example, n/without/with/copied Q07")
    for k,rows in grouped(demo,"method").items():
        print(k,len(rows),sum(r["baseline"] for r in rows),sum(r["exact"] for r in rows),
              sum(json.loads(r["answer"])["id"]=="Q07" for r in rows))
    hist = grouped(records("history.jsonl",192),"method")
    chat = {r["i"]:r for r in hist["chat"]}
    print("\nQ8 history, n/only correct numeric string/exact/identical to chat/chat minus method length")
    for k,rows in hist.items():
        print(k,len(rows),sum(re.findall('[0-9]+',r['answer'])==[r['expected']] for r in rows),
              sum(r['answer'].strip()==r['expected'] for r in rows),
              sum(chat[r["i"]]["answer"]==r["answer"] for r in rows),
              dict(Counter(chat[r["i"]]["n"]-r["n"] for r in rows)))
    with (HERE/"arith.csv").open() as f:
        arith=list(csv.DictReader(f))
    assert len(arith)==48
    print("\nLoss improvement fraction from completed responses >128 body tokens")
    with (HERE/"loss.csv").open() as f:
        losses={(r["model"],r["val"],r["subset"]):r for r in csv.DictReader(f)}
    assert len(losses)==108
    def delta(group):
        v=losses["sft3","sft",group]
        w=losses["sft30","sft",group]
        assert v["labels"]==w["labels"]
        return (float(v["nll"])-float(w["nll"]))*int(v["labels"])
    print(f"{delta('body_gt128')/delta('all'):.3%}")


if __name__=="__main__":
    main()
