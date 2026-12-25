"""F18 secondary lexical cues and an out-of-sample query check. Do not change F17."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import sys

from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality_design import ROOT, digest, rank, read_csv, require, write_csv
from quality_frame import original
from retention_supply import (DEFAULT_INDEX, NOTE, TOKENIZER, TR, WRITE, chat_pairs, identity,
                              normalized)

DIRECTION = re.compile(r"(?:中|汉)(?:翻|译|转)英|英(?:翻|译|转)(?:中|汉)|"
                       r"(?:中文|汉语)转(?:成|为)?英[文语]|英[文语]转(?:成|为)?(?:中文|汉语)|"
                       r"\b(?:Chinese|Mandarin)[ -]to[ -]English\b|\bEnglish[ -]to[ -](?:Chinese|Mandarin)\b",re.I)
INVITE = re.compile(r"邀请函|邀请信|请柬|请帖|\binvitations?\b",re.I)
REQUEST = re.compile(r"撰写|拟写|代写|写一|起草|草拟|提供|生成|设计|创建|编写|"
                     r"\b(?:give|provide|write|draft|create|compose|generate|design)\b",re.I)
EMPTY = re.compile(r"(?:请|请帮我|能否|可以|请你)?(?:把|将|给定|给出|给|提供|为)?"
                   r"(?:给定的?|下面的?|以下的?|给出的?|所给的?|这份|这一|一|这个|这段|该)?"
                   r"(?:一组|一段|一个|一篇|一句|一份|段|个|篇|条|句)?(?:简短的?|常见的?)?"
                   r"(?:英文|英语|中文|汉语|法语|日语|西班牙语|德语)?"
                   r"(?:短文|段落|短文本|文本|句子|文章|短语|歌词|内容|文字|邮件|话)?"
                   r"[,，]?(?:请|将|把|请将|请把)?(?:其|它们|它|此文本)?翻译(?:成|为|到)?"
                   r"(?:英文|英语|中文|汉语|法语|法文|日文|日语|西班牙语|德语)[。.!！：:?？]*")
SEED = 20261225
TAGS = ("translation_delta","invitation_delta","missing_hint")


def cues(q):
    """Return additional flags only. A flag never certifies task or label quality."""
    tr = bool(TR.search(q))
    tags = []
    if not tr and DIRECTION.search(q):
        tags.append(TAGS[0])
    if not (NOTE.search(q) and WRITE.search(q)) and INVITE.search(q) and REQUEST.search(q):
        tags.append(TAGS[1])
    if tr and len(q) < 100 and EMPTY.fullmatch("".join(q.split())):
        tags.append(TAGS[2])
    return tags


def main(dest):
    os.umask(0o077)
    (x,y),_ = chat_pairs()
    require(digest(DEFAULT_INDEX)=="54fe8b0e3d94cb2479afa195b69d8ca9dd61bc81cf027ceb7695c62e1dce2490",
            "index drift")
    with (ROOT/"frame/ballot.jsonl").open() as f:
        blocked = {normalized(json.loads(s)["question"]) for s in f}
    tok = Tokenizer.from_file(str(TOKENIZER))
    groups = defaultdict(dict)
    counts = Counter()
    rep = Counter()
    tokens = x.ravel()
    for begin,answer,end in original(x,y):
        q = tok.decode(tokens[begin+3:answer-6].tolist(),skip_special_tokens=False)
        tags = cues(q)
        if not tags:
            continue
        name = normalized(q)
        k = identity(tokens[begin:end+1].tobytes())
        for tag in tags:
            counts[tag] += 1
            if name in blocked:
                rep[tag] += 1
            # Choose a representative response independent of its text quality.
            choice = rank("representative",k,0,SEED)
            if name not in groups[tag] or choice < groups[tag][name][0]:
                groups[tag][name] = choice, begin, answer, end
    population, picks = [], defaultdict(list)
    for tag in TAGS:
        available = groups[tag].keys()-blocked
        chosen = sorted(available,key=lambda q:rank(tag,q,0,SEED))[:12]
        population.append(dict(cue=tag, written=counts[tag], unique_prompts=len(groups[tag]),
                               excluded_writes=rep[tag], remaining=len(available), sample=len(chosen)))
        for q in chosen:
            require(q not in blocked, "reviewed prompt leaked")
            picks[q].append(tag)
    dest.mkdir(mode=0o700)
    mapping = []
    with (dest/"ballot.jsonl").open("x",encoding="utf8") as f:
        for i,name in enumerate(sorted(picks,key=lambda q:rank("shuffle",q,0,SEED)),1):
            _,begin,answer,end = groups[picks[name][0]][name]
            q = tok.decode(tokens[begin+3:answer-6].tolist(),skip_special_tokens=False)
            a = tok.decode(tokens[answer:end].tolist(),skip_special_tokens=False)
            require(name == normalized(q), "selection mismatch")
            print(json.dumps(dict(id=i,question=q,answer=a),ensure_ascii=False),file=f)
            mapping.extend(dict(id=i,cue=tag) for tag in picks[name])
    write_csv(dest/"mapping.csv", mapping)
    write_csv(dest/"population.csv",population)
    print(population)


if __name__=="__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"delta")
