"""F19 aggregate reports. Input records, joins and individual decisions stay private."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality_design import require, read_csv, write_csv, digest
from quality_report import estimate, keyed
from retention_checks import normalized

ROOT = Path("out/v3-keep/20261224-f19")
POOLS = ("missing", "to_zh", "to_en")
VIEWS = ("pair", "write", "label")
JUDGMENTS = {
    "no_text": {"ask", "ask_extra", "restate", "other", "unsupported"},
    "possible_generation":{"uncertain"},
    "provided":{"faithful", "meaning_error", "not_done", "uncertain"},
    "other_language":{"uncertain"}, "mixed":{"uncertain"}, "title_only":{"uncertain"},
    "not_translation":{"other"},
}
METRICS = {
    "asks": {"ask","ask_extra"}, "asks_alone":{"ask"}, "unsupported":{"unsupported"},
    "instruction_only":{"restate"}, "translated":{"faithful"},
    "translation_error":{"meaning_error","not_done"}, "uncertain":{"uncertain"},
}


def pin(path, folder):
    for line in path.read_text().splitlines():
        h,name = line.split("  ",1)
        require(digest(folder/name)==h,"fingerprint mismatch: "+name)


def read_traced(root):
    rows = []
    with (root/"frame/rows.jsonl").open() as f, (root/"trace.jsonl").open() as g:
        for x,y in zip(map(json.loads,f),map(json.loads,g),strict=True):
            require((x["index"],x["turn"]) == (y["index"],y["turn"]),"trace out of order")
            require(not y["pair_clipped"] and x["labels"]>1,"invalid answer")
            rows.append({**x, **y})
    require(len({(r["index"],r["turn"]) for r in rows}) == len(rows) == 3002,"incomplete trace")
    return rows


def summary(rows):
    queries = defaultdict(set)
    literal = defaultdict(set)
    lines = Counter()
    pairs = Counter()
    for r in rows:
        queries[normalized(r["question"])].add(r["answer"])
        literal[r["question"]].add(r["answer"])
        lines[r["source"],r["line"],r["turn"]] += 1
        pairs[r["pair"]] += 1
    return dict(writes=len(rows), source_turns=len(lines), pairs=len(pairs),
                labels=sum(r["labels"] for r in rows), repeats_from_writer=len(rows)-len(lines),
                duplicate_source_pairs=len(lines)-len(pairs), repeated_pairs=sum(n>1 for n in pairs.values()),
                raw_prompts=len(literal), normalized_prompts=len(queries),
                multianswer_exact=sum(len(v)>1 for v in literal.values()),
                multianswer_normalized=sum(len(v)>1 for v in queries.values()),
                most_answers=max((len(v) for v in queries.values()),default=0),
                utterances_before=sum(bool(r["earlier"]) for r in rows),
                utterances_after=sum(bool(r["following"]) for r in rows),
                auxiliary_fields=sum(bool(r["auxiliary"]) for r in rows),
                clipped_conversations=sum(r["clipped"] for r in rows),
                clipped_pairs=sum(r["pair_clipped"] for r in rows))


def populations(rows):
    counts, sources, repeats = [], [], []
    for pool in POOLS:
        part = [r for r in rows if r["pool"]==pool]
        groups = {
            "all":part,
            "context":[r for r in part if r["context"]!="first"],
            "prior_review":[r for r in part if r["context"]=="first" and r["blocked"]],
            "eligible":[r for r in part if r["eligible"]],
        }
        require(sum(map(len,list(groups.values())[1:]))==len(part),"nonexclusive strata")
        for subset, data in groups.items():
            counts.append(dict(pool=pool,subset=subset,**summary(data)))
        for source,cat in sorted({(r["source"],r["category"]) for r in part}):
            data = [r for r in part if r["source"]==source and r["category"]==cat]
            sources.append(dict(pool=pool,source=source,category=cat,**summary(data)))
        for key in ("pair","source"):
            freq = Counter(r["pair"] if key=="pair" else (r["source"],r["line"],r["turn"]) for r in part)
            for multiplicity, units in sorted(Counter(freq.values()).items()):
                repeats.append(dict(pool=pool,key=key,multiplicity=multiplicity,units=units,
                                    writes=units*multiplicity))
    return counts,sources,repeats


def reviewed(root, records):
    scores = keyed(read_csv(root/"review.csv"))
    links = keyed(read_csv(root/"frame/link.csv"))
    with (root/"frame/ballot.jsonl").open() as f:
        ballot = keyed([dict(row,id=str(row["id"])) for row in map(json.loads,f)])
    require(scores.keys()==links.keys()==ballot.keys(),"missing review")
    by_key = defaultdict(list)
    for r in records:
        if r["eligible"]:
            by_key[r["pool"],r["pair"]].append(r)
    used = set()
    joined = []
    for uid, r in scores.items():
        m = links[uid]
        k = m["pool"],m["key"]
        require(k in by_key and k not in used, "unpaired review")
        used.add(k)
        data = by_key[k]
        require(all(x["question"]==ballot[uid]["question"] and
                    x["answer"]==ballot[uid]["answer"] for x in data),"wrong ballot")
        times = {name:int(m[name]) for name in VIEWS}
        require(all(v>=0 for v in times.values()) and sum(times.values()) and
                times["pair"]<=1 and times["write"]<=len(data) and
                times["label"]<=sum(x["labels"] for x in data),"bad draw counts")
        require(r["outcome"] in JUDGMENTS.get(r["kind"],set()) and r["reason"].strip(),"bad label")
        joined.append(dict(pool=k[0], **times, kind=r["kind"], outcome=r["outcome"], reason=r["reason"]))
    return joined


def estimates(sizes, rows):
    keys = {(r["pool"],r["view"]) for r in sizes}
    require(keys=={(p,v) for p in POOLS for v in VIEWS} and len(keys)==len(sizes),"missing frame")
    out = []
    for r in sizes:
        pool,view = r["pool"],r["view"]
        N,n = int(r["population"]),int(r["n"])
        selected = [a for a in rows if a["pool"]==pool and int(a[view])>0]
        require(n==sum(int(a[view]) for a in selected)==min(N,40 if pool=="missing" else 12),
                "wrong review denominator")
        require(0 < int(r["distinct"]) <= n, "wrong distinct count")
        for metric, outcomes in METRICS.items():
            if pool=="missing" and metric in ("translated","translation_error"):
                continue
            if pool!="missing" and metric not in ("translated","translation_error","uncertain"):
                continue
            hits = sum(int(a[view]) for a in selected if a["outcome"] in outcomes)
            out.append(dict(pool=pool,view=view,metric=metric,**estimate([(N,n,hits)])))
    return out


def conflicts(root):
    """Describe shared questions in the merged review. This is not a fresh sample."""
    groups = defaultdict(lambda:defaultdict(list))
    labels = keyed(read_csv(root/"review.csv"))
    link = keyed(read_csv(root/"frame/link.csv"))
    for row in map(json.loads,(root/"frame/ballot.jsonl").read_text().splitlines()):
        i = str(row["id"])
        if link[i]["pool"] != "missing":
            continue
        q = row["question"]
        groups["exact"][q].append(labels[i]["outcome"])
        groups["normalized"][normalized(q)].append(labels[i]["outcome"])
    output = []
    for kind, data in groups.items():
        mixed = sum("unsupported" in values and bool(set(values) & METRICS["asks"])
                    for values in data.values())
        output.append(dict(grouping=kind, prompts=len(data), multiple=sum(len(v)>1 for v in data.values()),
                           ask_and_unsupported=mixed))
    return output


def collapse(rows, fields):
    cnt = defaultdict(Counter)
    for r in rows:
        cnt[tuple(r[k] for k in fields)].update(dict(reviewed=1, **{v:r[v] for v in VIEWS}))
    return [dict(**dict(zip(fields,k)),**totals) for k,totals in sorted(cnt.items())]


def report(root, dest):
    pin(root/"frame.sha256",root/"frame")
    pin(root/"review.sha256",root)
    traced = read_traced(root)
    counts, sources, repeats = populations(traced)
    current = counts[0]
    require((current["writes"],current["normalized_prompts"],current["utterances_before"]) ==
            (2523,728,3), "F18 mismatch")
    selections = reviewed(root,traced)
    sizes = read_csv(root/"frame/sizes.csv")
    for size in sizes:
        group, = [c for c in counts if c["subset"]=="eligible" and c["pool"]==size["pool"]]
        require(int(size["population"]) == group[{"write":"writes","label":"labels",
                                                 "pair":"pairs"}[size["view"]]], "wrong population")
        require(int(size["distinct"]) == sum(r[size["view"]]>0 for r in selections
                                             if r["pool"]==size["pool"]), "changed sample IDs")
    dest.mkdir()
    for name,rows in (("population",counts),("sources",sources),("multiplicity",repeats),
                      ("sampling",sizes),("review",collapse(selections,("pool","kind","outcome"))),
                      ("reasons",collapse(selections,("pool","kind","outcome","reason"))),
                      ("conflicts",conflicts(root)),("estimates",estimates(sizes,selections))):
        write_csv(dest/(name+".csv"),rows)
    print("Joined",len(traced),"writes,",len(selections),"unique reviews. Eight tables rebuilt.")


if __name__ == "__main__":
    report(ROOT,Path(sys.argv[1]))
