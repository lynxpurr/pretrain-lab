"""Check the v1.1.0 release and the exact inventory of its checksum files."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re

NAME = "ZhenLM-140M-SFT-v2e-30b"
HF = Path("out/hf-release-v2e-30b")
GGUF = Path("out/hf-gguf-release-v2e-30b")
WEIGHTS = {"model.safetensors", "last.pt"}
HF_FILES = WEIGHTS | {"config.json", "tokenizer.json", "tokenizer_config.json",
                      "special_tokens_map.json", "generation_config.json"}
QUANTS = {"q8": ("Q8_0", 7, "Q8_0"), "f16": ("f16", 1, "F16")}
GGUF_FILES = {f"{NAME}-{suffix}.gguf" for suffix, _, _ in QUANTS.values()}
CURRENT = {HF / f for f in WEIGHTS} | {GGUF / f for f in GGUF_FILES}
LEGACY = {Path("out/hf-sft-v2e") / f for f in WEIGHTS | {"config.json"}} | {
    Path(f"out/gguf/ZhenLM-140M-SFT-v2e-{q}.gguf") for q in ("Q8_0", "f16")}


def read_manifest(path: Path, expected: set[Path]) -> dict[Path, str]:
    """Fail on malformed, duplicate, missing or unexpected entries before reading binaries."""
    entries = {}
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([0-9a-f]{64})  (\S+)", line)
        if not match:
            raise ValueError(f"{path}:{i}: malformed SHA256 entry")
        name = Path(match[2])
        if str(name) != match[2] or name in entries:
            raise ValueError(f"{path}:{i}: noncanonical or duplicate path {name}")
        entries[name] = match[1]
    if entries.keys() != expected:
        raise ValueError(f"{path}: missing {expected - entries.keys()}, unexpected {entries.keys() - expected}")
    return entries


def check_hash(path: Path, expected: str) -> None:
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"{path}: SHA256 mismatch, got {actual}")
    print(f"[verify] OK {path}")


def check_files(pins: dict[Path, str], hf: Path, gguf: Path) -> None:
    for directory, canonical, files in ((hf, HF, HF_FILES), (gguf, GGUF, GGUF_FILES)):
        entries = read_manifest(directory / "SHA256SUMS", {Path(f) for f in files})
        for file, digest in entries.items():
            if canonical / file in pins and digest != pins[canonical / file]:
                raise ValueError(f"{file}: release and per-repo digests differ")
            check_hash(directory / file, digest)
    for tag, (suffix, _, _) in QUANTS.items():
        modelfile = gguf / f"Modelfile-{NAME}-{tag}"
        sources = [line for line in modelfile.read_text().splitlines() if line.startswith("FROM ")]
        if sources != [f"FROM ./{NAME}-{suffix}.gguf"]:
            raise ValueError(f"{modelfile}: incorrect GGUF reference")


def check_staging(pins: dict[Path, str]) -> None:
    from gguf import GGUFReader

    for directory in (HF, GGUF):
        for file in ("README.md", "LICENSE", "NOTICE"):
            if not (directory / file).is_file():
                raise ValueError(f"missing {directory / file}")
    for file in ("DATA_LICENSE.md", "LICENSE-CC-BY-4.0.txt"):
        if not (HF / file).is_file():
            raise ValueError(f"missing {HF / file}")
    if (HF / "README.md").read_bytes() != Path("MODEL_CARD.en.md").read_bytes():
        raise ValueError(f"{HF}/README.md differs from MODEL_CARD.en.md")
    for suffix, file_type, quant in QUANTS.values():
        name = f"{NAME}-{suffix}.gguf"
        check_hash(Path("out/gguf") / name, pins[GGUF / name])
        reader = GGUFReader(str(GGUF / name))
        types = Counter(t.tensor_type.name for t in reader.tensors)
        if (reader.fields["general.file_type"].contents() != file_type
                or types != {quant: 114, "F32": 33}):
            raise ValueError(f"{name}: unexpected GGUF type or tensor distribution {types}")
        print(f"[verify] OK {name} file_type={file_type}, tensors={len(reader.tensors)}")


def check_hf() -> None:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(HF, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(HF, dtype=torch.float16, local_files_only=True).eval()
    params = sum(p.numel() for p in model.parameters())
    if params != 137_847_552 or not tok.chat_template:
        raise ValueError(f"unexpected HF export: params={params}, chat_template={bool(tok.chat_template)}")
    messages = [{"role": "user", "content": "请用一句话介绍杭州。"}]
    inputs = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt")
    with torch.inference_mode():
        out = model.generate(**inputs, max_new_tokens=8, do_sample=False)
    sample = tok.decode(out[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    if not sample.strip():
        raise ValueError("empty HF generation")
    print(f"[verify] OK HF params={params}, sample={sample!r}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--manifest-only", action="store_true", help="validate the tracked inventory only")
    modes.add_argument("--downloaded", action="store_true", help="verify models/ downloads using stdlib only")
    modes.add_argument("--skip-hf", action="store_true", help="omit the local Transformers smoke test")
    ap.add_argument("--include-legacy", action="store_true", help="also hash the five archived v1.0.0 files")
    args = ap.parse_args()
    if args.manifest_only and args.include_legacy:
        ap.error("--manifest-only excludes binary checks")
    pins = read_manifest(Path("RELEASE_SHA256SUMS"), CURRENT | LEGACY)
    print(f"[verify] OK release inventory ({len(pins)} entries)")
    if args.manifest_only:
        return
    if args.include_legacy:
        for path in sorted(LEGACY):
            check_hash(path, pins[path])
    if args.downloaded:
        check_files(pins, Path("models") / NAME, Path("models") / (NAME + "-GGUF"))
    else:
        check_files(pins, HF, GGUF)
        check_staging(pins)
        if not args.skip_hf:
            check_hf()
    print(f"[verify] {NAME} checks passed")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError) as error:
        raise SystemExit(f"[verify] ERROR: {error}") from error
