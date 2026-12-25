"""F18 post-selection checks of earlier context and repeated S2 targets. Aggregates only."""
from bisect import bisect_right
from collections import Counter
import json
from pathlib import Path
import sys

from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality_design import ROOT, digest, read_csv, require, write_csv
from quality_delta import cues
from quality_frame import original
from retention_supply import DEFAULT_INDEX, S2, TOKENIZER, T4, chat_pairs, identity
from sft_turns import parse_chat


def context_counts(private, dest):
    choices = {r["id"]:r for r in read_csv(private/"decisions.csv")}
    selected = {r["pair"]:r for r in read_csv(private/"frame/mapping.csv")
                if r["source"] == "base" and choices[r["id"]]["task"] == "missing"}
    (x,y),_ = chat_pairs()
    require(digest(DEFAULT_INDEX)==(T4/"local.sha256").read_text().split()[0], "index drift")
    bounds = read_csv(DEFAULT_INDEX)
    starts = [int(r["block"])*1024+int(r["start"]) for r in bounds]
    tok = Tokenizer.from_file(str(TOKENIZER))
    seen = Counter()
    history = Counter()
    example = {}
    for begin, answer, end in original(x,y):
        pair = identity(x.ravel()[begin:end+1].tobytes())
        query = tok.decode(x.ravel()[begin+3:answer-6].tolist(), skip_special_tokens=False)
        hint = "missing_hint" in cues(query)
        if pair not in selected and not hint:
            continue
        start = starts[bisect_right(starts, begin)-1]
        if start == begin:
            prior = "first"
        else:
            turns, used = parse_chat(x.ravel()[start:begin],y.ravel()[start:begin])
            require(used == begin-start, "bad prior interval")
            if all(t.role == "system" for t in turns):
                prior = "empty_system" if all(t.body == t.end for t in turns) else "system_text"
            else:
                prior = "dialogue"
        if hint:
            history["hint_"+prior] += 1
        if pair not in selected:
            continue
        seen[pair] += 1
        history[prior] += 1
        example.setdefault(pair, set()).add(prior)
    require(seen == Counter({k:int(v["repeats"]) for k,v in selected.items()}), "missing audit joins")
    for observed in example.values():
        earlier = bool(observed - {"first","empty_system"})
        history["unique_with_context" if earlier else "unique_no_context"] += 1
    # S2 reuses some immediate pairs within otherwise different histories.
    pairs, prefixes = Counter(), Counter()
    with (S2/"units.jsonl").open() as f:
        for line in f:
            for conv in json.loads(line)["conversations"]:
                prefix = []
                for role, q, _, a in conv:
                    prefix.append((q,a))
                    pairs[q,a] += 1
                    prefixes[tuple(prefix)] += 1
    history.update(added_writes=sum(pairs.values()), added_pairs=len(pairs),
                   added_prefixes=len(prefixes), added_repeated_pairs=sum(v>1 for v in pairs.values()))
    write_csv(dest,[dict(metric=k,count=v) for k,v in sorted(history.items())])


if __name__ == "__main__":
    context_counts(ROOT, Path(sys.argv[1]))
