"""Frozen F18 sampling design. No corpus or model dependencies."""
from collections import Counter, defaultdict
import csv
from hashlib import blake2b, sha256
from heapq import nsmallest
import math
from pathlib import Path

ROOT = Path("out/v3-keep/20261224-f18")
SEED = 20261224
SOURCES = ("base", "added")
VIEWS = ("unique", "written")
CAPS = dict(edge=4, overlap=6, zh_slots=32, en_slots=32, zh=12, en=12, unclear=12,
            notice_write=14, notice_word=8, date_capacity=16, broad_tr=12,
            broad_notice=10, language_slots=10, random=32)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def cap(source, layer):
    return 12 if (source,layer) == ("added","random") else CAPS[layer]


def digest(path):
    with path.open("rb") as f:
        return sha256(f.read()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("x",encoding="utf-8",newline="") as f:
        out = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def rank(source, key, copy, seed=SEED):
    return blake2b(f"{seed}/{source}/{key}/{copy}".encode(), digest_size=16).digest()


def draws(source, frame, seed=SEED):
    """Select first copies for the unique population and all copies for the written one."""
    layers = defaultdict(list)
    for k, (layer, repeats) in frame.items():
        require(layer in CAPS and repeats >= 1, "bad sampling unit")
        layers[layer].append(k)
    picked = defaultdict(Counter)
    totals = []
    for layer in CAPS:
        keys = layers[layer]
        limit = cap(source,layer)
        counts = (len(keys),sum(frame[k][1] for k in keys))
        for view, size in zip(VIEWS,counts,strict=True):
            ranks = ((rank(source,k,c,seed), k, c) for k in keys
                     for c in range(1 if view == "unique" else frame[k][1]))
            chosen = nsmallest(limit, ranks)
            for _, k, _ in chosen:
                picked[k][view] += 1
            totals.append(dict(source=source,layer=layer,view=view,population=size,cap=limit,
                               sampled=len(chosen),distinct_drawn=len({k for _,k,_ in chosen})))
    return picked, totals


def zero_upper(population, n):
    """Largest plausible positive count for zero hits, one-sided 95%, without replacement."""
    require(0 < n <= population, "invalid population or draw")
    def plausible(positive):
        if population-positive < n:
            return False
        return 20*math.comb(population-positive,n) >= math.comb(population,n)
    lo, hi = 0, population
    while lo < hi:
        mid = (lo+hi+1)//2
        if plausible(mid):
            lo = mid
        else:
            hi = mid-1
    return lo
