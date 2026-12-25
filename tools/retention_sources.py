"""F16 provenance and joins. Read only the published development archives."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

REPORTS = Path(__file__).resolve().parents[1] / "reports"
INDEX = REPORTS / "2026-12-23-v3-manifests.sha256"
INDEX_PIN = "db524f819e0b5e434a3da255ca46e25049e6fa2e238cbdfedd3b16ea095b7e02"
P1 = REPORTS / "v3-short-20261221-p1"
R1 = REPORTS / "v3-replication-20261221-r1"
K2 = REPORTS / "v3-keep-20261222-k2"
D1 = REPORTS / "v3-instruction-20261222-d1"
FIRST = REPORTS / "2026-12-21-s2-review"
REPEAT = REPORTS / "2026-12-22-v3-replication-review"
SEEDS = (42,43,44)
ARMS = ("A", *(f"S{kind}_{s}" for s in SEEDS for kind in (0,2)))
OUTPUT = ("answer", "stop", "answer_tokens", "prompt_tokens")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:16]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def lines(path):
    with path.open(encoding="utf-8") as f:
        return list(map(json.loads, f))


def table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def unique(rows, fields):
    result = {}
    for r in rows:
        k = tuple(r[f] for f in fields)
        require(k not in result, "duplicate key "+str(k))
        result[k] = r
    return result


def manifests():
    require(digest(INDEX) == INDEX_PIN, "historical index drift")
    pins = {p:h for h,p in (line.split("  ",1) for line in INDEX.read_text().splitlines())}
    for root in (P1, R1, FIRST, REPEAT, K2, D1):
        path = root/"SHA256SUMS"
        require(digest(path) == pins["reports/"+root.name+"/SHA256SUMS"], root.name)
        for line in path.read_text().splitlines():
            expected, name = line.split("  ",1)
            require(digest(root/name) == expected, "changed archive file: "+name)


def validate_record(c, a, limit, embedded=True):
    require(c["case_id"] == a["case_id"], "case order mismatch")
    if embedded:
        require(all(a[k] == v for k,v in c.items()), "source differs: "+c["case_id"])
    n = a["answer_tokens"]
    require(isinstance(a["answer"], str) and type(n) is int and 0 <= n <= limit and
            a["stop"] in ("length","eos","im_end") and (n == limit) == (a["stop"] == "length"),
            "invalid stop/length")
    require(type(a["prompt_tokens"]) is int and 0 < a["prompt_tokens"] <= 1024-limit,
            "invalid prompt length")


def verify_meta(meta, arm, pin):
    require(meta["model"] == arm and (meta["sha256"],meta["tokenizer"]) == pin and
            meta["step"] == 3815 and meta["system"] is False and meta["greedy"] is True and
            meta["precision"] == "fp32" and meta["stop_ids"] == [0,2], "wrong model or decoder")


def batch(root, stem, src, arm, pin, n, kind):
    meta = read(root/(stem+".json"))
    raw = root/(stem+".jsonl")
    verify_meta(meta, arm, pin)
    require(digest(src) == meta["cases"] and digest(raw) == meta["outputs"], "response fingerprint")
    if kind == "d1":
        require(meta["limits"] == [64,128] and meta["split"] == "keep", "d1 limits")
    else:
        field = "short_limit" if kind == "guards" else "translate_limit"
        require(meta["long_limit"] == 128 and meta[field] == 64, "evaluation limits")
    cases = lines(src)
    require(len(unique(cases, ["case_id"])) == n, "case count")
    result = []
    for c, a in zip(cases, lines(raw), strict=True):
        validate_record(c,a,128 if c["task"] == "long" else 64,kind != "d1")
        result.append({**c, **a})
    return result


def verify_extension(original, extended):
    require(extended["prefix128"] == {k:original[k] for k in ("answer","answer_tokens","stop")},
            "128-token prefix drift")
    require(original["prompt_tokens"] == extended["prompt_tokens"], "different prefix size")
    if original["stop"] != "length":
        require(all(original[k] == extended[k] for k in OUTPUT), "changed finished notice")
    else:
        # The decoder may end the 128-token prefix inside one UTF-8 character.
        text = original["answer"]
        require(extended["answer"].startswith(text) or
                (text.endswith("\ufffd") and extended["answer"].startswith(text[:-1])),
                "different text before boundary")


def review_index(root):
    labels = unique(table(root/("labels.csv" if root in (FIRST,REPEAT) else "reviewed.csv")),
                    ["model","case_id"] if root in (FIRST,REPEAT) else
                    ["arm","case_id","limit"] if root == K2 else ["arm","case_id"])
    decisions = unique(table(root/"decisions.csv"), ["uid"])
    used = set()
    for label in labels.values():
        if label.get("screen","inspect") == "inspect":
            original = decisions[label["uid"],]
            require(original["judgment"] == label["judgment"] and original["reason"].strip(),
                    "review decision mismatch")
            used.add((label["uid"],))
        else:
            require(label["judgment"] == label["screen"], "screen changed")
    require(used == decisions.keys(), "unmatched review decisions")
    return labels


def attach(row, arm, pool, unit, limit, labels, label_key, status="original"):
    label = labels.pop(label_key, None)
    historical = "not_reviewed"
    if label:
        require(label["uid"] == key([row["case_id"], row["answer"], row["stop"]]), "UID mismatch")
        if label.get("screen","inspect") == "inspect":
            historical = label["judgment"]
        if "pass" in label:
            require(int(label["pass"]) == int(historical=="pass"), "old review changed")
    return dict(row, arm=arm, pool=pool, unit=str(unit), limit=limit, status=status,
                prior=historical, prior_screen=label.get("screen","") if label else "")


def reference_rows(arm, labels):
    # The 42 results were originally archived without the seed suffix.
    early = arm in ("A","S0_42","S2_42")
    alias = arm.split("_")[0] if early else arm
    root, review = (P1,FIRST) if early else (R1,REPEAT)
    raw = K2/"raw"
    pin_meta = read(raw/(arm+"-k1.json"))
    pin = pin_meta["sha256"],pin_meta["tokenizer"]
    guards = batch(root,alias+"-guards",root/"cases/guards.jsonl",alias,pin,120,"guards")
    graded = batch(raw,arm+"-k1",raw/"k1.jsonl",arm,pin,120,"k1")
    probe = read(raw/(arm+"-probe.json"))
    verify_meta(probe, arm, pin)
    long_path = raw/(arm+"-zh256.jsonl")
    require(probe["long_limit"] == 256 and probe["hashes"][long_path.name] == digest(long_path)
            and probe["hashes"][arm+"-k1.jsonl"] == pin_meta["outputs"], "extension metadata")
    by_id = {}
    out = []
    for pool, records in (("guards",guards), ("k1",graded)):
        for r in records:
            limit = 128 if r["task"] == "long" else 64
            cid = r["case_id"]
            if pool == "guards":
                sheet, idx = labels[review], (alias,cid)
                require(idx in sheet, "incomplete old guard labels")
            else:
                sheet, idx = labels[K2], (arm,cid,str(limit))
            result = attach(r,arm,pool,cid.split("-")[2],limit,sheet,idx)
            by_id[pool,cid] = result
            out.append(result)
    earlier = [r for r in graded if r["task"] == "long" and r["lang"] == "zh"]
    require(len(earlier) == 36, "wrong number of extensions")
    for prev, r in zip(earlier, lines(long_path), strict=True):
        c = {k:v for k,v in prev.items() if k not in OUTPUT and not k.startswith("item_")}
        validate_record(c,r,256)
        verify_extension(prev,r)
        cid = r["case_id"]
        out.append(attach(r,arm,"k2_256",cid.split("-")[2],256,labels[K2],(arm,cid,"256"),"extended"))
    d1 = batch(D1/"raw", arm+"-keep", D1/"cases/keep.jsonl", arm, pin, 528, "d1")
    for r in d1:
        cid = r["case_id"]
        if r["task"] == "long":
            out.append(attach(r,arm,"d1_"+r["variant"],r["unit"],128,labels[D1],(arm,cid)))
        elif r["variant"] in ("translate","translate_zh"):
            en = r["variant"] == "translate"
            pool = "d1_"+r["pool"]+("_en" if en else "_zh")
            require(r["reuse"] == (en and bool(r["prior_id"])), "incorrect d1 reuse")
            status = "reused" if r["reuse"] else "corrected" if r["corrected"] else "original"
            rec = attach(r,arm,pool,r["unit"],64,{},(),status)
            if r["reuse"]:
                prev = by_id[r["pool"], r["prior_id"]]
                require(all(prev[k] == r[k] for k in (*OUTPUT, "messages", "source", "reference",
                                                        "negative","name","number")), "reuse drift")
                rec.update(prior=prev["prior"], prior_screen=prev["prior_screen"])
            rec.update(task="translate", lang="zh")
            out.append(rec)
    require(Counter(r["status"] for r in out) ==
            {"reused":60,"extended":36,"corrected":8,"original":412}, "unexpected partitions")
    prompts = [r["messages"][0]["content"] for r in out if r["status"] not in ("reused","extended")]
    require(len(set(prompts)) == len(prompts) == 420, "unexpected prompt duplication")
    return out, pin


def inventory():
    manifests()
    labels = {root:review_index(root) for root in (FIRST,REPEAT,K2,D1)}
    records, pins = [], []
    for arm in ARMS:
        results, pin = reference_rows(arm, labels)
        records.extend(results)
        pins.append(pin)
    require(len({p[0] for p in pins}) == 7 and len({p[1] for p in pins}) == 1, "checkpoint drift")
    require(not any(labels.values()), "orphaned reviews")
    require(len(unique(records, ["arm","pool","case_id"])) == 3612, "wrong inventory")
    return records


def check_history(records):
    """Compare source records against the original denominators, not the new screens."""
    import re
    counts = Counter()

    def same(row, expected, kind):
        require(all(int(row[k]) == n for k,n in expected.items()), "historical mismatch: "+str(row))
        counts[kind] += 1

    for sheet in (FIRST, REPEAT):
        for r in table(sheet/"summary.csv"):
            arm = r["arm"]+("_42" if r["arm"] in ("S0","S2") else "")
            part = [a for a in records if a["pool"] == "guards" and a["arm"] == arm and
                    a["task"] == r["task"] and r["lang"] in ("both",a["lang"])]
            same(r, dict(n=len(part), passed=sum(a["prior"]=="pass" for a in part),
                         ended=sum(a["stop"]!="length" for a in part)), "guards")

    def original_item(a, metric):
        if metric == "echo":
            def norm(s):
                return re.sub(r"""[s，。！？、；：,.!?;:"'“”‘’（）()《》-]""", "", s).lower()
            return int(norm(a["answer"]) == norm(a["source"]))
        if metric == "review":
            return int(a["prior"] == "pass")
        return a["item_"+metric]

    groups = {}
    for a in records:
        if a["pool"] in ("k1","k2_256"):
            task = "notice" if a["task"] == "long" else "generate"
            groups.setdefault((a["arm"],task,a["limit"]), []).append(a)
    for r in table(K2/"items.csv"):
        if r["task"] == "contrast":
            continue
        part = groups[r["arm"],r["task"],int(r["limit"])]
        subset = r["subset"]
        if subset == "no_tomorrow":
            part = [a for a in part if a["time_target"] not in ("明天", "tomorrow")]
        elif subset != "all":
            part = [a for a in part if subset == "L"+str(a["level"])]
        obs = [(a["unit"],original_item(a,r["metric"])) for a in part
               if r["lang"] in ("both",a["lang"])]
        values = [(k,v) for k,v in obs if v is not None]
        same(r, dict(n=len(values), count=sum(v for k,v in values),
                     units=len({k for k,v in values})), "k2_"+r["task"])

    notices = table(D1/"notices.csv")
    route = table(D1/"routing.csv")
    items = unique(table(D1/"items.csv"),("arm","task","subset","variant","metric"))
    for arm in ARMS:
        prompts = lines(D1/"cases/keep.jsonl")
        replies = lines(D1/"raw"/(arm+"-keep.jsonl"))
        cells = {}
        for c, a in zip(prompts,replies,strict=True):
            if c["task"] != "long":
                cells.setdefault((c["pool"], c["source_id"]), {})[c["variant"]] = a["marks"]
        for r in [x for x in route if x["arm"] == arm]:
            part = [v for (pool,_),v in cells.items() if pool == r["pool"]]
            def total(task, metric):
                return sum(v[task][metric] for v in part)
            same(r, dict(n=len(part), copy_exact=total("copy","exact"),
                         name_exact=total("name","exact"), number_exact=total("number","exact"),
                         switch=sum(v["name"]["exact"] and v["number"]["exact"] for v in part),
                         copy_names=total("copy","name"), translation_names=total("translate","name"),
                         missing_both=sum(not v["translate"]["name"] and not v["copy"]["name"] for v in part),
                         missing_copy_present=sum(not v["translate"]["name"] and v["copy"]["name"] for v in part),
                         only_number=total("translate","only_number"), tail=total("translate","tail"),
                         echo=total("translate","echo"), chinese=total("translate","zh"),
                         alternate_names=total("translate_zh","name"), alternate_echo=total("translate_zh","echo"),
                         alternate_chinese=total("translate_zh","zh")), "d1_routing")
        for r in [x for x in notices if x["arm"] == arm]:
            part = [a for a in records if a["arm"] == arm and a["lang"] == r["lang"]
                    and a["pool"] == "d1_"+r["form"]]
            observed = Counter(n=len(part))
            for a in part:
                m = a["marks"]
                echo = m["instruction"] or bool(re.search(r"加一条(?:具体的?)?(?:准备)?建议", a["answer"]))
                observed.update(m)
                observed.update(dict(instruction_v2=int(echo), rule_pass_v2=int(m["rule_pass"] and not echo),
                                     eligible=int(a["prior"]!="not_reviewed"), review_pass=int(a["prior"]=="pass")))
            for metric, value in observed.items():
                if metric != "n":
                    full = items[arm,"notice",r["lang"],r["form"],metric]
                    same(full, dict(count=value, n=len(part)), "d1_notice_items")
            # The compact historical table omits the language column.
            same(r, {k:observed[k] for k in r if k not in ("arm","lang","form")}, "d1_notice")
    return [dict(table=code, checked=n) for code,n in sorted(counts.items())]
