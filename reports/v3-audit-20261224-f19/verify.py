"""Check F19 aggregates from a checkout, or rejoin sources on the original workstation."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
T = HERE/"tables"
sys.path.insert(0,str(REPO/"tools"))
from quality_design import read_csv, require
from quality_report import estimate
from translation_report import ROOT, POOLS, VIEWS, METRICS, JUDGMENTS, report, pin


def check_summary():
    pin(HERE/"SHA256SUMS", HERE)
    pin(HERE/"inputs.sha256", REPO)
    population = read_csv(T/"population.csv")
    sources = read_csv(T/"sources.csv")
    multiplicities = read_csv(T/"multiplicity.csv")
    sample = read_csv(T/"sampling.csv")
    reviews = read_csv(T/"review.csv")
    reasons = read_csv(T/"reasons.csv")
    intervals = read_csv(T/"estimates.csv")
    require(len(population)==12 and len(sample)==9 and len(intervals)==33, "missing tables")
    require(all(r["outcome"] in JUDGMENTS[r["kind"]] for r in reasons), "unexpected judgment")
    require(sum(int(r["reviewed"]) for r in reviews) == 125, "review count")
    for r in reviews:
        part = [x for x in reasons if all(x[k]==r[k] for k in ("pool","kind","outcome"))]
        for field in ("reviewed",*VIEWS):
            require(sum(int(x[field]) for x in part)==int(r[field]), "reason subtotal")
    queues = read_csv(HERE/"queues.csv")
    require(sum(int(r["writes"]) for r in queues)==2523 and
            sum(int(r["labels"]) for r in queues)==88547, "wrong queue coverage")
    for k in ("ask","ask_extra","unsupported","restate","other","uncertain"):
        require(sum(int(r[k]) for r in queues)==sum(int(r["reviewed"]) for r in reviews
                if r["pool"]=="missing" and r["outcome"]==k), "queue sample drift")
    for pool in POOLS:
        pop = {r["subset"]:r for r in population if r["pool"]==pool}
        full = pop["all"]
        if pool=="missing":
            require([int(full[k]) for k in ("writes","source_turns","pairs","normalized_prompts",
                    "labels","clipped_conversations","auxiliary_fields","utterances_after")] ==
                    [2523,2523,2461,728,88547,0,0,0], "different replay scope")
            require(int(pop["context"]["writes"])==3 and int(pop["prior_review"]["writes"])==250,
                    "exclusions changed")
        for field in ("writes","source_turns","labels","repeats_from_writer","clipped_pairs"):
            require(sum(int(p[field]) for k,p in pop.items() if k!="all")==int(full[field]),
                    "scope subtotals")
            require(sum(int(r[field]) for r in sources if r["pool"]==pool)==int(full[field]),
                    "source subtotals")
        for name, field in (("pair","pairs"),("source","source_turns")):
            ms = [r for r in multiplicities if r["pool"]==pool and r["key"]==name]
            require(sum(int(r["units"]) for r in ms)==int(full[field]), "multiplicity units")
            require(sum(int(r["units"])*int(r["multiplicity"]) for r in ms)==int(full["writes"]),
                    "multiplicity writes")
        for view, field in zip(VIEWS,("pairs","writes","labels"), strict=True):
            frame, = [r for r in sample if r["pool"]==pool and r["view"]==view]
            N = int(pop["eligible"][field])
            draws = [x for x in reviews if x["pool"]==pool]
            n = sum(int(x[view]) for x in draws)
            require(N==int(frame["population"]) and n==int(frame["n"])==min(N,40 if pool=="missing" else 12),
                    "wrong sample")
            for item in (r for r in intervals if r["pool"]==pool and r["view"]==view):
                k = sum(int(x[view]) for x in draws if x["outcome"] in METRICS[item["metric"]])
                result = estimate([(N,n,k)])
                require(all(item[name]==str(value) for name,value in result.items()), "interval drift")
    print("Verified F19 source counts, repeated writes, review totals and 33 interval estimates.")


def local(rebuild):
    pin(HERE/"private-files.sha256",ROOT)
    with TemporaryDirectory(dir=ROOT) as tmp:
        folder = Path(tmp)
        if rebuild:
            # Keep temporary paths and historical build messages out of the public archive.
            subprocess.run([sys.executable,"-IB","tools/translation_replay.py",folder/"origin"],
                           stdout=subprocess.DEVNULL,cwd=REPO,check=True)
        else:
            (folder/"origin").symlink_to((ROOT/"origin").resolve(),target_is_directory=True)
        for name in ("frame.sha256","review.sha256","review.csv"):
            shutil.copyfile(ROOT/name,folder/name)
        for tool, target in (("translation_frame",folder/"frame"),("translation_trace",folder)):
            subprocess.run([sys.executable,"-IB",f"tools/{tool}.py",target],cwd=REPO,check=True)
        pin(HERE/"private-files.sha256",folder)
        subprocess.run([sys.executable,"-IB","tools/translation_review.py",folder,folder/"queues.csv"],
                       cwd=REPO,check=True)
        require((folder/"queues.csv").read_bytes()==(HERE/"queues.csv").read_bytes(),"queue drift")
        dest = folder/"tables"
        report(folder,dest)
        require({p.name:p.read_bytes() for p in dest.iterdir()} ==
                {p.name:p.read_bytes() for p in T.iterdir()}, "F19 table mismatch")
        print("Private raw records, label masks, samples and all eight tables verified.")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    opt = p.add_mutually_exclusive_group()
    opt.add_argument("--local",action="store_true")
    opt.add_argument("--rebuild",action="store_true")
    args = p.parse_args()
    check_summary()
    if args.local or args.rebuild:
        local(args.rebuild)
