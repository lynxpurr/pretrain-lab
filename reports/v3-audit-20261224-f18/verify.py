"""F18 public arithmetic check, with optional private replay on the original workstation."""
import argparse
from collections import Counter
import csv
import hashlib
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
T = HERE/"tables"
sys.path.insert(0,str(REPO/"tools"))
from quality_design import CAPS, ROOT, SOURCES, VIEWS, cap, read_csv, require, zero_upper
from quality_report import BILINGUAL, TRANS, estimate, report, verify_local


def pins(path, root):
    for line in path.read_text().splitlines():
        h,name = line.split("  ",1)
        file = (root/name).resolve()
        require(file.is_relative_to(root.resolve()), "path outside inventory")
        with file.open("rb") as f:
            require(hashlib.file_digest(f,"sha256").hexdigest() == h, name)


def positive(row, metric):
    task = row["task"]
    if metric in ("bilingual","translation"):
        return task in (BILINGUAL if metric == "bilingual" else TRANS)
    if metric == "tr_miss":
        return task in BILINGUAL and row["tr"] == "0"
    if metric == "event_miss":
        return task == "event" and row["note"] == "0"
    if metric.startswith("bilingual_"):
        return task in BILINGUAL and row["quality"] == metric.split("_")[1]
    if metric == "event_ok":
        return task == "event" and row["quality"] == "ok"
    return task == metric


def public():
    pins(HERE/"SHA256SUMS", HERE)
    pins(HERE/"inputs.sha256", REPO)
    strata = read_csv(T/"strata.csv")
    cells = read_csv(T/"cells.csv")
    require(len(strata)==len(CAPS)*len(SOURCES)*len(VIEWS),"incomplete strata")
    totals = {("base","unique"):751888,("base","written"):816134,
              ("added","unique"):299478,("added","written"):299484}
    for k, expected in totals.items():
        sub = [r for r in strata if (r["source"],r["view"]) == k]
        require({r["layer"] for r in sub} == set(CAPS), "missing layer")
        require(sum(int(r["population"]) for r in sub) == expected, "population drift")
    for row in strata:
        N,n = int(row["population"]),int(row["sampled"])
        require(n==min(N,cap(row["source"],row["layer"])),"sample size")
        part = [c for c in cells if all(c[k]==row[k] for k in ("source","view","layer"))]
        require(n==sum(int(x["n"]) for x in part),"wrong number of draws")
        if n:
            require(int(row["zero_upper_count"])==zero_upper(N,n),"zero bound")
        for metric in ("bilingual","event","tr_miss","event_miss","missing","ambiguous"):
            require(int(row[metric])==sum(int(x["n"]) for x in part if positive(x,metric)),metric)
    estimates = read_csv(T/"estimates.csv")
    for e in estimates:
        pieces = []
        for r in strata:
            if (e["source"],e["view"]) != (r["source"],r["view"]):
                continue
            N,n = int(r["population"]),int(r["sampled"])
            part = [c for c in cells if all(c[k]==r[k] for k in ("source","view","layer"))
                    and (e["domain"]=="all" or c[e["domain"]]=="1")]
            m = sum(int(x["n"]) for x in part)
            if not m:
                continue
            require(m==n or N==n,"non-census mixed domain")
            metric = e["metric"]
            hits = (int(r[metric]) if metric in ("explicit","event_constraints") else
                    sum(int(x["n"]) for x in part if positive(x,metric)))
            pieces.append((m if n==N else N,m,hits))
        result = estimate(pieces)
        require(all(str(v)==e[k] for k,v in result.items()), "rate drift: "+metric)
    review = read_csv(T/"review.csv")
    require(sum(int(r["reviewed"]) for r in review)==209, "review count")
    require(sum(int(r["reviewed"]) for r in review if r["task"]=="missing") ==
            sum(int(r["reviewed"]) for r in read_csv(T/"missing.csv")),"missing-source counts")
    require(sum(int(r["sample"]) for r in read_csv(T/"supplement.csv"))==31,"supplement size")
    print("F18 public tables, finite-population bounds and weighted estimates verified.")


def local():
    pins(HERE/"private-files.sha256",ROOT)
    verify_local(ROOT)
    pins(HERE.parent/"v3-audit-20261224-f17/local-inputs.sha256",REPO)
    with TemporaryDirectory(dir=ROOT) as tmp:
        scratch = Path(tmp)
        for name in ("frame","delta"):
            subprocess.run([sys.executable,"-uIB",REPO/"tools"/("quality_"+name+".py"),scratch/name],
                           cwd=REPO,check=True)
            pins(ROOT/(name+".sha256"),scratch/name)
        dest = scratch/"tables"
        report(ROOT,dest)
        subprocess.run([sys.executable,"-IB",REPO/"tools/quality_context.py",dest/"context.csv"],
                       cwd=REPO,check=True)
        require({f.name:f.read_bytes() for f in dest.iterdir()} ==
                {f.name:f.read_bytes() for f in T.iterdir()},"private replay mismatch")
    print("F18 private draws, context and all eight aggregate tables match.")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--local",action="store_true",help="requires pinned training inputs and private labels")
    a = p.parse_args()
    public()
    if a.local:
        local()
