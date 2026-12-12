"""Seeded constraint-query generator and code-computed labels. Deterministic; standard library only.

usage: python -I gen_queries.py <workspace>
in : data/corpus.jsonl, data/fields.jsonl
out: data/queries.jsonl, data/qrels.tsv, data/gen_report.json

For each source, draw a target document (seeded, without replacement), an anchor (phone brand / US state) and 1-3 hard
constraints whose thresholds are derived from the target's own field values, phrase the query with fixed templates,
then label the WHOLE corpus with three-valued logic per constraint (satisfied / violated / undecidable, the last when a
field is missing or the page lists several variant values that disagree):
  relevant          = every constraint satisfied
  near miss         = exactly one constraint violated, all others satisfied (pool of hard negatives)
  undecidable       = no constraint violated but at least one undecidable -> removed from that query's ranking
                      before scoring (condensed-list evaluation; listed per query in `condensed_out`)
  everything else   = judged non-relevant.
Accept a query when 1 <= #relevant <= 15, #near-miss >= 1, every constraint is violated by at least one document with
the same anchor (no vacuous constraint such as "released before 2025" in a 2016-2023 corpus) and its text is new. Designated hard negatives: up to 3
near misses drawn with the seeded RNG, near misses on a non-anchor constraint first.
"""
import calendar
import json
import math
import random
import sys
from pathlib import Path

SEED = 20261212
PER_SOURCE = 40
MAX_REL = 15
N_HN = 3


def tri(vals, pred):
    if vals is None:
        return None
    if not isinstance(vals, list):
        vals = [vals]
    if not vals:
        return None
    r = [bool(pred(v)) for v in vals]
    return True if all(r) else (False if not any(r) else None)


def floor_to(x, s):
    return math.floor(x / s) * s


def fmt(x):
    if float(x).is_integer():
        return f"{int(x):,}"
    return f"{x:g}"


# Each constraint: (name, family, kind, builder(target_fields) -> (params) or None, predicate(params) -> v -> bool,
#                   field, phrase(params) -> str)
def phone_specs():
    S = []

    def single(f, k):
        v = f.get(k)
        return v[0] if isinstance(v, list) and len(v) == 1 else None

    S.append(dict(name="year_eq", family="year", kind="temporal", field="release_year",
                  build=lambda f, r: (single(f, "release_year"),) if single(f, "release_year") else None,
                  pred=lambda p: (lambda v: v == p[0]), phrase=lambda p: f"released in {p[0]}"))
    S.append(dict(name="year_before", family="year", kind="temporal", field="release_year",
                  build=lambda f, r: (max(f["release_year"]) + r.choice([1, 2]),) if f.get("release_year") else None,
                  pred=lambda p: (lambda v: v < p[0]), phrase=lambda p: f"released before {p[0]}"))
    S.append(dict(name="year_after", family="year", kind="temporal", field="release_year",
                  build=lambda f, r: (min(f["release_year"]) - r.choice([1, 2]),) if f.get("release_year") else None,
                  pred=lambda p: (lambda v: v > p[0]), phrase=lambda p: f"released after {p[0]}"))
    S.append(dict(name="month", family="year", kind="temporal", field="release_month",
                  build=lambda f, r: (single(f, "release_month"),) if single(f, "release_month") else None,
                  pred=lambda p: (lambda v: v == p[0]),
                  phrase=lambda p: f"released in {calendar.month_name[int(p[0][5:])]} {p[0][:4]}"))
    S.append(dict(name="weekday", family="weekday", kind="weekday", field="release_weekday",
                  build=lambda f, r: (single(f, "release_weekday"),) if single(f, "release_weekday") else None,
                  pred=lambda p: (lambda v: v == p[0]), phrase=lambda p: f"that first came out on a {p[0]}"))
    ram_grid = [1, 2, 3, 4, 6, 8, 12, 16]
    S.append(dict(name="ram_ge", family="ram", kind="spec", field="ram_gb",
                  build=lambda f, r: (max(g for g in ram_grid if g <= min(f["ram_gb"])),)
                  if f.get("ram_gb") and min(f["ram_gb"]) >= 1 else None,
                  pred=lambda p: (lambda v: v >= p[0]), phrase=lambda p: f"with at least {fmt(p[0])} GB of RAM"))
    S.append(dict(name="battery_ge", family="battery", kind="spec", field="battery_mah",
                  build=lambda f, r: (floor_to(min(f["battery_mah"]), 500),) if f.get("battery_mah") else None,
                  pred=lambda p: (lambda v: v >= p[0]), phrase=lambda p: f"with a battery of at least {fmt(p[0])} mAh"))
    S.append(dict(name="display_ge", family="display", kind="spec", field="display_in",
                  build=lambda f, r: (floor_to(min(f["display_in"]), 0.5),) if f.get("display_in") else None,
                  pred=lambda p: (lambda v: v >= p[0]), phrase=lambda p: f"with a screen of at least {fmt(p[0])} inches"))
    S.append(dict(name="display_lt", family="display", kind="spec", field="display_in",
                  build=lambda f, r: (floor_to(max(f["display_in"]), 0.5) + 0.5,) if f.get("display_in") else None,
                  pred=lambda p: (lambda v: v < p[0]), phrase=lambda p: f"with a screen smaller than {fmt(p[0])} inches"))
    S.append(dict(name="weight_lt", family="weight", kind="spec", field="weight_g",
                  build=lambda f, r: ((max(f["weight_g"]) // 10 + 1) * 10,) if f.get("weight_g") else None,
                  pred=lambda p: (lambda v: v < p[0]), phrase=lambda p: f"weighing less than {fmt(p[0])} grams"))
    S.append(dict(name="price_lt", family="price", kind="amount", field="price_usd",
                  build=lambda f, r: ((max(f["price_usd"]) // 50 + 1) * 50,) if f.get("price_usd") else None,
                  pred=lambda p: (lambda v: v < p[0]), phrase=lambda p: f"that launched at under ${fmt(p[0])}"))
    S.append(dict(name="microsd", family="microsd", kind="feature", field="microsd",
                  build=lambda f, r: (f["microsd"],) if "microsd" in f else None,
                  pred=lambda p: (lambda v: v == p[0]),
                  phrase=lambda p: "with a microSD card slot" if p[0] else "without a microSD card slot"))
    S.append(dict(name="water", family="water", kind="feature", field="water_ip",
                  build=lambda f, r: ((f["water_ip"] >= 7),) if "water_ip" in f and f["water_ip"] in (0, 7, 8) else None,
                  pred=lambda p: (lambda v: v >= 7) if p[0] else (lambda v: v == 0),
                  phrase=lambda p: "rated IP67 or IP68 for water resistance" if p[0] else "with no water-resistance rating"))
    return S


def ski_specs():
    S = []
    S.append(dict(name="vertical_ge", family="vertical", kind="spec", field="vertical_ft",
                  build=lambda f, r: (floor_to(f["vertical_ft"], 250),) if f.get("vertical_ft", 0) >= 250 else None,
                  pred=lambda p: (lambda v: v >= p[0]), phrase=lambda p: f"with a vertical drop of at least {fmt(p[0])} feet"))
    S.append(dict(name="top_gt", family="top", kind="spec", field="top_ft",
                  build=lambda f, r: ((math.ceil(f["top_ft"] / 500) - 1) * 500,) if f.get("top_ft", 0) > 500 else None,
                  pred=lambda p: (lambda v: v > p[0]), phrase=lambda p: f"with a summit above {fmt(p[0])} feet"))
    S.append(dict(name="top_lt", family="top", kind="spec", field="top_ft",
                  build=lambda f, r: ((f["top_ft"] // 500 + 1) * 500,) if f.get("top_ft") else None,
                  pred=lambda p: (lambda v: v < p[0]), phrase=lambda p: f"with a summit below {fmt(p[0])} feet"))
    S.append(dict(name="lifts_ge", family="lifts", kind="spec", field="lifts",
                  build=lambda f, r: (f["lifts"],) if f.get("lifts", 0) >= 2 else None,
                  pred=lambda p: (lambda v: v >= p[0]), phrase=lambda p: f"with at least {p[0]} lifts"))
    S.append(dict(name="lifts_lt", family="lifts", kind="spec", field="lifts",
                  build=lambda f, r: (f["lifts"] + 1,) if f.get("lifts") else None,
                  pred=lambda p: (lambda v: v < p[0]), phrase=lambda p: f"with fewer than {p[0]} lifts"))
    S.append(dict(name="runs_gt", family="runs", kind="spec", field="runs",
                  build=lambda f, r: ((math.ceil(f["runs"] / 10) - 1) * 10,) if f.get("runs", 0) > 10 else None,
                  pred=lambda p: (lambda v: v > p[0]), phrase=lambda p: f"with more than {p[0]} runs"))
    S.append(dict(name="acres_gt", family="acres", kind="spec", field="acres",
                  build=lambda f, r: ((math.ceil(f["acres"] / 100) - 1) * 100,) if f.get("acres", 0) > 100 else None,
                  pred=lambda p: (lambda v: v > p[0]), phrase=lambda p: f"with more than {fmt(p[0])} acres of skiable terrain"))
    S.append(dict(name="adv_ge", family="level", kind="level", field="advanced_pct",
                  build=lambda f, r: (floor_to(f["advanced_pct"], 5),) if f.get("advanced_pct", 0) >= 10 else None,
                  pred=lambda p: (lambda v: v >= p[0]),
                  phrase=lambda p: f"where at least {p[0]}% of the terrain is advanced or expert"))
    S.append(dict(name="beg_ge", family="level", kind="level", field="beginner_pct",
                  build=lambda f, r: (floor_to(f["beginner_pct"], 5),) if f.get("beginner_pct", 0) >= 10 else None,
                  pred=lambda p: (lambda v: v >= p[0]), phrase=lambda p: f"with at least {p[0]}% beginner terrain"))
    S.append(dict(name="night", family="night", kind="feature", field="night_skiing",
                  build=lambda f, r: (f["night_skiing"],) if "night_skiing" in f else None,
                  pred=lambda p: (lambda v: v == p[0]),
                  phrase=lambda p: "that offers night skiing" if p[0] else "without night skiing"))
    S.append(dict(name="snowmaking", family="snowmaking", kind="feature", field="snowmaking",
                  build=lambda f, r: (f["snowmaking"],) if "snowmaking" in f else None,
                  pred=lambda p: (lambda v: v == p[0]),
                  phrase=lambda p: "with snowmaking" if p[0] else "without any snowmaking"))
    S.append(dict(name="opened_before", family="opened", kind="temporal", field="opened_year",
                  build=lambda f, r: ((f["opened_year"] // 10 + 1) * 10,) if f.get("opened_year") else None,
                  pred=lambda p: (lambda v: v < p[0]), phrase=lambda p: f"that opened before {p[0]}"))
    S.append(dict(name="opened_since", family="opened", kind="temporal", field="opened_year",
                  build=lambda f, r: (f["opened_year"] // 10 * 10,) if f.get("opened_year") else None,
                  pred=lambda p: (lambda v: v >= p[0]), phrase=lambda p: f"that opened in {p[0]} or later"))
    return S


FRAMES = {"phones": ["{a} phone {c}", "{a} smartphone {c}", "{a} handset {c}"],
          "ski": ["ski area in {a} {c}", "{a} ski resort {c}", "ski hill in {a} {c}"]}
ANCHOR = {"phones": "brand", "ski": "state"}
ORDER = {"temporal": 0, "weekday": 1, "amount": 2, "spec": 3, "level": 4, "feature": 5}


def join(ps):
    return ps[0] if len(ps) == 1 else (", ".join(ps[:-1]) + " and " + ps[-1])


def main():
    ws = Path(sys.argv[1]).resolve()
    corpus = [json.loads(x) for x in open(ws / "data" / "corpus.jsonl")]
    fields = {json.loads(x)["doc_id"]: json.loads(x) for x in open(ws / "data" / "fields.jsonl")}
    rng = random.Random(SEED)
    queries, qrels, texts, report = [], [], set(), {}
    for src, specs in (("phones", phone_specs()), ("ski", ski_specs())):
        docs = [d for d in corpus if d["source"] == src]
        targets = [d["doc_id"] for d in docs]
        rng.shuffle(targets)
        made, tried = 0, 0
        rejected = {"no constraint fits": 0, "vacuous constraint": 0, "too many relevant": 0, "no near miss": 0,
                    "duplicate text": 0}
        for tid in targets:
            if made >= PER_SOURCE:
                break
            tf = fields[tid]["fields"]
            if ANCHOR[src] not in tf:
                continue
            tried += 1
            k = rng.choices([1, 2, 3], weights=[0.45, 0.45, 0.10])[0]
            pool = [s for s in specs if s.get("field") in tf]
            rng.shuffle(pool)
            chosen, fams = [], set()
            for s in pool:
                if len(chosen) == k:
                    break
                if s["family"] in fams:
                    continue
                p = s["build"](tf, rng)
                if p is None or p[0] is None:
                    continue
                if tri(tf.get(s["field"]), s["pred"](p)) is not True:
                    continue
                chosen.append((s, p))
                fams.add(s["family"])
            if not chosen:
                rejected["no constraint fits"] += 1
                continue
            anchor_val = tf[ANCHOR[src]]
            # label the whole corpus
            rel, near, cond = [], [], []
            violated = [False] * len(chosen)   # per constraint: violated by some document with the same anchor?
            for d in corpus:
                ff = fields[d["doc_id"]]["fields"]
                st = [(ff.get(ANCHOR[src]) == anchor_val) if (d["source"] == src and ANCHOR[src] in ff) else
                      (False if d["source"] != src else None)]
                st += [tri(ff.get(s["field"]), s["pred"](p)) if d["source"] == src else False for s, p in chosen]
                nf = sum(1 for x in st if x is False)
                if st[0] is True:
                    for i, x in enumerate(st[1:]):
                        violated[i] = violated[i] or x is False
                if nf == 0 and all(x is True for x in st):
                    rel.append(d["doc_id"])
                elif nf == 0:
                    cond.append(d["doc_id"])
                elif nf == 1 and all(x is True for x in st if x is not False):
                    near.append((d["doc_id"], 0 if st[0] is False else 1 + [x is False for x in st[1:]].index(True)))
            if tid not in rel:
                raise SystemExit(f"target not relevant: {tid}")
            if not all(violated):
                rejected["vacuous constraint"] += 1
                continue
            if len(rel) > MAX_REL:
                rejected["too many relevant"] += 1
                continue
            if not near:
                rejected["no near miss"] += 1
                continue
            chosen.sort(key=lambda sp: ORDER[sp[0]["kind"]])
            text = rng.choice(FRAMES[src]).format(a=anchor_val, c=join([s["phrase"](p) for s, p in chosen]))
            if text in texts:
                rejected["duplicate text"] += 1
                continue
            texts.add(text)
            hard = [d for d, w in near if w > 0]
            soft = [d for d, w in near if w == 0]
            rng.shuffle(hard)
            rng.shuffle(soft)
            hn = (hard + soft)[:N_HN]
            kinds = [s["kind"] for s, _ in chosen]
            qid = f"fq{len(queries):03d}"
            queries.append({"query_id": qid, "text": text, "source": src,
                            "qtype": kinds[0] if len(kinds) == 1 else "multi", "kinds": kinds,
                            "anchor": {ANCHOR[src]: anchor_val},
                            "constraints": [{"name": s["name"], "field": s["field"], "kind": s["kind"],
                                             "param": p[0]} for s, p in chosen],
                            "target": tid, "hard_negatives": hn, "near_miss": [d for d, _ in near],
                            "near_miss_on": [("anchor" if w == 0 else chosen[w - 1][0]["name"]) for _, w in near],
                            "n_relevant": len(rel), "condensed_out": cond})
            for d in rel:
                qrels.append((qid, d))
            made += 1
        report[src] = {"queries": made, "targets_tried": tried, "rejected": rejected}
    with open(ws / "data" / "queries.jsonl", "w") as f:
        for q in queries:
            f.write(json.dumps(q) + "\n")
    with open(ws / "data" / "qrels.tsv", "w") as f:
        f.write("query-id\tcorpus-id\tscore\n")
        for q, d in qrels:
            f.write(f"{q}\t{d}\t1\n")
    from collections import Counter
    report["qtype"] = dict(Counter(q["qtype"] for q in queries))
    report["kinds_any"] = dict(Counter(k for q in queries for k in q["kinds"]))
    report["n_relevant_mean"] = sum(q["n_relevant"] for q in queries) / max(1, len(queries))
    report["near_miss_mean"] = sum(len(q["near_miss"]) for q in queries) / max(1, len(queries))
    report["condensed_out_mean"] = sum(len(q["condensed_out"]) for q in queries) / max(1, len(queries))
    report["queries_with_3_designated_hn"] = sum(len(q["hard_negatives"]) == 3 for q in queries)
    (ws / "data" / "gen_report.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
