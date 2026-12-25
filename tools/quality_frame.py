"""Build F18 frames and the private shuffled ballot from pinned local SFT pairs."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality_design import ROOT, SOURCES, digest, draws, rank, read_csv, require, write_csv
from retention_supply import (DEFAULT_INDEX, TOKENIZER, S2, TITLE, DIGIT, TR, NOTE, WRITE, ZH, EN,
                              chat_pairs, categories, identity, normalized, references)
from sft_exposure import runs
from sft_turns import HEADS, END, LF, check_append

F17 = Path("reports/v3-audit-20261224-f17")
require(digest(F17/"crosscheck.py") == "ca2f338e10eba321ef5dc7ce3b684c47b02573f25e0f3337f6e8a629e8ed1fda",
        "wrong F17 rules")
sys.path.insert(0,str(F17.resolve()))
import crosscheck as broad

LANGUAGE = re.compile(r"中文|英文|汉语|英语|中英|英中|\b(?:Chinese|English|Mandarin|bilingual)\b",re.I)
DATES = re.compile(r"\d{1,2}\s*[日号]|\b[0-3]?\d(?:st|nd|rd|th)\s+(?:of\s+)?[A-Z][a-z]+")
PLACES = re.compile(r"\d+\s*(?:人|名|位|个席位|个名额|participants?|people|guests?|students?|visitors?)"
                    r"|人数|名额|最多.{0,5}(?:人|名)|\b(?:limited to|up to)\s+\d+",re.I)


def stratum(text):
    """Query only. Preserve original F17 cues, including overlaps, as separate flags."""
    translate = bool(TR.search(text))
    note = bool(NOTE.search(text))
    write = note and bool(WRITE.search(text))
    bt = bool(broad.TRANSLATE.search(text))
    bn = bool(broad.NOTICE.search(text))
    if ((bt and broad.PERSON.search(text) and broad.NUMBER.search(text)) or
            (bn and broad.CAP.search(text) and broad.DATE.search(text))):
        layer = "edge"
    elif translate and write:
        layer = "overlap"
    elif translate:
        zh, en = bool(ZH.search(text)), bool(EN.search(text))
        layer = "unclear" if zh == en else "zh" if zh else "en"
        if zh != en and TITLE.search(text) and DIGIT.search(text):
            layer += "_slots"
    elif note:
        layer = "notice_write" if write else "notice_word"
    elif (broad.DATE.search(text) or DATES.search(text)) and (broad.CAP.search(text) or PLACES.search(text)):
        layer = "date_capacity"
    elif bt:
        layer = "broad_tr"
    elif bn:
        layer = "broad_notice"
    elif LANGUAGE.search(text) and TITLE.search(text) and DIGIT.search(text):
        layer = "language_slots"
    else:
        layer = "random"
    return layer, int(translate), int(write)


def original(x,y):
    starts = np.array([int(r["block"])*1024+int(r["start"]) for r in read_csv(DEFAULT_INDEX)])
    first,last,user,done = runs(x,y)
    tokens = x.ravel()
    headers = np.flatnonzero(tokens == 1)
    prev = headers[headers.searchsorted(first-3)-1]
    idx = np.flatnonzero(done & (user >= 0) & (prev == user))
    require(len(idx)==816134 and np.all(starts.searchsorted(user[idx],"right") ==
            starts.searchsorted(first[idx],"right")), "wrong conversation bounds")
    require(np.all(tokens[first[idx]-5]==END) and np.all(tokens[first[idx]-4]==LF), "wrong user stop")
    for i in idx:
        yield int(user[i]),int(first[i]+1),int(last[i]+1)


def inserted(x,y,X,Y):
    blocks = set()
    with (S2/"units.jsonl").open() as f:
        for line in f:
            r = json.loads(line)
            block, start, stop = (r[k] for k in ("block","start","stop"))
            require(block % 4 != 0 and block not in blocks, "invalid insertion")
            blocks.add(block)
            turns = check_append(x[block],y[block],X[block],Y[block],start,stop)
            offset = block*1024+start
            for q, a in zip(turns[::2],turns[1::2],strict=True):
                yield offset+q.start,offset+a.body,offset+a.end
    require(len(blocks)==74871, "missing insertion")


def collect(source, data, stream, tok, reference):
    tokens = data.ravel()
    frame, offsets = {}, {}
    full, headers = reference
    counts = defaultdict(Counter)
    totals = Counter()
    def text(i,j):
        return tok.decode(tokens[i:j].tolist(),skip_special_tokens=False)
    for begin,answer,end in stream:
        k = identity(tokens[begin:end+1].tobytes())
        labels = end-answer+1
        totals["pairs"] += 1
        totals["labels"] += labels
        if k in frame:
            first, _, last = offsets[k]
            require(tokens[begin:end+1].tobytes()==tokens[first:last+1].tobytes(), "pair collision")
            frame[k][1] += 1
            continue
        q = text(begin+len(HEADS["user"]),answer-6)
        layer, tr, write = stratum(q)
        frame[k] = [layer,1]
        offsets[k] = (begin,answer,end)
        tags = ["same_request"] if normalized(q) in full else []
        line = normalized(q.partition("\n")[0])
        tags.extend(tag for tag,v in headers.items() if v==line)
        if tr or NOTE.search(q):
            tags.extend(categories(q,text(answer,end)))
        for tag in tags:
            counts[tag][k] = labels
    expected = next(r for r in read_csv(F17/"population.csv") if r["source"]==source)
    require(all(totals[k]==int(expected[k]) for k in ("pairs","labels")), "population drift")
    for row in read_csv(F17/"features.csv"):
        if row["source"] == source:
            sub = counts[row["feature"]]
            observed = (sum(frame[k][1] for k in sub),len(sub),sum(frame[k][1]*sub[k] for k in sub))
            require(observed == tuple(int(row[c]) for c in ("rows","unique_pairs","labels")),
                    "F17 mismatch: "+row["feature"])
    picked, sizes = draws(source,frame)
    samples = []
    for k, hits in picked.items():
        begin,answer,end = offsets[k]
        q, a = text(begin+len(HEADS["user"]),answer-6),text(answer,end)
        layer, tr, note = stratum(q)
        require(frame[k][0] == layer, "stratum drift")
        samples.append((rank(source,k,"review"),dict(source=source,layer=layer,pair=k,
                        repeats=frame[k][1],unique=hits["unique"],written=hits["written"],tr=tr,note=note),
                        dict(question=q,answer=a)))
    print(source, totals, "distinct",len(frame),"sampled",len(samples),flush=True)
    return samples,sizes


def main(folder):
    os.umask(0o077)
    folder.mkdir(mode=0o700)
    require(digest(F17/"SHA256SUMS")=="1d0c68b862c70fb8f99f38ef585bc13747f5ca601ad88e54f8c2cfaa366e748c",
            "wrong F17 inventory")
    for path,base in ((F17/"SHA256SUMS", F17),(F17/"local-inputs.sha256",Path("."))):
        for line in path.read_text().splitlines():
            h,name=line.split("  ",1)
            require(digest(base/name)==h, "source drift: "+name)
    (x,y),(X,Y) = chat_pairs()
    tok = Tokenizer.from_file(str(TOKENIZER))
    ref = references()
    records, population = [], []
    for src, data, stream in zip(SOURCES,(x,X),(original(x,y),inserted(x,y,X,Y)),strict=True):
        sample, sizes = collect(src, data, stream, tok,ref)
        records.extend(sample)
        population.extend(sizes)
    mapping = []
    with (folder/"ballot.jsonl").open("x",encoding="utf-8") as f:
        for i,(_,info,pair) in enumerate(sorted(records),1):
            print(json.dumps(dict(id=i,**pair),ensure_ascii=False),file=f)
            mapping.append(dict(id=i,**info))
    write_csv(folder/"mapping.csv",mapping)
    write_csv(folder/"population.csv",population)


if __name__=="__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"frame")
