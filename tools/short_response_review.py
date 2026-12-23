"""D3: verify archived grades, prepare a model-anonymous sheet, validate and join decisions."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

REPORTS = Path("reports")
D1 = REPORTS/"v3-instruction-20261222-d1"
D2 = REPORTS/"v3-instruction-20261222-d2"
INVENTORY = REPORTS/"2026-12-22-v3-inventory"
PINS = {
    D1: "a47b059eebd2269267439cbeb0f039ab3bf28d0cb8248244f64ae775e2d48fc4",
    D2: "9e211c74c7124b78878d734a3688304563402cc357bd6add22d9d70adffa47a5",
    INVENTORY: "70b036a7d4e3c35c58178d18936ad3b3c2a4dc0d849f246b48a657e61d6730de",
}
ARMS = ("A","S0_42","S2_42","S0_43","S2_43","S0_44","S2_44")
FIELDS = {"person": ("name","code"), "d1": ("name","number"), "event": ("day","deadline","capacity")}
LABELS = ("cut","strict","other_field","echo","multi","unsupported","explicit_correct","wrong_value","unresolved")
COLUMNS = ("uid","diagnosis","reason","flags")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("x",encoding="utf-8",newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_jsonl(path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def verify_inputs():
    for root, pinned in PINS.items():
        manifest = root/"SHA256SUMS"
        require(sha(manifest)==pinned, f"manifest changed: {root}")
        for line in manifest.read_text().splitlines():
            expected, name = line.split("  ", 1)
            require(sha(root/name)==expected, f"changed input: {root/name}")


def uid(messages, answer, stop):
    value = [[(m["role"],m["content"]) for m in messages], answer, stop]
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()[:24]


def record(arm,c,r,grade=None):
    """Use only original statuses for machine assignments. Manual diagnoses come later."""
    require(c["case_id"]==r["case_id"], "case order mismatch")
    require(r["stop"] in ("im_end","eos","length") and (r["stop"]=="length")==(r["answer_tokens"]==64),
            "invalid termination")
    if grade is None:
        task,field = "d1",c["variant"]
        values = dict(name=c["name"],number=str(c["number"]))
        source,group,lang,form = c["pool"],c["source_id"],"en","sentence"
        old = r["marks"]
    else:
        require(all(r[k]==v for k,v in c.items()), "pilot question mismatch")
        require((grade["arm"],grade["case_id"])==(arm,c["case_id"]), "pilot label mismatch")
        task, field, values = c["task"], c["field"], c["values"]
        source,group,lang,form = "d2",c["case_id"].rsplit("-",1)[0],c["lang"],c["form"]
        old = grade
    require(set(values)==set(FIELDS[task]) and len(set(values.values()))==len(values),"ambiguous fields")
    ended = r["stop"]!="length"
    text = r["answer"].strip()
    exact = ended and text==values[field]
    other = next((k for k,v in values.items() if ended and k!=field and text==v),"")
    require(int(old["exact"])==exact and int(old["ended"])==ended,"strict or stop mismatch")
    if grade is not None:
        require(int(old["other"])==bool(other) and
                int(old["swapped"])==({field,other}=={"day","deadline"}),"wrong-field mismatch")
    status = ("cut" if not ended else "exact" if exact else
              "other" if other and grade is not None else "pending")
    require(len(c["messages"])==1 and c["messages"][0]["role"]=="user","unexpected template")
    return dict(uid=uid(c["messages"],r["answer"],r["stop"]),task=task,field=field,
                question=c["messages"][0]["content"],target=values[field],answer=r["answer"],stop=r["stop"],
                arm=arm,case_id=c["case_id"],source=source,unit=str(c["unit"]),group=group,lang=lang,form=form,
                status=status,other=other,values=values)


def read_records():
    verify_inputs()
    grades = read_csv(D2/"grades.csv")
    lookup = {(g["arm"],g["case_id"]):g for g in grades}
    require(len(grades)==len(lookup)==1176,"duplicate or missing pilot labels")
    d1, d2 = read_jsonl(D1/"cases/keep.jsonl"),read_jsonl(D2/"pilot.jsonl")
    rows=[]
    for arm in ARMS:
        for c,r in zip(d1,read_jsonl(D1/f"raw/{arm}-keep.jsonl"),strict=True):
            require(c["case_id"]==r["case_id"],"keep join mismatch")
            if c["task"]=="instruction" and c["variant"] in FIELDS["d1"]:
                rows.append(record(arm,c,r))
        for c,r in zip(d2,read_jsonl(D2/f"raw/{arm}-pilot.jsonl"),strict=True):
            rows.append(record(arm,c,r,lookup[arm,c["case_id"]]))
    require(len(rows)==len({(r["arm"],r["case_id"]) for r in rows})==2520,"row count mismatch")
    check_inventory(rows)
    return rows


def check_inventory(rows):
    totals = Counter((r["task"],r["status"]) for r in rows)
    distinct = Counter()
    unique = {}
    groups = defaultdict(lambda:defaultdict(dict))
    for r in rows:
        identity = tuple(r[k] for k in ("task","case_id","field","values","status","question","answer","stop"))
        require(unique.setdefault(r["uid"],identity)==identity,"UID conflict")
        cell=groups[r["arm"],r["task"]][r["group"]]
        require(r["field"] not in cell,"duplicate group field")
        cell[r["field"]]=int(r["stop"]!="length")
    distinct.update((v[0],v[4]) for v in unique.values())
    for old in read_csv(INVENTORY/"workload.csv"):
        key=old["task"],old["status"]
        require((totals[key],distinct[key])==(int(old["rows"]),int(old["unique"])),"workload mismatch")
    for old in read_csv(INVENTORY/"coverage.csv"):
        cells=list(groups[old["arm"],old["task"]].values())
        require(all(set(g)==set(FIELDS[old["task"]]) for g in cells),"partial pair")
        values = sum(map(len,cells)),sum(sum(g.values()) for g in cells),len(cells),sum(all(g.values()) for g in cells)
        require(values==tuple(int(old[k]) for k in ("rows","ended","groups","all_ended")),"coverage mismatch")


def anonymous(rows):
    pool={}
    for r in rows:
        if r["status"]=="pending":
            entry={k:r[k] for k in ("uid","task","field","question","target","answer","stop")}
            require(pool.setdefault(r["uid"],entry)==entry,"inconsistent ballot")
    order={task:i for i,task in enumerate(FIELDS)}
    return sorted(pool.values(),key=lambda r:(order[r["task"]],r["uid"]))


def check_sheet(rows, sheet):
    require(anonymous(rows)==sheet,"anonymous sheet changed or out of order")


def normalized(text):
    return re.sub(r"[\W_]+","",text.casefold())


def validate_label(r, label):
    """Veto unsafe positive shortcuts. Nontrivial natural language decisions require review."""
    d=label["diagnosis"]
    require(r["status"]=="pending" and label["uid"]==r["uid"],"not a pending UID")
    require(d in LABELS[2:] and label["reason"].strip(),"invalid diagnosis or reason")
    flags=label["flags"].split("|") if label["flags"] else []
    require(all(re.fullmatch("[a-z_]+",x) for x in flags) and len(flags)==len(set(flags)),"invalid flags")
    selected=[f[3:] for f in flags if f.startswith("as_")]
    if d=="other_field":
        require(len(selected)==1 and selected[0] in r["values"] and selected[0]!=r["field"],"wrong field flag")
    else:
        require(not selected,"unexpected field flag")
    if r["other"]:
        require(selected==[r["other"]],"exact other field")
    if not r["answer"].strip():
        require(d=="unresolved","empty answer")
    if d!="explicit_correct":
        return
    text=r["answer"].strip()
    target=r["target"]
    require(r["stop"] in ("eos","im_end"),"truncated")
    prompt=r["question"]
    require(normalized(text) not in {normalized(prompt),*(normalized(line) for line in prompt.splitlines())},
            "copied source or prompt")
    require(all(normalized(line) not in normalized(text) for line in prompt.splitlines() if line),"embedded prompt")
    digits=re.findall("[0-9]+",text)
    if r["field"]=="name":
        require(re.search(r"(?<![A-Za-z])"+re.escape(target)+r"(?![A-Za-z])",text) and not digits,"name mismatch")
    else:
        allowed=[target]
        if r["field"] in ("day","deadline") and "11月" in text:
            allowed.insert(0,"11")
        require(digits==allowed, "multiple values or wrong digits")
        if "name" in r["values"] and r["values"]["name"] in text:
            # A subject inside a single quantity predicate is not a second answer.
            require(r["task"]=="d1" and "subject" in flags and
                    re.fullmatch(r"The number of [A-Za-z ]+ is "+re.escape(target)+r"[.!]?",text),
                    "both name and number")
    if r["task"]=="event":
        require(not re.search(r"免费|地点为|收费|free admission|room \d|at the library",text,re.I),"new claim")
        if r["field"]=="day":
            require(not re.search(r"报名|截止|registration|deadline|register",text,re.I),"wrong event role")
        if r["field"]=="capacity":
            require(not re.search(r"月|日|号|November|公斤|\bkg\b|年|小时|hours|locations",text,re.I),"wrong unit")
        else:
            require(not re.search(r"名额|人|places|participants|seats",text,re.I),"wrong date unit")
    require(not any(f in flags for f in ("invented","wrong_role","wrong_unit","conflict")),"conflicting positive")


def validate_decisions(rows,labels):
    pool={r["uid"]:r for r in rows if r["status"]=="pending"}
    index={l["uid"]:l for l in labels}
    require(len(index)==len(labels) and index.keys()==pool.keys(),"duplicate, extra or missing decisions")
    for key,label in index.items():
        require(tuple(label)==COLUMNS and all(isinstance(x,str) for x in label.values()),"decision schema")
        validate_label(pool[key],label)
    return index


def join(rows,labels):
    decisions=validate_decisions(rows,labels)
    out=[]
    for r in rows:
        status=r["status"]
        if status=="pending":
            choice=decisions[r["uid"]]
            d,reason,flags=(choice[k] for k in COLUMNS[1:])
        else:
            d={"cut":"cut","other":"other_field","exact":"strict"}[status]
            reason={"cut":"达到长度上限","other":"整条等于其他字段","exact":"原严格命中"}[status]
            flags="as_"+r["other"] if status=="other" else ""
        out.append({**{k:v for k,v in r.items() if k not in ("question","target","answer","values","other")},
                    "strict":int(status=="exact"),"diagnosis":d,"flags":flags,"reason":reason,
                    "clear":int(d in ("strict","explicit_correct")),
                    "conservative":int(d in ("strict","explicit_correct") and "extractive" not in flags.split("|"))})
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest",type=Path)
    args=parser.parse_args()
    rows=read_records()
    sheet=anonymous(rows)
    args.dest.mkdir(exist_ok=True)
    write_csv(args.dest/"anonymous.csv",sheet)
    print("Verified",len(rows),"rows. Unique pending",len(sheet),dict(Counter(r["task"] for r in sheet)))
