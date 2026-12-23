"""Reconstruct v2e conversation intervals with the pinned writer, without changing the old mix."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

REV = "3e0cd4245b56088da892777bc8e053c2b5843adf"
BASE = Path("data/sft-mix-v2e")
FLAGS = [
    "--listy-keep-den", "5", "--protect-math-short", "--en-refusal-keep-den", "2",
    "--en-helpful-upsample", "5", "--concise-repeat", "3", "--translate-upsample", "3",
    "--long-answer-keep-den", "2", "--format-repeat", "3", "--translate-ex-repeat", "6",
    "--math-upsample", "2", "--en-flu-no-upsample", "--skip-eval-leak-check",
]


def old(path):
    return subprocess.check_output(["git", "show", f"{REV}:{path}"])


def verify(root, sums):
    for line in sums.decode().splitlines():
        expected, name = line.split("  ", 1)
        with (root/name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError(f"v2e replay mismatch for {root/name}")


def replay(output):
    if output.exists():
        raise FileExistsError(output)
    expected = old("data/sft-mix-v2e/SHA256SUMS")
    verify(BASE, expected)
    with TemporaryDirectory() as temp:
        tmp = Path(temp)
        for name in ("build_sft", "build_sft_v2", "gen_sft_v2_extra"):
            (tmp/f"{name}.py").write_bytes(old(f"tools/{name}.py"))
        subprocess.run([sys.executable, "-IB", "gen_sft_v2_extra.py"], cwd=tmp, check=True)
        extras = tmp/"data/sft-extra-v2"
        verify(extras, old("data/sft-extra-v2/SHA256SUMS"))
        sys.path.insert(0, str(tmp))
        import build_sft_v2 as builder

        # This entry point runs in its own interpreter. Delegate all packing to the
        # pinned class, recording the position immediately after the original append.
        if Path(builder.__file__).parent != tmp or Path(sys.modules["build_sft"].__file__).parent != tmp:
            raise RuntimeError("historical modules were not isolated")
        rebuilt = tmp/"mix"
        index = tmp/"intervals.csv"
        with index.open("x", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(("block","start","stop"))

            class IndexedWriter(builder.BlockWriter):
                def add_conversation(self, ids, mask):
                    super().add_conversation(ids, mask)
                    end = len(self.cur_t)
                    writer.writerow((self.blocks,end-len(ids),end))

            builder.BlockWriter = IndexedWriter
            sys.argv = ["build_sft_v2.py", "--extra-dir", str(extras), "--out-dir", str(rebuilt), *FLAGS]
            builder.main()
        verify(rebuilt, expected)
        with index.open() as f:
            count = sum(1 for _ in f)-1
        if count != json.loads((BASE/"meta.json").read_text())["train"]["conversations"]:
            raise ValueError("conversation count mismatch")
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as f:
            f.write(index.read_bytes())
        print(REV, count, "intervals; original and replayed train/val inputs and labels match")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    replay(p.parse_args().output)
