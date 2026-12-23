"""Reproduce the T4 tables under a temporary directory. No model is loaded."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
ENV=dict(os.environ, CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="2")


def verify(path,base):
    for line in path.read_text().splitlines():
        expected,name=line.split("  ",1)
        with (base/name).open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=expected:
                raise ValueError("input mismatch: "+name)


def run(name,*args):
    subprocess.run([sys.executable,"-uIB",f"tools/{name}.py",*args],check=True,env=ENV)


def main(index):
    for name in ("code","inputs"):
        verify(ROOT/f"{name}.sha256",Path("."))
    for root in ("data/sft-mix-v2e","data/shards","out/v3-short/20261221-p1/s2",
                 "reports/v3-audit-20261222-t1","reports/v3-fields-20261222-d4"):
        verify(Path(root)/"SHA256SUMS",Path(root))
    with TemporaryDirectory(prefix="t4-") as tmp:
        local=Path(tmp)
        intervals=local/"intervals.csv"
        if index:
            shutil.copyfile(index,intervals)
        else:
            run("sft_origins",intervals)
        if hashlib.sha256(intervals.read_bytes()).hexdigest()!=(ROOT/"local.sha256").read_text().split()[0]:
            raise ValueError("interval mismatch")
        run("sft_support_rows",intervals,local/"features")
        run("sft_support",local/"features",local/"summary")
        run("sft_support_check",local,local/"summary",local/"request_candidates.csv")
        verify(ROOT/"local.sha256",local)
        run("sft_support_literal",intervals,local/"literal.csv")
        subprocess.run([sys.executable, "-IB", ROOT/"review.py", local/"request_candidates.csv",
                        local/"review.csv"],check=True,env=ENV)
        for name in ("literal.csv", "review.csv"):
            if (local/name).read_bytes() != (ROOT/name).read_bytes():
                raise ValueError(name)
            print("matched",name)
        if (local/"features/totals.json").read_bytes()!=(ROOT/"totals.json").read_bytes():
            raise ValueError("totals mismatch")
        archived=ROOT/"summary"
        if {f.name for f in archived.iterdir()}!={f.name for f in (local/"summary").iterdir()}:
            raise ValueError("file list mismatch")
        for f in sorted(archived.iterdir()):
            if f.read_bytes()!=(local/"summary"/f.name).read_bytes():
                raise ValueError(f.name)
            print("matched",f.name)
    print("T4 inputs, interval index, private feature fingerprints and all aggregate tables verified.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index",type=Path,help="reuse an existing SHA-checked v2e interval index")
    main(parser.parse_args().index)
