"""Build the generator v1.5 train-only supplement into data/train.v15.jsonl, leaving every published file as it is.

    python scripts/build_v15.py            # from realizationbench/, with the repo's environment

The default `rb.generate` run does not load gen/families/v15.py, so it still reproduces the published data byte for
byte. This script registers the v1.5 templates and pools, adds a "1.5" supplement after every earlier quota, runs
the same generator (realization, validation, exact and near-duplicate checks against every row of every split and
the seeds) and then checks that:
  - dev, final_eval and seed come out identical to data/{dev,final_eval,seed}.jsonl;
  - the v1.0 to v1.2 train rows are the same rows as data/train.jsonl (ids aside: train is reshuffled);
  - no v1.5 phrase matches a held-out phrasing (rb.generate.phrase_leakage).
The v1.5 rows go to data/train.v15.jsonl with ids rbg-tr15-NNNNN, in generation order.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import gen.families.v15  # noqa: E402,F401  (registers the v1.5 templates)
from gen import pools_v15  # noqa: E402
from gen.core import TEMPLATES  # noqa: E402
from rb import generate as G  # noqa: E402
from rb.dedup import input_hash  # noqa: E402

QUOTAS_V15 = {"unavailable_injection_privacy": 60, "explicit_user_plan": 40, "grounded_extraction": 80}


def main() -> int:
    G.SUPPLEMENTS = {**G.SUPPLEMENTS, "1.5": QUOTAS_V15}
    G.TRAIN_ONLY_POOLS = {**G.TRAIN_ONLY_POOLS, **pools_v15.TRAIN_ONLY}
    result = G.generate(G.DEFAULT_SEED)
    rows = result["rows"]
    data = ROOT / "data"
    read = lambda p: [json.loads(l) for l in p.read_text().splitlines() if l.strip()]  # noqa: E731

    for split in ("dev", "final_eval"):
        if rows[split] != read(data / f"{split}.jsonl"):
            raise SystemExit(f"{split} differs from data/{split}.jsonl: the v1.5 supplement must not touch it")
    old_train = read(data / "train.jsonl")
    new = [r for r in rows["train"] if TEMPLATES[r["template_id"]].version == "1.5"]
    kept = [r for r in rows["train"] if TEMPLATES[r["template_id"]].version != "1.5"]
    strip = lambda r: json.dumps({**{k: v for k, v in r.items() if k != "id"}, "input": {k: v for k, v in r["input"].items() if k != "capture_id"}}, sort_keys=True)  # noqa: E731
    if Counter(map(strip, kept)) != Counter(map(strip, old_train)):
        raise SystemExit("the v1.0 to v1.2 train rows differ from data/train.jsonl")
    leaks = [x for x in G.phrase_leakage(rows, result["shards"]) if x["pool"].startswith("t15_")]
    if leaks:
        raise SystemExit("v1.5 phrases match held-out phrasings:\n" + "\n".join(json.dumps(x) for x in leaks))
    held = {input_hash(r["input"]) for s in ("dev", "final_eval", "seed") for r in read(data / f"{s}.jsonl")}
    assert not any(input_hash(r["input"]) in held for r in new)

    new.sort(key=lambda r: (r["template_id"], r["group_id"], r["variant"]))
    out = []
    for n, r in enumerate(new, 1):
        out.append({**r, "id": f"rbg-tr15-{n:05d}", "input": {**r["input"], "capture_id": f"rbg-tr15-c{n:05d}"}})
    (data / "train.v15.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    print(json.dumps({"v15_rows": len(out), "by_family": Counter(r["family"] for r in out),
                      "by_template": Counter(r["template_id"] for r in out),
                      "shortfall": {k: v for k, v in result["shortfall"].items() if "v1.5" in k},
                      "quarantine_v15": Counter(q["code"] for q in result["quarantine"] if TEMPLATES[q["template_id"]].version == "1.5")},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
