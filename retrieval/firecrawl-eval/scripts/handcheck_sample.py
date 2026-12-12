"""Draw the random 10% of documents for the hand check of extracted fields (seed 7) and print, per document, the
infobox lines the fields come from next to the extracted fields. usage: python -I handcheck_sample.py <workspace> [--second]
(--second: a fresh, disjoint 5% sample drawn after the extraction fixes, seed 8)"""
import json
import math
import random
import sys
from pathlib import Path

ws = Path(sys.argv[1]).resolve()
C = {json.loads(x)["doc_id"]: json.loads(x) for x in open(ws / "data" / "corpus.jsonl")}
F = {json.loads(x)["doc_id"]: json.loads(x)["fields"] for x in open(ws / "data" / "fields.jsonl")}
ids = sorted(C)
first = sorted(random.Random(7).sample(ids, math.ceil(0.1 * len(ids))))
if len(sys.argv) > 2 and sys.argv[2] == "--second":   # fresh 5% after the fixes, disjoint from the first sample
    rest = [i for i in ids if i not in set(first)]
    pick = sorted(random.Random(8).sample(rest, math.ceil(0.05 * len(ids))))
elif len(sys.argv) > 2 and sys.argv[2] == "--third":  # final measurement only (no rule changes after it), seed 9
    second = set(random.Random(8).sample([i for i in ids if i not in set(first)], math.ceil(0.05 * len(ids))))
    rest = [i for i in ids if i not in set(first) and i not in second]
    pick = sorted(random.Random(9).sample(rest, math.ceil(0.05 * len(ids))))
else:
    pick = first
LAB = {"brand", "developer", "manufacturer", "first released", "release date", "released", "memory", "ram", "battery",
       "display", "screen", "weight", "mass", "removable storage", "water resistance", "introductory price", "price",
       "location", "vertical", "top elevation", "base elevation", "lift system", "lifts", "runs", "trails",
       "skiable area", "night skiing", "snowmaking", "opened", "established", "founded", "terrain"}
print(len(pick), "of", len(ids))
for k in pick:
    t = C[k]["text"]
    lines = [x for x in t.split("\n")[1:] if ": " in x and x.split(": ", 1)[0].lower() in LAB]
    print(f"## {k} {C[k]['title']}")
    for x in lines:
        print("   " + x[:200])
    print("   => " + json.dumps(F[k]))
