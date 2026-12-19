"""Check pins and simulate a download without network access or model files."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import verify_release as release

pins = release.read_manifest(ROOT / "RELEASE_SHA256SUMS", release.CURRENT | release.LEGACY)
q8 = release.GGUF / f"{release.NAME}-Q8_0.gguf"
assert pins[q8] == "ecc31bfc1e5ff22bc13fd623080e78b0c5a4c5ca08f1b777849bb54d6956f971"
assert "version: 1.1.0" in (ROOT / "CITATION.cff").read_text().splitlines()
assert "# ZhenLM 140M — SFT v2e-30b" in (ROOT / "MODEL_CARD.en.md").read_text().splitlines()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    manifest = root / "RELEASE_SHA256SUMS"
    entry = f"{pins[q8]}  {q8}\n"
    for bad in ("", "0" + entry, entry[1:], entry * 2, entry + "oops\n", entry.replace("Q8_0", "Q4")):
        manifest.write_text(bad)
        try:
            release.read_manifest(manifest, {q8})
        except ValueError:
            continue
        raise AssertionError(f"accepted bad manifest: {bad!r}")

    for directory, names, suffix in [(release.HF, release.HF_FILES, ""),
                                      (release.GGUF, release.GGUF_FILES, "-GGUF")]:
        repo = root / (release.NAME + suffix)
        repo.mkdir()
        lines = []
        for name in sorted(names):
            (repo / name).write_text(name)
            digest = hashlib.sha256(name.encode()).hexdigest()
            lines.append(f"{digest}  {name}\n")
            if directory / name in pins:
                pins[directory / name] = digest
        (repo / "SHA256SUMS").write_text("".join(lines))
    for tag, (suffix, _, _) in release.QUANTS.items():
        (repo / f"Modelfile-{release.NAME}-{tag}").write_text(f"FROM ./{release.NAME}-{suffix}.gguf\n")
    manifest.write_text("".join(f"{digest}  {name}\n" for name, digest in pins.items()))
    (root / "scripts").mkdir()
    (root / "tools").mkdir()
    for name in ("scripts/download_model.sh", "scripts/verify_release.sh", "tools/verify_release.py"):
        shutil.copy2(ROOT / name, root / name)
    cli = root / "hf"
    cli.write_text('#!/bin/bash\nset -eu\n[[ "$1" == download && "$3" == --local-dir ]]\n'
                   'mkdir -p "$4"\ncp -r "${2##*/}/." "$4/"\n')
    cli.chmod(0o700)
    env = dict(os.environ, HF_CLI=str(cli), HF_REPO="", HF_GGUF_REPO="")
    subprocess.run(["bash", "scripts/download_model.sh"], cwd=root, check=True, env=env,
                   stdout=subprocess.DEVNULL)
    downloaded = root / "models" / repo.name
    (downloaded / q8.name).write_text("damaged")
    result = subprocess.run(["bash", "scripts/verify_release.sh", "--downloaded"], cwd=root,
                            capture_output=True, text=True)
    assert result.returncode != 0 and "SHA256 mismatch" in result.stderr, result
print("OK v1.1.0 inventory, invalid pins, mock downloads and corrupt Q8 rejection")
