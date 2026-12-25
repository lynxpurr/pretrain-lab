"""F17 read-only inventory of immediate user/answer pairs in the original and added SFT data."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from retention_sources import inventory, digest
from retention_checks import normalized, prompt
from sft_supervision import BASE, S2, TOKENIZER, mapping, verify_files, write_csv
from sft_support_rows import base_intervals, identity
from sft_turns import check_append, parse_chat, require

T4 = Path("reports/v3-audit-20261223-t4")
DEFAULT_INDEX = Path("out/v3-audit/20261223-t4/local/intervals.csv")
TR = re.compile(r"翻译|译成|译为|译作|中译英|英译中|\btranslat(?:e|ion|ing)\b",re.I)
ZH = re.compile(r"英译中|译(?:成|为|作)?(?:简体|繁体)?(?:汉语|中文)|\b(?:into|to|in)\s+(?:simplified |traditional )?(?:Chinese|Mandarin)\b",re.I)
EN = re.compile(r"中译英|译(?:成|为|作)?英[文语]|\b(?:into|to|in)\s+English\b",re.I)
TITLE = re.compile(r"(?<![A-Za-z0-9])[A-Z][a-z]{1,19}(?![A-Za-z0-9])")
DIGIT = re.compile("[0-9]+")
KEEP = re.compile(r"保持|保留|不变|原样|\b(?:keep|retain|preserve|unchanged)\b",re.I)
PERSON = re.compile(r"人名|姓名|\bnames?\b",re.I)
NUMBER = re.compile(r"数字|数值|\b(?:digits?|numbers?)\b",re.I)
NOTE = re.compile(r"通知|通告|\b(?:notice|announcement)s?\b",re.I)
WRITE = re.compile(r"写|起草|拟定|拟一|编制|生成|撰|草拟|\b(?:write|draft|compose|prepare|create|generate)\b",re.I)
DATE = re.compile(r"[0-9]+月[0-9]+[日号]|\b(?:January|February|March|April|May|June|July|August|September|October|November|December) [0-9]+\b",re.I)
CAP = re.compile(r"名额|限[0-9]+人|\b(?:places|spots|seats|capacity|attendees)\b",re.I)
DUE = re.compile(r"截止|截至|\b(?:deadline|registration closes|register by)\b",re.I)
TIP = re.compile(r"准备|建议|\b(?:tip|tips|preparation|advice)\b",re.I)


def selected(q):
    return TR.search(q) or NOTE.search(q)


def categories(q, answer):
    """Non-exclusive lexical features. No semantic judgment or source strings are exported."""
    result = []
    if TR.search(q):
        result.append("translation")
        zh, en = bool(ZH.search(q)), bool(EN.search(q))
        lang = "zh" if zh and not en else "en" if en and not zh else "ambiguous"
        key = "translate_"+lang
        result.append(key)
        if KEEP.search(q) and PERSON.search(q) and NUMBER.search(q):
            result.append(key+"_explicit_keep")
        titles = set(TITLE.findall(q))
        numbers = set(DIGIT.findall(q))
        if titles and numbers:
            result.append(key+"_title_number")
            if titles.intersection(TITLE.findall(answer)) and numbers.intersection(DIGIT.findall(answer)):
                result.append(key+"_shared")
    if NOTE.search(q):
        result.append("notice")
        if WRITE.search(q):
            result.append("notice_write")
            if DATE.search(q) and CAP.search(q):
                result.append("notice_date_capacity")
                if DUE.search(q):
                    result.append("notice_with_deadline")
                    if TIP.search(q):
                        result.append("notice_with_preparation")
    return result


def references():
    rows = [r for r in inventory() if r["arm"] == "A" and r["status"] not in ("reused","extended")]
    full = {normalized(prompt(r)) for r in rows}
    headers = {}
    for r in rows:
        if r["task"] == "translate":
            line = prompt(r).splitlines()[0]
            label = "header_to_"+r["lang"]+"_request_"+("zh" if re.search("[一-鿿]",line) else "en")
            require(headers.setdefault(label,normalized(line)) == normalized(line), "header drift")
    require(len(headers) == 3 and len(rows) == 420, "reference set drift")
    return full, headers


def chat_pairs():
    """Verify inputs before reading. For old data use individual historical conversation bounds."""
    verify_files()
    require(digest(T4/"local.sha256") == "654ed4c06e3fa37ba0d9184eda6397ed0e17b4a21f5964ec907861fa51802a9d",
            "wrong conversation index manifest")
    return mapping(BASE), mapping(S2)


def scan(index, dest):
    (x,y), (X,Y) = chat_pairs()
    require(digest(index) == (T4/"local.sha256").read_text().split()[0], "wrong interval index")
    tok = Tokenizer.from_file(str(TOKENIZER))
    full, headers = references()
    sizes = defaultdict(Counter)
    buckets = defaultdict(Counter)
    seen = defaultdict(set)

    def record(source, seq, turns):
        stats = sizes[source]
        stats["conversations"] += 1
        for i, t in enumerate(turns):
            if t.role != "assistant":
                continue
            stats["headers"] += 1
            if not t.labels or not t.finished:
                stats["empty" if not t.labels else "cut"] += 1
                continue
            stats["complete"] += 1
            if not i or turns[i-1].role != "user":
                stats["other_predecessor"] += 1
                continue
            user = turns[i-1]
            stats["pairs"] += 1
            stats["labels"] += t.labels
            q = tok.decode(seq[user.body:user.end].tolist(), skip_special_tokens=False)
            norm = normalized(q)
            tags = ["same_request"] if norm in full else []
            first_line = normalized(q.partition("\n")[0])
            tags += [tag for tag, header in headers.items() if first_line == header]
            if selected(q):
                a = tok.decode(seq[t.body:t.end].tolist(), skip_special_tokens=False)
                tags.extend(categories(q,a))
            if tags:
                pair = identity(seq[user.start:t.end+1].tobytes())
                for tag in tags:
                    buckets[source,tag]["rows"] += 1
                    buckets[source,tag]["labels"] += t.labels
                    seen[source,tag].add(pair)

    for i,(block,a,b) in enumerate(base_intervals(index,x),1):
        seq = x[block,a:b]
        turns, used = parse_chat(seq, y[block,a:b])
        require(used == len(seq), "padding inside original conversation")
        record("base", seq, turns)
        if i%100000 == 0:
            print("Verified original conversations", i, flush=True)
    blocks = set()
    with (S2/"units.jsonl").open() as f:
        for line in f:
            row = json.loads(line)
            block, a, b = (row[k] for k in ("block","start","stop"))
            require(block not in blocks and block % 4, "wrong inserted block")
            blocks.add(block)
            turns = check_append(x[block], y[block], X[block], Y[block], a, b)
            start = 0
            for conv in row["conversations"]:
                end = start+2*len(conv)
                record("added", X[block,a:b], turns[start:end])
                start = end
            require(start == len(turns), "incomplete unit")
    require(len(blocks) == 74871, "wrong inserted count")
    expected = json.loads((T4/"totals.json").read_text())
    ledger = []
    for src in ("base","added"):
        s, ref = sizes[src], expected[src]
        for name in ("conversations","headers","cut","empty"):
            require(s[name] == ref.get(name,0), src+" count mismatch "+name)
        require(s["complete"] == ref["short"]+ref.get("long",0) ==
                s["pairs"]+s["other_predecessor"], "complete count drift")
        ledger.append(dict(source=src, **{k:s[k] for k in
            ("conversations","headers","empty","cut","complete","other_predecessor","pairs","labels")}))
    tags = ["same_request",*headers,"translation",
            *(f"translate_{lang}{suffix}" for lang in ("zh","en","ambiguous")
              for suffix in ("","_explicit_keep","_title_number","_shared")),
            "notice","notice_write","notice_date_capacity","notice_with_deadline","notice_with_preparation"]
    output = []
    for src in ("base","added"):
        for tag in tags:
            c = buckets[src,tag]
            output.append(dict(source=src, feature=tag, rows=c["rows"], unique_pairs=len(seen[src,tag]),
                               labels=c["labels"]))
    dest.mkdir()
    write_csv(dest/"population.csv",ledger)
    write_csv(dest/"features.csv",output)
    print("F16 unique normalized requests",len(full), "F17 complete",ledger)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path)
    p.add_argument("--index",type=Path,default=DEFAULT_INDEX)
    args=p.parse_args()
    scan(args.index,args.dest)
