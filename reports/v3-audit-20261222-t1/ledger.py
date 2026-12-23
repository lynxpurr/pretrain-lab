"""Reconcile the archived T1/T2 aggregates with only the standard library."""
from collections import Counter
from pathlib import Path
import csv
import json
import sys

ROOT=Path(__file__).resolve().parent/"summary"


def read(name):
    with (ROOT/f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


def total(rows,k):
    return sum(int(r[k]) for r in rows)


def main(path):
    data=json.loads((ROOT/"totals.json").read_text())
    sources=data["sources"]
    counts=data["blocks"]
    assert not data["prefix_issues"]
    edges=read("trace")
    assert len(edges)==837 and total(edges,"copies")==915
    assert total(edges,"matched_lines")==837
    assert sum(int(r["old_extra_label"])*int(r["copies"]) for r in edges)==904
    assert counts["replay_blocks"]+904==counts["historical_overcount"]==61940
    assert counts["padding_before"]-counts["padding_after"]==counts["inserted"]
    assert total(read("prompts"),"prompts")==896
    first=read("first_ids")
    dist=read("distribution")
    positions=read("positions")
    for src,stats in sources.items():
        assert total([r for r in first if r["source"]==src],"count")==stats["supervised"]
        assert stats["labels"]==stats["body"]+stats["end_labels"]
        assert stats["headers"]==stats["supervised"]+stats.get("empty",0)+stats.get("cut_no_body",0)
        for field in ("labels","end_labels","turns"):
            aggregate=total([r for r in positions if r["source"]==src],field)
            slices=total([r for r in dist if r["source"]==src and r["lang"]!="all"
                          and r["subset"]=="all"],field)
            assert aggregate==slices==stats["supervised" if field=="turns" else field]
    results=[]
    for name,include in (("S0",["base"]),("increment",["added"]),("S2",["base","added"])):
        summed=Counter()
        for s in include:
            summed.update(sources[s])
        part=[r for r in dist if r["source"] in include and r["lang"]=="all"
              and r["length"]=="short" and r["subset"]=="all"]
        assert summed["short"]==total(part,"labels")
        assert summed["short_turns"]==total(part,"turns")==total(part,"end_labels")
        replay=counts["replay_labels"] if name!="increment" else 0
        results.append(dict(dataset=name,supervised_turns=summed["supervised"],short_turns=summed["short_turns"],
                            chat_labels=summed["labels"],body_labels=summed["body"],end_labels=summed["end_labels"],
                            replay_labels=replay,all_labels=summed["labels"]+replay,short_labels=summed["short"],
                            short_pct=round(100*summed["short"]/summed["labels"],6),
                            **{k:total(part,k) for k in ("pure","shape_digits","shape_letters","shape_alnum",
                               "shape_digit_plus","shape_intro","six_digit_3tok","six_title_3tok")}))
    assert [r["all_labels"] for r in results]==[189914530,1729826,191644356]
    for row in read("exposure"):
        assert int(row["first"])+int(row["left_cut"])==int(row["last"])+int(row["right_cut"])
        assert int(row["first"])==int(row["full"])+int(row["right_cut"])
        assert int(row["distinct_with_user"])<=int(row["distinct_full"])
        if row["mode"]=="shuffle":
            assert int(row["left_cut"])==int(row["right_cut"])==0
    with path.open("x",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)


if __name__=="__main__":
    main(Path(sys.argv[1]))
