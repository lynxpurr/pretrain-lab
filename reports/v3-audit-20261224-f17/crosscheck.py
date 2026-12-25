"""Independently locate original immediate pairs from contiguous active label runs."""
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from sft_exposure import runs
from sft_supervision import BASE, TOKENIZER, mapping, read_csv, write_csv
from sft_turns import END, HEADS, LF, require
from retention_supply import DEFAULT_INDEX, categories, identity

# Supplemental checks. Broad cues include ambiguous references to names, ranks and codes.
ACTION = re.compile(r"保持|保留|原样|不变|不改|照抄|原文|原封|keep|retain|preserv|unchanged|as is|verbatim", re.I)
PERSON = re.compile(r"姓名|人名|名字|名称|专名|称呼|name|person|entity|entities", re.I)
NUMBER = re.compile(r"数值|数字|编号|数目|数量|号码|number|numeral|digit|quantit|amount", re.I)
TRANSLATE = re.compile(r"翻译|译|中翻英|英翻中|translat|render into", re.I)
NOTICE = re.compile(r"通知|通告|公告|告示|邀请函|\b(?:invitation|notice|announcement)s?\b", re.I)
CAP = re.compile(r"名额|限额|人数|限\s*\d+|places|spots|seats|capacity|attendees|participants|people", re.I)
DATE = re.compile(r"(?:\d+|[一二三四五六七八九十]+)月|\d+[-/]\d+|"
                  r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b", re.I)
DUE = re.compile(r"截止|截至|之前报名|deadline|registration closes|register by|sign up by", re.I)


def pairs():
    bounds = DEFAULT_INDEX
    starts = np.array([int(r["block"])*1024 + int(r["start"]) for r in read_csv(bounds)])
    x, y = mapping(BASE)
    a, b, q, complete = runs(x, y)
    tokens = x.ravel()
    headers = np.flatnonzero(tokens == 1)
    prev = headers[np.searchsorted(headers,a-3)-1]
    active = complete & (q >= 0) & (prev == q)
    selected = np.flatnonzero(active)
    require(np.all(np.searchsorted(starts,q[selected],side="right") ==
                   np.searchsorted(starts,a[selected],side="right")), "cross-dialogue pair")
    require(np.all(tokens[a[selected]-5] == END) and np.all(tokens[a[selected]-4] == LF),
            "user ending is not adjacent")
    require(len(selected)==816134 and (b[selected]-a[selected]+1).sum()==125448335, "pair counts")
    tok = Tokenizer.from_file(str(TOKENIZER))
    for start in range(0,len(selected),2048):
        chunk = selected[start:start+2048]
        queries = tok.decode_batch([tokens[q[i]+len(HEADS["user"]):a[i]-5].tolist() for i in chunk],
                                   skip_special_tokens=False)
        for i,user in zip(chunk,queries,strict=True):
            if not (TRANSLATE.search(user) or NOTICE.search(user)):
                continue
            answer = tok.decode(tokens[a[i]+1:b[i]+1].tolist(),skip_special_tokens=False)
            yield identity(tokens[q[i]:b[i]+2].tobytes()),user,answer


def main(dest, inspect=None):
    counts, unique, examples = Counter(), defaultdict(set), {}
    for pair, q, a in pairs():
        tags = categories(q,a)
        for name in ("translate_en_shared","translate_zh_shared"):
            if name in tags:
                examples[pair] = name, q, a
        if TRANSLATE.search(q) and PERSON.search(q) and NUMBER.search(q):
            tags.append("broad_name_number")
            if ACTION.search(q):
                tags.append("broad_keep")
        if NOTICE.search(q) and CAP.search(q) and DATE.search(q):
            tags.append("broad_notice")
            if DUE.search(q):
                tags.append("broad_deadline")
        for tag in tags:
            counts[tag] += 1
            unique[tag].add(pair)
    for key, expected in (("translation",13161),("notice",580),
                          ("translate_en_shared",7),("translate_zh_shared",12)):
        require(counts[key]==expected, "lexical count drift: "+key)
    if inspect:
        for idx, pair in enumerate(sorted(examples),1):
            inspect(idx, *examples[pair])
    tags = sorted(set(counts) | {"broad_keep","broad_name_number","broad_notice","broad_deadline"})
    write_csv(dest,[dict(feature=k, rows=counts[k], unique_pairs=len(unique[k])) for k in tags])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
