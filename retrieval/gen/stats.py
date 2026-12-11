"""Generation and verification statistics from the raw Modal outputs (for README)."""

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402


def main():
    recs = {r["rid"]: r for sp in B.SPLITS for r in B.jload(B.WORK / sp / "records.jsonl")}
    needs = {n["qid"]: n for sp in B.SPLITS for n in B.jload(B.WORK / sp / "needs.jsonl")}
    out = {"docs": {}, "queries": {}}
    for rnd in range(1, 7):
        d_in = B.jload(B.IO / f"docs_r{rnd}.out.jsonl")
        v = {x["id"]: B.parse_json(x["text"]) for x in B.jload(B.IO / f"verify_r{rnd}.out.jsonl")}
        if d_in:
            c = collections.Counter()
            first = collections.Counter()
            for o in d_in:
                r = recs[o["id"]]
                text = B.clean_doc(o["text"])
                code = B.code_check(r, text) or ([] if 30 <= len(text.split()) <= 150 else ["len"]) or \
                    ([] if o["finish_reason"] == "stop" else ["trunc"])
                if code:
                    k = "code_fail"
                else:
                    j = v.get("doc:" + o["id"])
                    ok = bool(j and j.get("pass") and not j.get("missing") and not j.get("wrong")
                              and not j.get("invented") and j.get("correction_ok", True) is not False)
                    k = "ok" if ok else ("verify_fail" if j else "unparsable")
                c[k] += 1
                is_first = rnd == 1 or (rnd == 2 and o["id"].startswith("tr-x")) or (rnd == 5 and o["id"][:4] in ("te-x", "de-x"))
                if is_first:
                    first[k] += 1
            out["docs"][f"round{rnd}"] = {"generated": len(d_in), **c, "first_pass_subset": dict(first)}
        qv = {k: j for k, j in v.items() if k.startswith("q:")}
        if qv:
            out["queries"][f"round{rnd}_verifier_calls"] = len(qv)
    # first-pass query outcome (round 1 file)
    final = collections.Counter()
    for sp in B.SPLITS:
        for d in B.jload(B.WORK / sp / "docs.jsonl"):
            final[f"docs_{d['status']}"] += 1
        for q in B.jload(B.WORK / sp / "queries.jsonl"):
            final[f"queries_{q['status']}"] += 1
    out["final_status"] = dict(final)
    out["records"] = len(recs)
    out["needs"] = len(needs)
    tot1 = collections.Counter()
    for k, v in out["docs"].items():
        for kk in ("ok", "code_fail", "verify_fail", "unparsable"):
            tot1[kk] += v.get("first_pass_subset", {}).get(kk, 0)
    out["docs_first_pass_total"] = dict(tot1)
    out["docs_first_pass_drop_rate"] = 1 - tot1["ok"] / max(1, sum(tot1.values()))
    print(json.dumps(out, indent=1))
    json.dump(out, open(B.RR / "logs" / "generation_stats.json", "w"), indent=1)


if __name__ == "__main__":
    main()
