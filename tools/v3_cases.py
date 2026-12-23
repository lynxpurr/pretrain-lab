"""Generate the frozen sampler screen and audit prompts against packed v2e data."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import re
import sys

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_eval_leak import norm, overlap

NUM_GROUPS = 32
TASKS = ("copy", "lookup", "update", "json", "add", "evidence")


def make_cases():
    rng = random.Random(3122126)
    numbers = iter(map(str, rng.sample(range(1000, 10000), NUM_GROUPS * 12)))
    cities = "洛阳 镇江 佛山 银川 青岛 金华 台州 遵义 绵阳 温州 济宁 大同 邯郸 廊坊 柳州 珠海".split()
    names = "青松 红枫 秋水 白帆 金桂 灰鹤 苍山 碧海 青竹 星云 银杏 暖阳 冬雪 蓝鲸 月牙 晨风".split()
    sums = rng.sample([(a, b) for a in range(34, 99) for b in range(33, 96)
                       if a+b >= 100 and a%10+b%10 >= 10], NUM_GROUPS)
    rows = []
    for i in range(NUM_GROUPS):
        def put(tag, question, expected, history=()):
            messages = [{"role": role, "content": value} for role, value in history]
            messages.append({"role": "user", "content": question})
            rows.append(dict(id=f"{tag}-{i:02d}", group=i, task=tag,
                             messages=messages, expected=expected))

        code = next(numbers)
        put("copy", f"档案索引为 {code}。原样抄录这个四位索引，不能加前缀。", code)
        keys = rng.sample(names, 4)
        values = [next(numbers) for _ in keys]
        table = "、".join(f"{k}组 {v}" for k, v in zip(keys, values))
        j = i % 4
        put("lookup", f"仓位分配为{table}。{keys[j]}组分到哪个仓位？只写四位数。", values[j])
        old, other, new = next(numbers), next(numbers), next(numbers)
        put("update", f"把{keys[0]}组改到 {new} 室。现在{keys[i%2]}组在哪间？仅写四位房号。",
            [new, other][i%2], [("user", f"排班表中{keys[0]}组在 {old} 室，{keys[1]}组在 {other} 室。"),
                                ("assistant", "已记下排班表。")])
        city = rng.choice(cities)
        code = rng.choice("HJKLMNPQRS")+next(numbers)
        fields = [f"目的城市为{city}", f"运单编码为{code}"]
        record = "，".join(fields[::(-1)**(i%2)])
        put("json", f"货运登记单写着{record}。只返回 JSON 对象，编码用 id，城市用 city，两个值都是字符串。",
            dict(id=code, city=city))
        a, b = sums[i]
        put("add", f"上午登记了 {a} 盒，下午又登记 {b} 盒。全天共登记几盒？只写总数。", str(a+b))
        val = next(numbers)
        put("evidence", f"本页只列有{keys[0]}站的编号 {val}。按本页查{keys[(i//2)%2]}站的编号，"
            "有则仅返回四位数，未列出则只写缺失。", val if (i//2)%2 == 0 else "缺失")
    return rows


def user_texts(row):
    return [norm(m["content"]) for m in row["messages"] if m["role"] == "user"]


def audit(rows, data_dir, tokenizer):
    # All normalized substrings including single characters. Reverse hits are
    # printed as review candidates, without revealing unrelated source content.
    prompts = [(row["id"], u) for row in rows for u in user_texts(row)]
    assert len({r["id"] for r in rows}) == len(rows) == NUM_GROUPS*len(TASKS)
    assert all(u for _, u in prompts)
    for path in ("tests.json", "tests-holdout-v3.json"):
        for q in json.loads((Path("data/eval")/path).read_text()):
            for key, u in prompts:
                if overlap(u, norm(q["prompt"])):
                    raise ValueError(f"legacy overlap {key} {q['id']}")
    reverse = defaultdict(set)
    for i, (key, u) in enumerate(prompts):
        if any(overlap(u, v) for _, v in prompts[:i]):
            raise ValueError(f"duplicate or nested prompt {key}")
        for start in range(len(u)):
            for end in range(start+1, len(u)+1):
                reverse[u[start:end]].add(key)
    full = re.compile("|".join(re.escape(u) for _, u in prompts))
    assert full.search("测试"+prompts[0][1]) and prompts[0][0] in reverse[prompts[0][1][:2]]
    tok = Tokenizer.from_file(str(tokenizer))
    x = np.memmap(data_dir/"train.bin", dtype=np.uint16, mode="r")
    h = tok.encode("<|im_start|>user\n").ids
    assert h == [1, 23062, 201] and tok.token_to_id("<|im_end|>") == 2
    p = np.flatnonzero(x == 1)
    starts = p[x[p+1] == h[1]] + len(h)
    ends = np.flatnonzero(x == 2)
    # Exclude padding and the following conversation for truncated source turns.
    stops = np.minimum(ends[np.minimum(ends.searchsorted(starts), len(ends)-1)],
                       ((starts-len(h))//1024+1)*1024)
    counts, full_hits = Counter(), 0
    for start, stop in zip(starts, stops):
        user = norm(tok.decode(x[start:stop].tolist(), skip_special_tokens=False))
        if not user:
            continue
        if full.search(user):
            full_hits += 1
        elif user in reverse:
            counts[user] += 1
    print(f"questions={len(rows)} user_turns={len(prompts)} train_users={len(starts)} "
          f"full_prompt_hits={full_hits} reverse_turns={sum(counts.values())}")
    for word, count in counts.most_common():
        print(f"reverse {word!r} training_turns={count} cases={len(reverse[word])}")
    if full_hits:
        raise ValueError("Full evaluation prompt in training file")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--data-dir", type=Path, default=Path("data/sft-mix-v2e"))
    parser.add_argument("--tokenizer", type=Path, default=Path("data/tokenizer-32k/tokenizer.json"))
    args = parser.parse_args()
    cases = make_cases()
    if args.audit:
        audit(cases, args.data_dir, args.tokenizer)
    else:
        for case in cases:
            print(json.dumps(case, ensure_ascii=False))
