"""Freeze verified d4 inputs, then measure only A and the three original S0 baselines."""
import argparse
import csv
from datetime import datetime
import fcntl
import json
import math
from pathlib import Path
import sys
import time

from tokenizers import Tokenizer
import torch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from role_cases import BASELINES, ROOT, TOKENIZER, check, controls, read_rows, save_rows, sha
from role_controls import DATES, opposite, require, score
from short_eval import infer, load_model
from short_report import reference_loss

D2=Path("reports/v3-instruction-20261222-d2")
D2_HASH="9e211c74c7124b78878d734a3688304563402cc357bd6add22d9d70adffa47a5"
SCRIPTS=("role_cases","role_controls","role_run","short_eval","short_report","model","eval",
         "short_audit","short_paired_cases","short_cases","check_eval_leak")


def verify_manifest(path, root=Path(".")):
    expected={}
    for line in path.read_text().splitlines():
        checksum,name=line.split("  ",1)
        file=root/name
        require(file not in expected and sha(file)==checksum, f"input changed: {file}")
        expected[file]=checksum
    return expected


def weights(arm):
    require(arm in BASELINES,"not a registered baseline")
    info=json.loads((D2/"raw"/f"{arm}-pilot.json").read_text())
    require(info["model"]==arm and info["step"]==3815 and info["tokenizer"]==sha(TOKENIZER),"old model metadata")
    return Path(info["checkpoint"]), info["sha256"]


def prep(folder):
    require(sha(D2/"SHA256SUMS")==D2_HASH,"unverified d2 manifest")
    verify_manifest(D2/"SHA256SUMS",D2)
    verify_manifest(folder/"sources.sha256")
    files=[folder/f for f in ("protocol.md","audit.log","controls-test.log","sources.sha256",
                               "overlap.csv","cases/pilot.jsonl","cases/positions.csv","cases/controls.csv")]
    files += [Path("tools",s+".py") for s in SCRIPTS]
    files += [TOKENIZER,Path("tests/test_role_controls.py"),D2/"SHA256SUMS"]
    require("D4 preflight completed" in (folder/"audit.log").read_text(),"incomplete scan")
    require((folder/"controls-test.log").read_text().strip().endswith("OK"),"controls not run")
    with (folder/"overlap.csv").open() as f:
        hits=list(csv.DictReader(f))
    require(hits and all(r["triage"] in ("short_fragment","inspect_fragment") and
                          r["direction"]=="reverse" for r in hits),"full overlap")
    rows=read_rows(folder/"cases/pilot.jsonl")
    for name,values in [("positions",check(rows,Tokenizer.from_file(str(TOKENIZER)))),
                        ("controls",controls(rows))]:
        with (folder/f"cases/{name}.csv").open() as f:
            require(list(csv.DictReader(f))==[{k:str(v) for k,v in m.items()} for m in values],
                    "preflight table mismatch")
    for arm in BASELINES:
        ckpt,pin=weights(arm)
        files.append(D2/"raw"/f"{arm}-pilot.json")
        require(sha(ckpt)==pin, "wrong model")
        files.append(ckpt)
        print("Baseline",arm,pin[:16],flush=True)
    return files


def freeze(folder):
    files=prep(folder)
    with (folder/"inputs.sha256").open("x") as f:
        for path in files:
            print(sha(path)+"  "+str(path),file=f)
    print(datetime.now().astimezone().isoformat(timespec="seconds"),len(files),"inputs frozen",flush=True)


def alternatives(r):
    if r["task"].startswith("literal_"):
        return {}
    role,field=r["role"],r["field"]
    values=r["bindings"]
    candidates={"target":r["value"],"other":values[opposite(role)][field]}
    if field in DATES:
        candidates["date"]=values[role][DATES[1-DATES.index(field)]]
    require(len(set(candidates.values()))==len(candidates),"duplicate candidates")
    return candidates


def losses(model,tok,r):
    candidates=alternatives(r)
    if not candidates:
        return {}
    nll={}
    lengths=set()
    for k,text in candidates.items():
        n,value=reference_loss(model,tok,r["messages"][0]["content"],text)
        lengths.add(n)
        require(math.isfinite(value) and value>=0,"invalid loss")
        nll[k]=value
    require(len(lengths)==1,"unequal completion lengths")
    return nll


def run(folder):
    files=verify_manifest(folder/"inputs.sha256")
    cases=folder/"cases/pilot.jsonl"
    rows=read_rows(cases)
    tok=Tokenizer.from_file(str(TOKENIZER))
    check(rows,tok)
    require(all(not (folder/f"{arm}{suffix}").exists() for arm in BASELINES for suffix in (".jsonl",".json")),
            "existing pilot outputs")
    for arm in BASELINES:
        path,pin=weights(arm)
        require(files[path]==pin,"mismatched checkpoint")
        start=time.monotonic()
        print(datetime.now().astimezone().isoformat(timespec="seconds"),"start",arm,flush=True)
        model,cfg,step=load_model(path,"cpu")
        require(cfg.block_size==1024 and cfg.vocab_size==32000 and step==3815,"unexpected model")
        model.eval().cuda()
        require(next(model.parameters()).dtype==torch.float32,"expected native fp32")
        answers=infer(model,tok,rows,"cuda")
        result=[]
        for r,a in zip(rows,answers,strict=True):
            require(all(a[k]==v for k,v in r.items()),"case order changed")
            result.append(dict(case_id=r["case_id"],answer=a["answer"],stop=a["stop"],
                               prompt_tokens=a["prompt_tokens"],answer_tokens=a["answer_tokens"],
                               marks=score(r,a["answer"],a["stop"]),nll=losses(model,tok,r)))
        dest=folder/(arm+".jsonl")
        save_rows(dest,result)
        meta=dict(arm=arm,checkpoint=str(path),sha256=pin,step=step,tokenizer=sha(TOKENIZER),
                  inputs=sha(folder/"inputs.sha256"),cases=sha(cases),outputs=sha(dest),
                  torch=str(torch.__version__),gpu=torch.cuda.get_device_name(),precision="fp32",
                  greedy=True,system=False,stop_ids=[0,2],limit=64,seconds=round(time.monotonic()-start,2))
        with (folder/f"{arm}.json").open("x") as f:
            json.dump(meta,f,indent=2)
            f.write("\n")
        print(arm,len(result),"ended",sum(r["marks"]["ended"] for r in result),
              "strict",sum(r["marks"]["strict"] for r in result),meta["seconds"],"s",flush=True)
        del model
    print(datetime.now().astimezone().isoformat(timespec="seconds"),"complete",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("op",choices=["freeze","run"])
    p.add_argument("--folder",type=Path,default=ROOT)
    args=p.parse_args()
    if args.op=="freeze":
        freeze(args.folder)
    else:
        with Path("out/v3-sampler/gpu.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
            run(args.folder)
