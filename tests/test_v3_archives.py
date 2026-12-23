"""Verify the December v3 evidence from a clean checkout without model assets."""
from hashlib import file_digest
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
INDEX = REPORTS / "2026-12-23-v3-manifests.sha256"
PROTOCOLS = {
    "v3-sampler-20261221-s42": "2026-12-21-v3-sampler.md",
    "v3-short-20261221-p1": "2026-12-21-v3-s2-protocol.md",
    "v3-replication-20261221-r1": "2026-12-21-v3-replication.frozen.txt",
}


def check(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"archive digest mismatch for {path}")


def verify(manifest, base):
    paths = set()
    for line in manifest.read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        path = (base / name).resolve()
        # The sampler start manifest also covers its sibling report, log and CSV.
        if not path.is_relative_to(REPORTS) or path in paths:
            raise ValueError(f"invalid or repeated entry in {manifest}: {name}")
        check(path, expected)
        paths.add(path)
    if not paths:
        raise ValueError(f"empty inventory: {manifest}")
    return paths


def main():
    manifests = verify(INDEX, ROOT)
    if len(manifests) != 30:
        raise ValueError("incomplete December 23 inventory")
    files = set()
    entries = 0
    for manifest in sorted(manifests):
        paths = verify(manifest, manifest.parent)
        files.update(paths)
        entries += len(paths)
    for batch, name in PROTOCOLS.items():
        pins = (REPORTS / batch / "code-hashes.txt").read_text().splitlines()
        expected, = [h for h, f in (line.split("  ", 1) for line in pins)
                     if f == name.replace(".frozen.txt", ".md")]
        check(ROOT / "specs" / name, expected)

    t4 = REPORTS / "v3-audit-20261223-t4"
    decision = subprocess.check_output([sys.executable, "-IB", t4 / "check.py"], cwd=ROOT)
    if decision != (t4 / "decision.json").read_bytes():
        raise ValueError("T4 decision changed")
    print(f"OK {len(manifests)} inventories, {entries} entries, {len(files)} distinct files, "
          f"{len(PROTOCOLS)} frozen protocols and T4 decision")


if __name__ == "__main__":
    main()
