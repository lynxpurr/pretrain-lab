"""Tabulate frozen reviewer decisions with the multiplicity of each local query."""
import csv
import hashlib
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def summarize(private, dest):
    pins = dict(line.split("  ", 1)[::-1] for line in (ROOT / "local.sha256").read_text().splitlines())
    if hashlib.sha256(private.read_bytes()).hexdigest() != pins["request_candidates.csv"]:
        raise ValueError("candidate list or ordering changed")
    counts = Counter()
    exposures = Counter()
    with private.open(newline="") as f, (ROOT / "labels.csv").open(newline="") as g:
        stream = zip(csv.DictReader(f), csv.DictReader(g), strict=True)
        for index, (candidate, decision) in enumerate(stream, start=1):
            if str(index) != candidate["id"] or str(index) != decision["review_id"]:
                raise ValueError("review ids out of order")
            reason = decision["reason"]
            if not reason or int(candidate["copies"]) <= 0:
                raise ValueError("invalid review")
            counts[reason] += 1
            exposures[reason] += int(candidate["copies"])
    with dest.open("x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("reason", "unique", "rows"))
        for reason in sorted(counts):
            writer.writerow((reason, counts[reason], exposures[reason]))


if __name__ == "__main__":
    summarize(*map(Path, sys.argv[1:]))
