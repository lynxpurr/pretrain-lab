"""Trace each v2e writer call to its input record. Run in an isolated interpreter."""
import argparse
from collections import Counter
import csv
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sft_origins import BASE, FLAGS, REV, old, verify

ROOT = Path("out/v3-keep/20261224-f19")
RAW = Path("data/raw/minimind_dataset/sft_t2t_mini.jsonl")
BOUNDS = Path("out/v3-audit/20261223-t4/local/intervals.csv")
BOUNDS_HASH = "54fe8b0e3d94cb2479afa195b69d8ca9dd61bc81cf027ceb7695c62e1dce2490"
RAW_HASH = "abb1e76b2056e14728beb78db96b7b3c491a0bef1ed3e34a9b381b28f29fa518"


def check(path, pin):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest() != pin:
            raise ValueError("input drift: "+str(path))


def replay(dest):
    os.umask(0o077)
    if dest.exists():
        raise FileExistsError(dest)
    check(RAW, RAW_HASH)
    check(BOUNDS, BOUNDS_HASH)
    expected = old("data/sft-mix-v2e/SHA256SUMS")
    verify(BASE, expected)
    with TemporaryDirectory(prefix="sft-source-") as tmp:
        work = Path(tmp)
        for mod in ("build_sft", "build_sft_v2", "gen_sft_v2_extra"):
            (work/(mod+".py")).write_bytes(old("tools/"+mod+".py"))
        subprocess.run([sys.executable, "-IB", "gen_sft_v2_extra.py"], cwd=work, check=True)
        extras = work/"data/sft-extra-v2"
        verify(extras, old("data/sft-extra-v2/SHA256SUMS"))
        sys.path.insert(0, str(work))
        import build_sft_v2 as builder
        if any(Path(sys.modules[m].__file__).parent != work for m in ("build_sft", "build_sft_v2")):
            raise RuntimeError("historical builder not isolated")
        # Capture first-copy line numbers before the historical deterministic shuffle.
        lines = {}
        load = builder.load_extras

        def indexed_extras(path, repeat):
            items = load(path, repeat)
            if repeat:
                width = len(items)//repeat
                for i, rec in enumerate(items):
                    lines[id(rec)] = (path.stem, 1+i%width)
            return items

        builder.load_extras = indexed_extras
        counts = Counter()
        out = work/"mix"
        with (work/"source.csv").open("x", newline="") as f, BOUNDS.open() as b:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(("source","line","category"))
            intervals = csv.DictReader(b)

            class TracedWriter(builder.BlockWriter):
                def add_conversation(self, ids, mask):
                    # Only inspect the caller of the two pinned v2e write sites.
                    ctx = sys._getframe(1).f_locals
                    num = ctx["stats"]["n_read"]
                    if num:
                        source, category = "raw", ctx["cat"]
                    else:
                        source, num = lines[id(ctx["rec"])]
                        category = ctx["name"]
                    super().add_conversation(ids, mask)
                    end = len(self.cur_t)
                    r = next(intervals)
                    if (self.blocks, end-len(ids), end) != tuple(int(r[k]) for k in ("block","start","stop")):
                        raise ValueError("v2e conversation boundary mismatch")
                    writer.writerow((source,num,category))
                    counts[category] += 1

            builder.BlockWriter = TracedWriter
            sys.argv = ["build_sft_v2.py","--extra-dir",str(extras),"--out-dir",str(out),*FLAGS]
            builder.main()
            if next(intervals,None) is not None:
                raise ValueError("missing historical writes")
        verify(out,expected)
        ref = json.loads((BASE/"meta.json").read_text())
        if dict(counts) != ref["v2_changes"]["train_conv_by_cat"] or sum(counts.values()) != 595348:
            raise ValueError("category mismatch")
        dest.mkdir(mode=0o700)
        shutil.copyfile(work/"source.csv",dest/"source.csv")
        shutil.copytree(extras,dest/"extras")
        print(REV, sum(counts.values()), "source joins, all bounds, categories and four files verified")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path, nargs="?", default=ROOT/"origin")
    replay(p.parse_args().dest)
