"""download_manifest.py — 按 manifest 下载语料切片并逐文件核验 sha256。

用法：
  .venv-pre/bin/python -I tools/download_manifest.py \
      --manifest data/manifests/zhenlm-140m-30b.json

- 每个 source 调一次 `hf download`（断点续传），文件按 repo 内路径落在 local_dir。
- 下载后逐文件核验 size + LFS sha256（manifest 里记录的是 HF LFS oid）。
- 收据写到 data/manifests/<name>.receipt.json（含每文件 sha256/状态/时间）。
- 若把输出接 `tee`，请开 `set -o pipefail`：否则管道退出码取 tee 的 0，
  失败会被掩盖（2026-12-11 实际踩到）。验收以 receipt 的 status 为准。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path


def sha256_file(path: Path, chunk: int = 64 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--endpoint", default="https://huggingface.co",
                    help="HF endpoint（国内可换 https://hf-mirror.com）")
    ap.add_argument("--max-workers", default="8")
    ap.add_argument("--skip-verify", action="store_true", help="只下载，不逐文件核 sha256")
    args = ap.parse_args()

    manifest_path = Path(args.manifest)
    man = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = Path(args.root)
    env = dict(os.environ, HF_ENDPOINT=args.endpoint, HF_HUB_DISABLE_TELEMETRY="1")

    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    receipt: dict = {
        "manifest": str(manifest_path),
        "name": man["name"],
        "started_utc": started,
        "endpoint": args.endpoint,
        "sources": [],
        "status": "running",
    }
    print(f"[manifest] {man['name']}: {man['expected']['files']} files, "
          f"{man['expected']['size_gb']} GB, est {man['expected']['est_tokens_b']}B tokens", flush=True)

    for s in man["sources"]:
        local_dir = root / s["local_dir"]
        local_dir.mkdir(parents=True, exist_ok=True)
        print(f"\n[source] {s['id']} @ {s['revision'][:12]} → {local_dir}", flush=True)

        missing = []
        for f in s["files"]:
            p = local_dir / f["path"]
            if not p.exists() or p.stat().st_size != f["size"]:
                missing.append(f["path"])
        print(f"[source] {len(s['files'])} files, {len(missing)} to fetch", flush=True)
        if missing:
            cmd = [
                "hf", "download", s["repo"],
                "--repo-type", s["repo_type"],
                "--revision", s["revision"],
                "--local-dir", str(local_dir),
                "--max-workers", args.max_workers,
                *missing,
            ]
            print("[cmd]", " ".join(cmd[:8]), f"... (+{len(missing)} files)", flush=True)
            code = subprocess.run(cmd, env=env).returncode
            if code != 0:
                receipt["sources"].append({"id": s["id"], "status": f"hf-exit-{code}"})
                receipt["status"] = "failed"
                (manifest_path.with_suffix(".receipt.json")).write_text(
                    json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
                return code

        files_out = []
        ok = True
        for f in s["files"]:
            p = local_dir / f["path"]
            rec = {"path": f["path"], "size": f["size"], "expected_sha256": f.get("sha256")}
            if not p.exists():
                rec.update(status="missing", ok=False)
                ok = False
            elif p.stat().st_size != f["size"]:
                rec.update(status="size-mismatch", actual_size=p.stat().st_size, ok=False)
                ok = False
            elif args.skip_verify or not f.get("sha256"):
                rec.update(status="size-ok", ok=True)
            else:
                got = sha256_file(p)
                rec.update(actual_sha256=got, status="sha-ok" if got == f["sha256"] else "sha-mismatch",
                           ok=got == f["sha256"])
                ok = ok and got == f["sha256"]
            if not rec["ok"]:
                print(f"[FAIL] {p}", flush=True)
            files_out.append(rec)
        receipt["sources"].append({"id": s["id"], "revision": s["revision"],
                                   "files": files_out, "ok": ok})
        if not ok:
            receipt["status"] = "failed"
            (manifest_path.with_suffix(".receipt.json")).write_text(
                json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[FAIL] {s['id']} 校验失败", flush=True)
            return 1
        print(f"[ok] {s['id']} {len(s['files'])} files verified", flush=True)

    receipt["status"] = "ok"
    receipt["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    receipt_path = manifest_path.with_suffix(".receipt.json")
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[done] receipt → {receipt_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())