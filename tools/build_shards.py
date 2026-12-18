"""build_shards.py — 语料清洗/去重 → tokenize → 配比混编 → uint16 memmap 分片

两种模式（互斥）：
  1) 旧默认（兼容 2026-11-18 的 3B 复现，输出 meta 形状不变）：
       --zh-src data/raw/minimind_dataset/pretrain_t2t.jsonl
       --en-dir data/raw/fineweb-edu/sample/10BT
       en:zh = 6:4
  2) manifest（新，多来源加权）：
       --manifest data/manifests/zhenlm-140m-30b.json
       manifest 里每个 source 带 lang / weight / format / files；
       支持 parquet / jsonl，多文件或目录/glob；val 按 source 权重分配。

输出：
  <out-dir>/shard-000.bin …（--shard-gb 控制单片大小，uint16，值域 < vocab）
  <out-dir>/val.bin（文档级哈希留出，与 train 不共享文档）
  <out-dir>/meta.json · SHA256SUMS · 可选 smoke 切片

流水线：
  1. 清洗轻量版：CRLF→LF、strip、长度过滤（默认 100 ≤ chars ≤ 50,000）
  2. 精确哈希去重：blake2b-64(规范化全文)，所有来源共享集合
  3. val 划分：hash % val_mod == 0 的文档进 val，按 source 权重分配预算
  4. 混配：按 source 权重做累计缺口调度（文档粒度近似，最终截断到预算）
  5. 每文档尾接 EOS（<|endoftext|>=0）；训练端按 1024 固定窗口切
  6. 值域断言前置数据侧：每次 flush 检查 max id < vocab_size

用法（仓库根目录，建议 tmux）：
  .venv-pre/bin/python -I tools/build_shards.py --manifest data/manifests/zhenlm-140m-30b.json \
      --out-dir data/shards-zhenlm-140m-30b \
      --report-csv reports/2026-12-10-data-v2-build-30b.csv
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer


# ---------------------------------------------------------------- 来源描述

@dataclass
class Source:
    id: str
    lang: str
    weight: float
    format: str
    paths: list[str]
    text_field: str = "text"
    meta: dict = field(default_factory=dict)


def resolve_files(pattern: str, fmt: str) -> list[Path]:
    """目录 → 按格式取文件；glob → 展开；单文件 → 原样。"""
    p = Path(pattern)
    if p.is_dir():
        ext = "parquet" if fmt == "parquet" else "jsonl"
        files = sorted(p.glob(f"*.{ext}"))
        if not files:
            raise FileNotFoundError(f"{pattern} 下没有 *.{ext}")
        return files
    if any(ch in pattern for ch in "*?["):
        files = sorted(Path(x) for x in glob.glob(pattern))
        if not files:
            raise FileNotFoundError(f"glob 无匹配：{pattern}")
        return files
    if not p.exists():
        raise FileNotFoundError(pattern)
    return [p]


def iter_parquet(files: list[Path], text_field: str):
    import pyarrow.parquet as pq

    for p in files:
        pf = pq.ParquetFile(p)
        names = pf.schema_arrow.names
        if text_field not in names:
            raise KeyError(f"{p} 缺列 {text_field!r}（有 {names}）")
        for i in range(pf.metadata.num_row_groups):
            col = pf.read_row_group(i, columns=[text_field]).column(0)
            for text in col.to_pylist():
                if text:
                    yield str(text)


def iter_jsonl(files: list[Path], text_field: str):
    for p in files:
        with p.open(encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    doc = json.loads(line)
                except json.JSONDecodeError:
                    continue
                text = doc.get(text_field, "") if isinstance(doc, dict) else ""
                if text:
                    yield str(text)


def iter_source(src: Source):
    files = [Path(x) for p in src.paths for x in resolve_files(p, src.format)]
    if src.format == "parquet":
        yield from iter_parquet(files, src.text_field)
    elif src.format == "jsonl":
        yield from iter_jsonl(files, src.text_field)
    else:
        raise ValueError(f"未知格式 {src.format!r}（支持 parquet / jsonl）")


# ---------------------------------------------------------------- 清洗/去重/划分

class DocFilter:
    """规范化 + 长度过滤 + 精确去重 + 哈希 val 划分（所有来源共享去重集合）。"""

    def __init__(self, val_mod: int, val_targets: dict[str, int],
                 source_lang: dict[str, str], min_chars: int, max_chars: int):
        self.val_mod = val_mod
        self.val_targets = val_targets
        self.source_lang = source_lang
        self.min_chars = min_chars
        self.max_chars = max_chars
        self.seen: set[int] = set()
        self.val_counts = {sid: 0 for sid in source_lang}
        self.stats = {
            sid: {"read": 0, "short": 0, "long": 0, "dup": 0,
                  "val_kept": 0, "val_dropped": 0, "train_docs": 0}
            for sid in source_lang
        }

    def feed(self, text: str, sid: str):
        """返回 (kind, text, nchars, nbytes)；丢弃返回 None。"""
        st = self.stats[sid]
        st["read"] += 1
        text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
        nchars = len(text)
        if nchars < self.min_chars:
            st["short"] += 1
            return None
        if nchars > self.max_chars:
            st["long"] += 1
            return None
        raw = text.encode("utf-8")
        h = int.from_bytes(hashlib.blake2b(raw, digest_size=8).digest(), "little")
        if h in self.seen:
            st["dup"] += 1
            return None
        self.seen.add(h)
        if h % self.val_mod == 0:
            if self.val_counts[sid] >= self.val_targets[sid]:
                st["val_dropped"] += 1
                return None
            st["val_kept"] += 1
            return ("val", text, nchars, len(raw))
        st["train_docs"] += 1
        return ("train", text, nchars, len(raw))


# ---------------------------------------------------------------- 编码流

def encoded_stream(sid: str, raw_iter, flt: DocFilter, tok: Tokenizer,
                   eos_id: int, vocab_size: int, batch_bytes: int = 4_000_000):
    """批式编码（batch_bytes 聚合后一次 encode_batch，兼顾吞吐与文档级混配）。"""
    pending: list[tuple[str, str, int, int]] = []
    pending_bytes = 0

    def encode_pending():
        encs = tok.encode_batch([t for _, t, _, _ in pending], add_special_tokens=False)
        for (kind, text, nchars, nbytes), enc in zip(pending, encs):
            ids = np.empty(len(enc.ids) + 1, dtype=np.uint16)
            ids[:-1] = enc.ids
            ids[-1] = eos_id  # 文档边界
            assert int(ids.max()) < vocab_size, f"编码越界 id {int(ids.max())} ≥ vocab {vocab_size}"
            yield kind, ids, nchars, nbytes

    for text in raw_iter:
        got = flt.feed(text, sid)
        if got is None:
            continue
        pending.append(got)
        pending_bytes += got[3]
        if pending_bytes >= batch_bytes:
            yield from encode_pending()
            pending, pending_bytes = [], 0
    if pending:
        yield from encode_pending()


# ---------------------------------------------------------------- 落盘

class TokenSink:
    """缓冲写 uint16；shard_tokens=None → 单文件，否则按片滚动并逐片记 SHA256。"""

    def __init__(self, out_dir: Path, prefix: str, vocab_size: int, shard_tokens: int | None):
        self.out_dir = out_dir
        self.prefix = prefix
        self.vocab_size = vocab_size
        self.shard_tokens = shard_tokens
        self.buf: list[np.ndarray] = []
        self.buf_tokens = 0
        self.total = 0
        self.cur = 0
        self.f = None
        self.h = None
        self.cur_name = ""
        self.files: list[dict] = []
        self.flush_threshold = 8_000_000

    def add(self, ids: np.ndarray) -> None:
        if len(ids) == 0:
            return
        self.buf.append(ids)
        self.buf_tokens += len(ids)
        if self.buf_tokens >= self.flush_threshold:
            self._flush()

    def _open_next(self) -> None:
        idx = len(self.files)
        self.cur_name = (f"{self.prefix}.bin" if self.shard_tokens is None
                         else f"{self.prefix}-{idx:03d}.bin")
        self.f = (self.out_dir / self.cur_name).open("wb")
        self.h = hashlib.sha256()
        self.cur = 0

    def _close_cur(self) -> None:
        assert self.f is not None and self.h is not None
        self.f.close()
        self.files.append({"name": self.cur_name, "tokens": self.cur, "sha256": self.h.hexdigest()})
        self.f = self.h = None

    def _flush(self) -> None:
        if not self.buf:
            return
        arr = np.concatenate(self.buf)
        self.buf, self.buf_tokens = [], 0
        assert int(arr.max()) < self.vocab_size, f"分片越界 id {int(arr.max())} ≥ vocab {self.vocab_size}"
        pos = 0
        while pos < len(arr):
            if self.f is None:
                self._open_next()
            space = (self.shard_tokens - self.cur) if self.shard_tokens is not None else len(arr) - pos
            take = arr[pos:pos + space]
            raw = np.ascontiguousarray(take, dtype=np.uint16).tobytes()
            self.f.write(raw)
            self.h.update(raw)
            self.cur += len(take)
            self.total += len(take)
            pos += len(take)
            if self.shard_tokens is not None and self.cur >= self.shard_tokens:
                self._close_cur()

    def close(self) -> None:
        self._flush()
        if self.f is not None:
            self._close_cur()


# ---------------------------------------------------------------- 主流程

def load_manifest(path: str) -> tuple[dict, list[Source]]:
    man = json.loads(Path(path).read_text(encoding="utf-8"))
    sources: list[Source] = []
    for s in man["sources"]:
        out_paths = [str(Path(s["local_dir"]) / f["path"]) for f in s["files"]]
        sources.append(Source(
            id=s["id"], lang=s["lang"], weight=float(s["weight"]),
            format=s["format"], paths=out_paths,
            text_field=s.get("text_field", "text"),
            meta={"repo": s.get("repo"), "revision": s.get("revision"),
                  "est_tokens": s.get("est_tokens"), "size_bytes": s.get("size_bytes")},
        ))
    total_w = sum(s.weight for s in sources)
    for s in sources:
        s.weight /= total_w
    return man, sources


def resolve_setting(cli_value, manifest_value, fallback):
    if cli_value is not None:
        return cli_value
    if manifest_value is not None:
        return manifest_value
    return fallback


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", default="data/tokenizer-32k/tokenizer.json")
    ap.add_argument("--manifest", default="", help="manifest JSON；设置后进入多来源模式")
    # 旧模式（manifest 为空时生效）
    ap.add_argument("--zh-src", default="data/raw/minimind_dataset/pretrain_t2t.jsonl")
    ap.add_argument("--en-dir", default="data/raw/fineweb-edu/sample/10BT")
    ap.add_argument("--en-ratio", type=float, default=0.6, help="旧模式 en 占比（6:4）")
    # 公共/可覆盖
    ap.add_argument("--out-dir", default="data/shards")
    ap.add_argument("--target-tokens", type=int, default=None)
    ap.add_argument("--shard-gb", type=float, default=None)
    ap.add_argument("--val-tokens", type=int, default=None)
    ap.add_argument("--val-mod", type=int, default=None)
    ap.add_argument("--min-chars", type=int, default=None)
    ap.add_argument("--max-chars", type=int, default=None)
    ap.add_argument("--smoke-tokens", type=int, default=50_000_000,
                    help="冒烟 train 切片；0=不生成")
    ap.add_argument("--smoke-val-tokens", type=int, default=2_000_000)
    ap.add_argument("--smoke-dir", default="")
    ap.add_argument("--report-csv", default="reports/2026-11-18-day2-shards.csv")
    ap.add_argument("--overwrite", action="store_true", help="manifest 模式下允许覆盖已有分片")
    args = ap.parse_args()

    manifest = None
    if args.manifest:
        manifest, sources = load_manifest(args.manifest)
    else:
        assert 0.0 < args.en_ratio < 1.0
        sources = [
            Source("en", "en", args.en_ratio, "parquet", [args.en_dir]),
            Source("zh", "zh", 1.0 - args.en_ratio, "jsonl", [args.zh_src]),
        ]
        total_w = sum(s.weight for s in sources)
        for s in sources:
            s.weight /= total_w

    target_tokens = int(resolve_setting(args.target_tokens,
                                        (manifest or {}).get("target_tokens"), 3_000_000_000))
    shard_gb = float(resolve_setting(args.shard_gb, (manifest or {}).get("shard_gb"), 1.0))
    val_tokens = int(resolve_setting(args.val_tokens, (manifest or {}).get("val_tokens"), 4_000_000))
    val_mod = int(resolve_setting(args.val_mod, (manifest or {}).get("val_mod"), 500))
    min_chars = int(resolve_setting(args.min_chars, (manifest or {}).get("min_chars"), 100))
    max_chars = int(resolve_setting(args.max_chars, (manifest or {}).get("max_chars"), 50_000))

    out = Path(args.out_dir)
    if args.manifest and out.exists() and not args.overwrite:
        existing = list(out.glob("shard-*.bin")) + list(out.glob("val.bin"))
        if existing:
            raise SystemExit(f"[abort] {out} 已有 {len(existing)} 个分片；加 --overwrite 才覆盖")
    out.mkdir(parents=True, exist_ok=True)
    tok = Tokenizer.from_file(args.tokenizer)
    vocab_size = tok.get_vocab_size()
    assert vocab_size <= 65535, f"uint16 装不下 vocab {vocab_size}"
    eos_id = tok.token_to_id("<|endoftext|>")
    assert eos_id is not None and eos_id >= 0, "tokenizer 缺 <|endoftext|> 特殊 token"
    shard_tokens = int(shard_gb * (1024 ** 3) / 2)

    source_lang = {s.id: s.lang for s in sources}
    val_targets: dict[str, int] = {}
    allocated = 0
    for s in sources[:-1]:
        n = round(val_tokens * s.weight)
        val_targets[s.id] = n
        allocated += n
    val_targets[sources[-1].id] = val_tokens - allocated

    flt = DocFilter(val_mod, val_targets, source_lang, min_chars, max_chars)

    langs = sorted({s.lang for s in sources})
    lang_ratio_target = {lang: sum(s.weight for s in sources if s.lang == lang) for lang in langs}
    print(f"[cfg] vocab={vocab_size} eos={eos_id} target={target_tokens:,} tokens "
          f"shard={shard_gb}GB val={val_tokens:,} sources={len(sources)} "
          f"langs={{{', '.join(f'{l}:{r:.3f}' for l, r in lang_ratio_target.items())}}}", flush=True)
    for s in sources:
        print(f"[src] {s.id}: lang={s.lang} weight={s.weight:.4f} format={s.format} "
              f"paths={len(s.paths)} route={s.paths[0]}{' …' if len(s.paths) > 1 else ''}", flush=True)

    train_sink = TokenSink(out, "shard", vocab_size, shard_tokens)
    val_sink = TokenSink(out, "val", vocab_size, None)

    streams = {
        s.id: iter(encoded_stream(s.id, iter_source(s), flt, tok, eos_id, vocab_size))
        for s in sources
    }
    exhausted = {s.id: False for s in sources}
    weights = {s.id: s.weight for s in sources}
    counts = {s.id: 0 for s in sources}
    char_counts = {s.id: 0 for s in sources}
    val_counts = {s.id: 0 for s in sources}
    val_docs = {s.id: 0 for s in sources}
    total = 0
    t0 = time.time()
    last_log = t0

    def log_progress(force: bool = False) -> None:
        nonlocal last_log
        now = time.time()
        if not force and now - last_log < 20:
            return
        elapsed = now - t0
        rate = total / elapsed if elapsed > 0 else 0
        eta = (target_tokens - total) / rate / 60 if rate > 0 else 0
        parts = " ".join(f"{sid} {counts[sid]/1e9:.3f}B" for sid in counts)
        dup_rate = {sid: flt.stats[sid]["dup"] / max(1, flt.stats[sid]["read"]) for sid in counts}
        print(f"[build] {total/1e9:.3f}B/{target_tokens/1e9:.2f}B ({100*total/target_tokens:.1f}%) "
              f"| {parts} "
              f"| val {(sum(val_counts.values()))/1e6:.2f}M "
              f"| dup {' '.join(f'{sid} {r:.2%}' for sid, r in dup_rate.items())} "
              f"| {rate/1e3:.0f}k tok/s | ETA {eta:.1f} min", flush=True)
        last_log = now

    def pick_source():
        best, best_deficit = None, None
        for s in sources:
            if exhausted[s.id]:
                continue
            deficit = weights[s.id] * (total + 1) - counts[s.id]
            if best is None or deficit > best_deficit:
                best, best_deficit = s.id, deficit
        return best

    while total < target_tokens:
        sid = pick_source()
        if sid is None:
            print("[warn] 所有来源耗尽，提前结束（未达 target）", flush=True)
            break
        try:
            while True:
                kind, ids, nchars, nbytes = next(streams[sid])
                if kind == "train":
                    break
                room = val_targets[sid] - val_counts[sid]
                if room > 0:
                    take = min(len(ids), room)
                    val_sink.add(ids[:take])
                    val_counts[sid] += take
                    val_docs[sid] += 1
                log_progress()
        except StopIteration:
            exhausted[sid] = True
            print(f"[warn] 来源 {sid} 耗尽 @ {counts[sid]:,} train tokens", flush=True)
            continue

        take = min(len(ids), target_tokens - total)
        train_sink.add(ids[:take])
        counts[sid] += take
        char_counts[sid] += nchars
        total += take
        log_progress()

    train_sink.close()
    val_sink.close()
    elapsed = time.time() - t0
    log_progress(force=True)

    # ---- 冒烟切片（默认只取第 0 片头部；manifest 模式换独立目录） ----
    smoke = None
    smoke_dir = args.smoke_dir or (f"data/bpe-smoke-{manifest['name']}" if manifest else "data/bpe-smoke")
    if args.smoke_tokens > 0 and train_sink.files:
        smoke_path = Path(smoke_dir)
        smoke_path.mkdir(parents=True, exist_ok=True)
        n_train = min(args.smoke_tokens, train_sink.files[0]["tokens"])
        n_val = min(args.smoke_val_tokens, val_sink.total)
        shard0 = np.memmap(out / train_sink.files[0]["name"], dtype=np.uint16, mode="r")
        val_all = np.memmap(out / "val.bin", dtype=np.uint16, mode="r")
        (smoke_path / "train.bin").write_bytes(np.ascontiguousarray(shard0[:n_train]).tobytes())
        (smoke_path / "val.bin").write_bytes(np.ascontiguousarray(val_all[:n_val]).tobytes())
        (smoke_path / "meta.json").write_text(json.dumps({
            "vocab_size": vocab_size,
            "tokenizer": args.tokenizer,
            "note": "BPE 冒烟切片；stats.train_chars/val_chars 实为 token 数（兼容 train_char20m 日志）",
            "stats": {
                "train_chars": int(n_train), "val_chars": int(n_val),
                "train_bin_mb": round(n_train * 2 / 2**20, 1),
                "val_bin_mb": round(n_val * 2 / 2**20, 1),
            },
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        smoke = {"dir": str(smoke_path), "train_tokens": int(n_train), "val_tokens": int(n_val)}
        print(f"[smoke] 切片 {smoke_path}: train {n_train:,} tok / val {n_val:,} tok", flush=True)

    # ---- 聚合统计 ----
    tokenizer_sha = hashlib.sha256(Path(args.tokenizer).read_bytes()).hexdigest()
    lang_counts = {lang: sum(counts[sid] for sid in counts if source_lang[sid] == lang) for lang in langs}
    lang_chars = {lang: sum(char_counts[sid] for sid in char_counts if source_lang[sid] == lang) for lang in langs}
    lang_stats = {}
    for lang in langs:
        read = sum(flt.stats[sid]["read"] for sid in flt.stats if source_lang[sid] == lang)
        dup = sum(flt.stats[sid]["dup"] for sid in flt.stats if source_lang[sid] == lang)
        trains = sum(flt.stats[sid]["train_docs"] for sid in flt.stats if source_lang[sid] == lang)
        lang_stats[lang] = {
            "read": read, "dup": dup, "train_docs": trains,
            "train_tokens": lang_counts[lang], "train_chars": lang_chars[lang],
            "chars_per_token": round(lang_chars[lang] / lang_counts[lang], 3) if lang_counts[lang] else None,
            "dup_rate": round(dup / max(1, read), 5),
        }
    by_source = {}
    for s in sources:
        st = flt.stats[s.id]
        by_source[s.id] = {
            "lang": s.lang, "weight_target": round(weights[s.id], 6),
            "weight_actual": round(counts[s.id] / total, 6) if total else None,
            "read": st["read"], "short": st["short"], "long": st["long"], "dup": st["dup"],
            "train_docs": st["train_docs"], "train_tokens": counts[s.id],
            "train_chars": char_counts[s.id],
            "chars_per_token": round(char_counts[s.id] / counts[s.id], 3) if counts[s.id] else None,
            "val_tokens": val_counts[s.id], "val_docs": val_docs[s.id],
            **(dict(s.meta) if manifest else {}),
        }

    en_tokens = lang_counts.get("en", 0)
    zh_tokens = lang_counts.get("zh", 0)
    meta = {
        "vocab_size": vocab_size,
        "eos_id": eos_id,
        "tokenizer": {"path": args.tokenizer, "sha256": tokenizer_sha},
        "mix": {"en_ratio_target": round(lang_ratio_target.get("en", 1.0), 6),
                "en_tokens": en_tokens, "zh_tokens": zh_tokens,
                "total_tokens": total,
                "en_ratio_actual": round(en_tokens / total, 6) if total else None,
                "by_source": {sid: counts[sid] for sid in counts}},
        "sources": ({sid: {"format": next(s.format for s in sources if s.id == sid),
                           "lang": source_lang[sid],
                           "paths": next(s.paths for s in sources if s.id == sid), **s.meta}
                     for sid in source_lang} if manifest
                    else {s.id: s.paths[0] for s in sources}),
        "filters": {"min_chars": min_chars, "max_chars": max_chars,
                    "dedup": "blake2b-64 exact（跨来源共享集合）",
                    "val_split": f"hash % {val_mod} == 0，文档级"},
        "stats": lang_stats,
        "by_source": by_source,
        "val": {"name": "val.bin", "tokens": val_sink.total,
                "en_tokens": sum(val_counts[sid] for sid in val_counts if source_lang[sid] == "en"),
                "zh_tokens": sum(val_counts[sid] for sid in val_counts if source_lang[sid] == "zh"),
                "docs": {lang: sum(val_docs[sid] for sid in val_docs if source_lang[sid] == lang)
                         for lang in langs},
                "by_source": {sid: {"tokens": val_counts[sid], "docs": val_docs[sid]}
                              for sid in val_counts},
                "sha256": val_sink.files[0]["sha256"]},
        "shards": train_sink.files,
        "smoke": smoke,
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_s": round(elapsed, 1),
        "throughput_tokens_per_s": round(total / elapsed) if elapsed else None,
    }
    if manifest:
        meta["manifest"] = {"path": args.manifest, "name": manifest["name"],
                            "created": manifest.get("created"),
                            "revisions": {s.id: s.meta.get("revision") for s in sources}}
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [f"{f['sha256']}  {f['name']}" for f in train_sink.files]
    lines += [f"{val_sink.files[0]['sha256']}  {val_sink.files[0]['name']}"]
    (out / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")

    csv_path = Path(args.report_csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "kind", "tokens", "mb", "sha256"])
        for item in train_sink.files:
            w.writerow([item["name"], "train", item["tokens"],
                        round(item["tokens"] * 2 / 2**20, 1), item["sha256"]])
        item = val_sink.files[0]
        w.writerow([item["name"], "val", item["tokens"],
                    round(item["tokens"] * 2 / 2**20, 1), item["sha256"]])

    print("\n[result] 分片清单", flush=True)
    print(f"  {'name':<16} {'tokens':>14} {'MB':>8}  sha256", flush=True)
    for f in train_sink.files + val_sink.files:
        print(f"  {f['name']:<16} {f['tokens']:>14,} {f['tokens']*2/2**20:>8.1f}  {f['sha256'][:16]}…",
              flush=True)
    print(f"[result] 总计 {total:,} train tokens"
          f"（{' / '.join(f'{l} {lang_counts[l]/total:.1%}' for l in langs)}）"
          f" + val {val_sink.total:,}", flush=True)
    for sid in counts:
        st = flt.stats[sid]
        print(f"[result] {sid}: read {st['read']:,} docs → short {st['short']:,} / long {st['long']:,} / "
              f"dup {st['dup']:,}（{st['dup']/max(1,st['read']):.2%}）/ val_drop {st['val_dropped']:,} "
              f"→ train {st['train_docs']:,} docs · {counts[sid]:,} tokens · "
              f"{char_counts[sid]/counts[sid]:.2f} chars/token", flush=True)
    print(f"[done] {out}/meta.json · SHA256SUMS · 用时 {elapsed/60:.1f} min · "
          f"{total/elapsed:,.0f} tok/s", flush=True)


if __name__ == "__main__":
    main()