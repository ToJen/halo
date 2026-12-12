"""Freeze the evaluation before any model is scored: sha256 + UTC time in FREEZE.json, then chmod a-w.

usage: python -I freeze.py <workspace>
Frozen: collection script + config, the raw Firecrawl snapshot (every response file, via a sorted manifest), the
parser/label/query/metric/embedding scripts, extracted fields, corpus, queries, qrels, overlap report, PROTOCOL.md.
"""
import hashlib
import json
import os
import stat
import sys
import time
from pathlib import Path


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def ro(p):
    os.chmod(p, os.stat(p).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def main():
    ws = Path(sys.argv[1]).resolve()
    if (ws / "FREEZE.json").exists():
        sys.exit("already frozen")
    if any((ws / "runs").glob("emb/*.npz")) or (ws / "runs" / "scores.json").exists():
        sys.exit("refusing: a model output already exists")
    files = ["PROTOCOL.md", "config/collect_config.json", "scripts/collect.py", "scripts/build.py",
             "scripts/gen_queries.py", "scripts/score.py", "scripts/embed.py", "scripts/overlap.py", "scripts/freeze.py",
             "data/corpus.jsonl", "data/fields.jsonl", "data/queries.jsonl", "data/qrels.tsv", "data/build_report.json",
             "data/gen_report.json", "data/overlap_report.json", "data/sources.jsonl", "raw/candidates.json",
             "raw/ski_category_state.json", "raw/robots_en.wikipedia.org.txt", "scripts/handcheck_sample.py",
             "logs/handcheck_sample.txt", "logs/handcheck_sample2.txt", "logs/handcheck_sample3.txt", "DATA_RIGHTS.md"]
    rec = {"frozen_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": {}}
    for f in files:
        p = ws / f
        rec["files"][f] = {"sha256": sha(p), "bytes": p.stat().st_size}
    raw = sorted(p for p in (ws / "raw").rglob("*.json") if p.parent.parent.name in ("articles",) or
                 p.parent.name in ("lists", "categories", "probe") or p.parent.parent.name == "categories")
    manifest = "".join(f"{sha(p)}  {p.relative_to(ws)}\n" for p in raw)
    (ws / "raw" / "SNAPSHOT_MANIFEST.sha256").write_text(manifest)
    rec["raw_snapshot"] = {"files": len(raw), "bytes": sum(p.stat().st_size for p in raw),
                           "manifest": "raw/SNAPSHOT_MANIFEST.sha256",
                           "manifest_sha256": hashlib.sha256(manifest.encode()).hexdigest()}
    for f in files:
        ro(ws / f)
    for p in raw + [ws / "raw" / "SNAPSHOT_MANIFEST.sha256"]:
        ro(p)
    (ws / "FREEZE.json").write_text(json.dumps(rec, indent=1))
    ro(ws / "FREEZE.json")
    print(json.dumps({k: v for k, v in rec.items() if k != "files"}, indent=1), len(rec["files"]), "files frozen")


if __name__ == "__main__":
    main()
