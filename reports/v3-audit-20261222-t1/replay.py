"""Recreate the T1–T3 CPU tables with the original local data. No model is loaded."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys

root = Path(__file__).resolve().parent
env = dict(os.environ, CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="2")
for file in ("inputs.sha256","code.sha256"):
    subprocess.run(["sha256sum","--strict","--quiet","-c",root/file],check=True)
with TemporaryDirectory(prefix="zhenlm-audit-") as tmp:
    for script in ("sft_supervision","sft_exposure","sft_trace"):
        subprocess.run([sys.executable,"-IB",f"tools/{script}.py",tmp],env=env,check=True)
    files = root/"summary"
    rebuilt = Path(tmp)/"summary"
    if {p.name for p in files.iterdir()} != {p.name for p in rebuilt.iterdir()}:
        raise ValueError("mismatched table list")
    for path in sorted(files.iterdir()):
        if path.read_bytes() != (rebuilt/path.name).read_bytes():
            raise ValueError(f"replay mismatch: {path.name}")
        print("verified",path.name)
print("All training boundary and exposure tables match.")
