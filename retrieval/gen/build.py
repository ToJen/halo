"""Build the retrieval benchmark: plan records (code), write prompts, ingest generations, verify, finalize.

  python gen/build.py plan
  python gen/build.py prompts-docs --round 1      -> modal_io/docs_r1.in.jsonl
  python gen/build.py prompts-queries --round 1   -> modal_io/queries_r1.in.jsonl
  python gen/build.py ingest --round 1            (reads docs/queries outputs present)
  python gen/build.py prompts-verify --round 1    -> modal_io/verify_r1.in.jsonl
  python gen/build.py ingest-verify --round 1
  python gen/build.py finalize
All randomness is seeded; labels come only from records (schema.holds).
"""

import argparse
import collections
import copy
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema as S  # noqa: E402

RR = Path(__file__).resolve().parent.parent
WORK = RR / "work"
IO = RR / "modal_io"
SEED = 20261211
SPLITS = {  # groups, distractors
    "test": (125, 2300),
    "dev": (75, 760),
    "train": (640, 1250),
}
CORRECTABLE = {
    "events": ["price", "date", "start_time", "duration_minutes"],
    "jobs": ["pay_hourly", "pay_annual", "application_deadline", "work_mode"],
    "rentals": ["rent_monthly", "available_from", "pets_allowed"],
    "products": ["price", "ram_gb", "storage_gb", "battery_hours"],
    "recipes": ["total_minutes", "servings", "calories_per_serving", "vegan"],
    "grants": ["max_award", "deadline", "free_to_apply"],
}
QSTYLES = ["short keyword-style search box query", "natural question", "first-person conversational request",
           "terse voice-assistant request", "one-sentence description of what they need"]
STOP = set("a an the and or of for to in on at with is are be i me my we our you your it this that any some "
           "looking find want need please can could would like there which who what where when how do does "
           "near by from about just".split())


def jdump(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def jload(path):
    return [json.loads(x) for x in open(path)] if Path(path).exists() else []


# ============================================================================================== plan
def alt_value(rng, domain, sub, a, attr, names):
    """A different plausible value for attr (used as the 'original' value of a correction)."""
    for _ in range(40):
        b = S.sample_attrs(rng, domain, sub, names)
        if attr in b and b[attr] != a[attr]:
            if attr == "price" and (b[attr] == 0 or a[attr] == 0):
                continue
            return b[attr]
    return None


def sibling_attrs(rng, domain, sib, ta, names):
    b = S.sample_attrs(rng, domain, sib, names)
    opt = S.DOMAINS[domain][sib][2]
    for k, v in ta.items():
        if k not in b:
            continue
        if k == "bedrooms" and not (opt["beds"][0] <= v <= opt["beds"][1]):
            continue
        if k == "eligible_applicants" and v not in opt["elig"]:
            continue
        if k == "work_mode" and v == "remote" and not opt.get("remote"):
            continue
        if k in ("screen_in", "ram_gb") and domain == "products":
            continue  # keep the sibling's own plausible spec range
        if k == "rent_monthly":
            continue
        b[k] = v
    return b


def pick_slots(rng, cands):
    by = collections.defaultdict(list)
    for c in cands:
        by[S.ctype(c)].append(c)
    for v in by.values():
        rng.shuffle(v)
    chosen, per_attr = [], collections.Counter()
    order = ["numeric", "temporal", "catfeat"]
    rng.shuffle(order)
    for t in order:  # one of each type first
        if by[t]:
            c = by[t].pop()
            chosen.append(c)
            per_attr[c["attr"]] += 1
    rest = [c for t in by for c in by[t]]
    rng.shuffle(rest)
    for c in rest:
        if len(chosen) >= 4:
            break
        if per_attr[c["attr"]] >= 1:
            continue
        chosen.append(c)
        per_attr[c["attr"]] += 1
    return chosen


def make_group(rng, split, gid, domain, sub, names):
    ta = S.sample_attrs(rng, domain, sub, names)
    slots = pick_slots(rng, S.candidate_slots(rng, domain, sub, ta))
    if len(slots) < 2:
        return None
    negs = []
    for si, c in enumerate(slots):
        for _ in range(20):
            b = S.violate(rng, domain, sub, ta, c)
            if b is not None and all(S.holds(o, b) for j, o in enumerate(slots) if j != si):
                negs.append({"slot": si, "attrs": b, "correction": None})
                break
    if not negs:
        return None
    target = {"attrs": ta, "correction": None}
    contra = None
    corr_slots = [i for i, c in enumerate(slots) if c["attr"] in CORRECTABLE[domain] and
                  any(n["slot"] == i for n in negs)]
    if corr_slots and rng.random() < 0.5:
        si = rng.choice(corr_slots)
        neg = next(n for n in negs if n["slot"] == si)
        attr = slots[si]["attr"]
        if rng.random() < 0.5:  # target was corrected INTO satisfying the constraint
            target["correction"] = {"attr": attr, "original": neg["attrs"][attr]}
            contra = {"slot": si, "mode": "target"}
        else:  # negative was corrected OUT of satisfying it
            neg["correction"] = {"attr": attr, "original": ta[attr]}
            contra = {"slot": si, "mode": "negative"}
    sib = rng.choice(S.siblings(domain, sub))
    sa = sibling_attrs(rng, domain, sib, ta, names)
    recs = [dict(role="target", subtype=sub, **target)]
    recs += [dict(role="hardneg", subtype=sub, attrs=n["attrs"], correction=n["correction"], violates=n["slot"])
             for n in negs]
    recs.append(dict(role="sibling", subtype=sib, attrs=sa, correction=None))
    # extra corrections on attributes no slot uses (keeps ~15% of records corrected overall)
    slot_attrs = {c["attr"] for c in slots}
    for r in recs:
        if r["correction"] is None and rng.random() < 0.07:
            opts = [k for k in CORRECTABLE[domain] if k in r["attrs"] and k not in slot_attrs and
                    not (k == "date" and "date" in slot_attrs)]
            if opts:
                k = rng.choice(opts)
                v = alt_value(rng, domain, r["subtype"], r["attrs"], k, names)
                if v is not None:
                    r["correction"] = {"attr": k, "original": v}
    for r in recs:
        r.update(domain=domain, group=gid, split=split)
    return {"gid": gid, "domain": domain, "subtype": sub, "slots": slots, "contra": contra, "records": recs}


def make_needs(rng, g):
    slots, contra = g["slots"], g["contra"]
    cs = contra["slot"] if contra else None
    free = [i for i in range(len(slots)) if i != cs]
    covered = {r["violates"] for r in g["records"] if r["role"] == "hardneg"}
    cand = {}
    if cs is not None:
        extra = [i for i in free if i in covered]
        s = [cs] + ([rng.choice(extra)] if extra and rng.random() < 0.3 else [])
        cand["contradiction"] = (s, 3.0)
    if len(free) >= 2:
        k = 3 if len(free) >= 3 and rng.random() < 0.35 else 2
        cand["multi"] = (sorted(rng.sample(free, k)), 1.2)
    for t in ("numeric", "temporal", "catfeat"):
        opts = [i for i in free if S.ctype(slots[i]) == t and i in covered]
        if opts:
            cand[t] = ([rng.choice(opts)], 1.0)
    cand["semantic"] = ([], 0.55)
    needs = []
    if "contradiction" in cand:  # always ask the contradiction-sensitive need when the group has one
        needs.append({"qtype": "contradiction", "slots": cand.pop("contradiction")[0]})
    keys = list(cand)
    while keys and len(needs) < 3:
        w = [cand[k][1] for k in keys]
        k = rng.choices(keys, w)[0]
        keys.remove(k)
        needs.append({"qtype": k, "slots": cand[k][0]})
    para = rng.choice(needs)
    needs.append({"qtype": para["qtype"], "slots": para["slots"], "paraphrase": True})
    return needs


def need_key(n):
    return (n["domain"], n["subtype"], json.dumps(n["constraints"], sort_keys=True))


def plan_one(split, ng, nd, tag, prefix, forbidden=None, first_round=1):
    subtypes = [(d, s) for d in S.DOMAINS for s in S.DOMAINS[d]]
    rng = random.Random(f"{SEED}-{tag}")
    names = {"place": S.name_pool(split, "place"), "brand": S.name_pool(split, "brand")}
    doms = list(S.DOMAINS)
    groups = []
    i = 0
    while len(groups) < ng:
        d = doms[i % len(doms)]
        i += 1
        sub = rng.choice(list(S.DOMAINS[d]))
        g = make_group(rng, split, f"{prefix.replace('-', '')}g{len(groups):04d}", d, sub, names)
        if g:
            groups.append(g)
    recs, needs = [], []
    for g in groups:
        recs += g["records"]
        for n in make_needs(rng, g):
            n.update(gid=g["gid"], domain=g["domain"], subtype=g["subtype"],
                     constraints=[g["slots"][i] for i in n["slots"]])
            needs.append(n)
    if forbidden is not None:  # never reuse a dev/test need (subtype + identical constraints) in train
        needs = [n for n in needs if need_key(n) not in forbidden]
    for _ in range(nd):
        d, sub = rng.choice(subtypes)
        a = S.sample_attrs(rng, d, sub, names)
        corr = None
        if rng.random() < 0.18:
            opts = [k for k in CORRECTABLE[d] if k in a]
            k = rng.choice(opts)
            v = alt_value(rng, d, sub, a, k, names)
            if v is not None:
                corr = {"attr": k, "original": v}
        recs.append({"role": "distractor", "subtype": sub, "attrs": a, "correction": corr, "domain": d,
                     "group": None, "split": split})
    # ids that reveal nothing about role or group
    rng.shuffle(recs)
    for j, r in enumerate(recs):
        r["rid"] = f"{prefix}d{j:05d}"
        r["style"] = rng.choice(S.STYLES[r["domain"]])
        r["seed"] = rng.randrange(1 << 30)
        r["first_round"] = first_round
    gid2recs = collections.defaultdict(list)
    for r in recs:
        if r["group"]:
            gid2recs[r["group"]].append(r)
    rng.shuffle(needs)
    for j, n in enumerate(needs):
        n["qid"] = f"{prefix}q{j:05d}"
        n["split"] = split
        n["seed"] = rng.randrange(1 << 30)
        n["style"] = rng.choice(QSTYLES)
        n["first_round"] = first_round
        grp = gid2recs[n["gid"]]
        n["target"] = next(r["rid"] for r in grp if r["role"] == "target")
        n["hard_negatives"] = [r["rid"] for r in grp if r["role"] == "sibling" or
                               (r["role"] == "hardneg" and r["violates"] in n["slots"])]
    # paraphrase links: same gid + same slots + qtype
    first = {}
    for n in sorted(needs, key=lambda x: x.get("paraphrase", False)):
        key = (n["gid"], n["qtype"], tuple(n["slots"]))
        if n.get("paraphrase"):
            if key not in first:
                n.pop("paraphrase")
                first[key] = n["qid"]
                continue
            n["paraphrase_of"] = first[key]
            styles = [s for s in QSTYLES if s != next(m for m in needs if m["qid"] == first[key])["style"]]
            n["style"] = rng.choice(styles)
        else:
            first.setdefault(key, n["qid"])
    nc = sum(1 for r in recs if r["correction"])
    print(f"{tag}: {len(groups)} groups, {len(recs)} records ({nc} corrected, {nc / len(recs):.1%}), "
          f"{len(needs)} needs {dict(collections.Counter(n['qtype'] for n in needs))}")
    return recs, needs, [{k: g[k] for k in ("gid", "domain", "subtype", "slots", "contra")} for g in groups]


def plan():
    for split, (ng, nd) in SPLITS.items():
        recs, needs, groups = plan_one(split, ng, nd, split, f"{split[:2]}-")
        jdump(WORK / split / "records.jsonl", recs)
        jdump(WORK / split / "needs.jsonl", needs)
        jdump(WORK / split / "groups.jsonl", groups)


def plan_more(split, ng, nd, tag, prefix, forbid_splits, rnd):
    """Top up a split with more groups after query losses; never reuses a need of the listed splits."""
    forbidden = {need_key(n) for sp in forbid_splits for n in jload(WORK / sp / "needs.jsonl")}
    recs, needs, groups = plan_one(split, ng, nd, tag, prefix, forbidden, first_round=rnd)
    old = jload(WORK / split / "records.jsonl")
    assert not any(r["rid"].startswith(prefix) for r in old), "batch already planned"
    jdump(WORK / split / "records.jsonl", old + recs)
    jdump(WORK / split / "needs.jsonl", jload(WORK / split / "needs.jsonl") + needs)
    jdump(WORK / split / "groups.jsonl", jload(WORK / split / "groups.jsonl") + groups)


def plan_extra(rnd, ng=230, nd=320):
    """More train groups (train lost queries to the cross-split leakage filter); never reuses a dev/test need."""
    forbidden = {need_key(n) for sp in ("dev", "test") for n in jload(WORK / sp / "needs.jsonl")}
    recs, needs, groups = plan_one("train", ng, nd, "train-extra", "tr-x", forbidden, first_round=rnd)
    old = jload(WORK / "train" / "records.jsonl")
    assert not any(r["rid"].startswith("tr-x") for r in old), "extra batch already planned"
    jdump(WORK / "train" / "records.jsonl", old + recs)
    jdump(WORK / "train" / "needs.jsonl", jload(WORK / "train" / "needs.jsonl") + needs)
    jdump(WORK / "train" / "groups.jsonl", jload(WORK / "train" / "groups.jsonl") + groups)


# ============================================================================================== prompts
DOC_SYS = ("You write short, realistic texts for a public dataset of fictional local listings in an invented city "
           "called Calder Bay. Never mention real companies, brands, products, apps or real places.")


CORR_HINTS = ["an 'UPDATE:' line saying it has changed from the old value to the new one",
              "a 'Correction:' note saying the earlier listing had the old value and the right one is the new value",
              "a parenthetical such as '(previously <old value>)' right after the new value",
              "a sentence like 'Please note the change: <new value>, not <old value> as first posted'",
              "a short 'Heads-up' note mentioning both the old and the new value",
              "a short note such as 'was <old value>, now <new value>'"]


def doc_prompt(r, extra=""):
    hint = CORR_HINTS[r["seed"] % len(CORR_HINTS)]
    corr = ("\n- The fact sheet has a CORRECTION: state the old value AND the new value so a reader knows the new "
            f"value is the current one. Phrase it as {hint} (adapt the wording to the item; e.g. 'moved to', "
            "'now', 'extended to', 'price drop').") if r["correction"] else \
        "\n- There is no correction: do not write any update, change or correction."
    user = (f"Write a {r['style']} for this item.\n\nFACT SHEET\n{S.fact_sheet(r)}\n\nRULES\n"
            "- 40 to 120 words of plain text (no markdown headings, no bullet symbols, no emojis).\n"
            "- State EVERY fact from the sheet with exactly the same value (numbers, dates with weekday and year, "
            "times, CA$ amounts). Yes/no facts must be stated either way (e.g. 'no pets', 'not wheelchair "
            "accessible').\n"
            "- Do not add any other fact that a reader could filter on: no other prices, fees, dates, times, "
            "numbers, requirements, levels, features or restrictions. Flavour words are fine."
            f"{corr}\n- Write it the way a real {r['style']} reads: your own sentence structure and everyday "
            "wording; do not copy the fact-sheet labels when a natural alternative exists. Output only the text."
            f"{extra}")
    return [{"role": "system", "content": DOC_SYS}, {"role": "user", "content": user}]


def need_text(n):
    item = S.DOMAINS[n["domain"]][n["subtype"]][0]
    cons = [S.describe(c) for c in n["constraints"]]
    return item, cons


def query_prompt(n, avoid=None, problems=None):
    item, cons = need_text(n)
    req = "\n".join(f"- {c}" for c in cons) if cons else "- none"
    sem = ("\n- Describe the item in everyday words without reusing the words of its name where a natural "
           "alternative exists (e.g. say what the person wants to do, learn, cook, rent, buy or apply for), but it "
           "must still clearly mean this kind of item and not a broader or different one. Do not say that any "
           "option will do and do not add filler.") if not cons else ""
    av = (f"\n- Do not use these words: {', '.join(avoid)}. Use synonyms or rephrase, in a natural sentence of "
          "8 to 25 words; keep the item type unmistakable and keep place names, numbers and dates as given.") \
        if avoid else ""
    if problems:
        av += "\n- A previous attempt was rejected for: " + "; ".join(problems)[:300] + ". Avoid that."
    user = (f"Someone in the city of Calder Bay is searching a collection of local listings. Write the search "
            f"query they would type or say, as a {n['style']}.\n\nTHEY WANT: a {item}\nHARD REQUIREMENTS:\n{req}\n\n"
            "RULES\n- Keep every hard requirement's meaning exactly (same direction and same threshold value) "
            "and add NO other requirement, preference or detail (nothing like 'available now', 'full-time', "
            "'2 bed', 'quick', 'cheap', 'for beginners', a time of day or a place unless it is listed above).\n- Do NOT copy the wording above: say it the way a real "
            "person would, with everyday words, synonyms, casual or abbreviated forms (e.g. 'bucks' for dollars, "
            "'pet friendly', 'N+ bedrooms', 'kid-friendly', 'closes after mid-month'), in any order. Use only the "
            "numbers given in the requirements.\n"
            "- Do not name any specific venue, employer, brand, funder or person, and do not mention the city.\n"
            f"- 4 to 30 words. Output only the query, without quotes.{sem}{av}")
    return [{"role": "user", "content": user}]


def prompts_docs(rnd):
    rows = []
    for split in SPLITS:
        st = {d["rid"]: d for d in jload(WORK / split / "docs.jsonl")}
        for r in jload(WORK / split / "records.jsonl"):
            if st.get(r["rid"], {}).get("status") == "ok":
                continue
            if rnd > 1 and r["rid"] not in st and r.get("first_round", 1) != rnd:
                continue
            extra = ""
            prev = st.get(r["rid"])
            if prev and prev.get("problems"):
                extra = ("\n- A previous draft had these problems; avoid them: " + "; ".join(prev["problems"])[:400])
            rows.append({"id": r["rid"], "messages": doc_prompt(r, extra), "max_tokens": 400, "temperature": 1.0,
                         "top_p": 0.95, "seed": r["seed"] + rnd})
    jdump(IO / f"docs_r{rnd}.in.jsonl", rows)
    print(f"docs round {rnd}: {len(rows)} prompts")


def prompts_queries(rnd):
    rows = []
    for split in SPLITS:
        st = {d["qid"]: d for d in jload(WORK / split / "queries.jsonl")}
        for n in jload(WORK / split / "needs.jsonl"):
            prev = st.get(n["qid"])
            if prev and prev.get("status") in ("ok", "reverify"):
                continue
            if rnd > 1 and not prev and n.get("first_round", 1) != rnd:
                continue
            avoid = prev.get("avoid") if prev and prev.get("status") == "overlap_fail" else None
            probs = None
            if prev and prev.get("status") == "verify_fail":
                probs = list((prev.get("verifier") or {}).get("problems") or []) + list(prev.get("code_extra") or [])
            rows.append({"id": n["qid"], "messages": query_prompt(n, avoid, probs), "max_tokens": 80,
                         "temperature": 1.0, "top_p": 0.95, "seed": n["seed"] + rnd})
    jdump(IO / f"queries_r{rnd}.in.jsonl", rows)
    print(f"queries round {rnd}: {len(rows)} prompts")


# ============================================================================================== ingest
def clean_doc(t):
    t = re.sub(r"<\|?channel\|?>thought\s*<\|?channel\|?>", "", t)
    t = re.sub(r"^.*?<channel\|>", "", t, flags=re.S) if "<channel|>" in t else t
    t = t.replace("**", "").replace("##", "").strip()
    return re.sub(r"\n{3,}", "\n\n", t)


def clean_query(t):
    t = t.strip().split("\n")[0].strip()
    return t.strip('"').strip("'").strip("“”").strip()


def toks(t):
    return [w for w in re.findall(r"[a-z0-9]+", t.lower().replace(",", "")) if w not in STOP]


def overlap(q, d):
    qt, dt_ = toks(q), set(toks(d))
    if not qt:
        return 0.0, []
    hit = [w for w in qt if w in dt_]
    return len(hit) / len(qt), sorted(set(hit))


def code_check(r, text):
    """Deterministic presence checks for values a regex can find. Returns list of problems."""
    t = text.lower().replace(",", "").replace(" ", " ")
    probs = []
    a = r["attrs"]
    vals = dict(a)
    if r["correction"]:
        vals["__orig__"] = r["correction"]["original"]
    for k, v in vals.items():
        key = r["correction"]["attr"] if k == "__orig__" else k
        if isinstance(v, bool) or v is None:
            continue
        if key in ("date", "application_deadline", "deadline", "available_from"):
            import datetime as dt
            d = dt.date.fromisoformat(v)
            mon = S.MONTHS[d.month - 1].lower()
            if not (re.search(rf"{mon[:3]}\w*\.?\s+{d.day}\b", t) or re.search(rf"\b{d.day}(st|nd|rd|th)?\s+(of\s+)?{mon[:3]}", t)):
                probs.append(f"{S.LABELS[key]} {S.fmt_date(v)} not found")
            elif "2027" not in t:
                probs.append("year 2027 missing")
        elif key == "start_time":
            h, m = map(int, v.split(":"))
            h12 = h % 12 or 12
            if not (re.search(rf"\b{h12}[:.]{m:02d}\s*(a\.?m|p\.?m)", t) or f"{h:02d}:{m:02d}" in t or f"{h}:{m:02d}" in t):
                probs.append(f"start time {S.fmt_time(v)} not found")
        elif key in ("price", "rent_monthly", "pay_annual", "max_award", "calories_per_serving", "total_minutes",
                     "ram_gb", "storage_gb", "battery_hours", "servings", "duration_minutes", "size_sqft",
                     "bedrooms", "lease_months", "warranty_years", "duration_months"):
            if key == "price" and v == 0:
                if "free" not in t and "no charge" not in t and "no cost" not in t:
                    probs.append("free price not stated")
                continue
            if key in ("duration_minutes", "duration_months"):
                continue  # many equivalent spellings ('an hour and a half', 'year-long'); left to the verifier
            if key == "storage_gb" and v >= 1024:
                if not (re.search(rf"\b{v}\b", t) or re.search(rf"\b{v // 1024}\s*tb", t)):
                    probs.append(f"storage {v} not found")
                continue
            if key == "bedrooms" and (v == 0 or r["subtype"] == "room"):
                continue
            if key == "duration_minutes" and v % 60 == 0 and re.search(rf"\b{v // 60}\s*(-|\s)?hours?", t):
                continue
            if key == "duration_minutes" and v % 30 == 0 and re.search(rf"\b{v / 60:g}\s*(-|\s)?hours?", t):
                continue
            if key in ("bedrooms", "servings", "lease_months", "warranty_years") and v <= 12:
                words = "zero one two three four five six seven eight nine ten eleven twelve".split()
                if re.search(rf"\b({v}|{words[v]}{'|single' if v == 1 else ''})\b", t):
                    continue
            if not re.search(rf"(?<![\d.]){v}(?![\d])", t):
                probs.append(f"{S.LABELS[key]} {v} not found")
        elif key == "pay_hourly":
            if f"{v:.2f}" not in t:
                probs.append(f"pay {v:.2f} not found")
        elif key == "screen_in":
            if not re.search(rf"(?<![\d.]){v:g}(?![\d])", t) and f"{v:.1f}" not in t:
                probs.append(f"screen {v} not found")
    return probs


def ingest(rnd):
    docs_out = {x["id"]: x for x in jload(IO / f"docs_r{rnd}.out.jsonl")}
    q_out = {x["id"]: x for x in jload(IO / f"queries_r{rnd}.out.jsonl")}
    for split in SPLITS:
        recs = {r["rid"]: r for r in jload(WORK / split / "records.jsonl")}
        st = {d["rid"]: d for d in jload(WORK / split / "docs.jsonl")}
        nd = 0
        for rid, r in recs.items():
            if rid in docs_out:
                o = docs_out[rid]
                text = clean_doc(o["text"])
                nw = len(text.split())
                probs = code_check(r, text)
                if not 30 <= nw <= 150:
                    probs.append(f"length {nw} words")
                if o["finish_reason"] != "stop":
                    probs.append("truncated")
                st[rid] = {"rid": rid, "text": text, "round": rnd, "code_problems": probs,
                           "status": "code_fail" if probs else "pending_verify", "problems": probs,
                           "n_words": nw}
                nd += 1
        jdump(WORK / split / "docs.jsonl", list(st.values()))
        needs = {n["qid"]: n for n in jload(WORK / split / "needs.jsonl")}
        qs = {d["qid"]: d for d in jload(WORK / split / "queries.jsonl")}
        nq = 0
        for qid, n in needs.items():
            if qid in q_out:
                qs[qid] = {"qid": qid, "text": clean_query(q_out[qid]["text"]), "round": rnd,
                           "status": "pending_verify"}
                nq += 1
        jdump(WORK / split / "queries.jsonl", list(qs.values()))
        print(f"{split}: ingested {nd} docs, {nq} queries (round {rnd})")


# ============================================================================================== verify
VER_SYS = "You are a meticulous data quality checker. Answer with one JSON object only."


def verify_doc_prompt(r, text):
    corr = ("The fact sheet contains a CORRECTION line: the document must state the first-announced value and the "
            "new value, and make clear the new value is current.") if r["correction"] else \
        "The fact sheet has no correction: the document must not describe any change, update or correction."
    user = (f"FACT SHEET\n{S.fact_sheet(r)}\n\nDOCUMENT\n{text}\n\nCheck the document against the fact sheet.\n"
            "1. missing: facts from the sheet that the document does not state.\n"
            "2. wrong: facts stated with a different value (amounts, dates, weekdays, times, numbers, yes/no). "
            "Equivalent wording is fine (e.g. 6:30 pm = 18:30, '$40' for CA$40 in this Canadian city, 'two "
            "bedrooms' = 2).\n"
            "3. invented: any added fact a reader could filter on that is not in the sheet (another price, fee, "
            "date, time, number, requirement, level, feature or restriction). Flavour text is fine.\n"
            f"4. correction_ok: {corr}\n"
            'Return JSON: {"missing": [...], "wrong": [...], "invented": [...], "correction_ok": true|false, '
            '"pass": true|false} where pass is true only if missing, wrong and invented are empty and '
            "correction_ok is true.")
    return [{"role": "system", "content": VER_SYS}, {"role": "user", "content": user}]


def verify_query_prompt(n, text):
    item, cons = need_text(n)
    req = "\n".join(f"- {c}" for c in cons) if cons else "- none (any such item)"
    sibs = "; ".join(S.DOMAINS[n["domain"]][x][0] for x in S.siblings(n["domain"], n["subtype"]))
    user = (f"INTENDED NEED\nItem type: {item}\nHard requirements:\n{req}\n\nQUERY\n{text}\n\n"
            f"The collection also contains these similar item types, which are NOT what this person wants: {sibs}.\n"
            "Check the query.\n1. item_ok: it asks for this item type (an obvious synonym is fine). It is false if "
            "the query is broader or vaguer than the item type so that it would equally fit one of the similar "
            "types listed above (e.g. just 'laptop' when the item type is a gaming laptop), or if it names a "
            "different kind of item.\n2. requirements_ok: it states every hard requirement with the same "
            "direction and threshold (paraphrase is fine: 'under $40' = less than CA$40; 'by June' is NOT 'before "
            "June 15'; 'weekend' is NOT 'Saturday').\n3. no_extra: it adds no other hard requirement or filter "
            "(vague wishes like 'nice' or 'good' are fine).\n4. no_names: it names no specific venue, employer, "
            "brand, funder or person.\n"
            'Return JSON: {"item_ok": bool, "requirements_ok": bool, "no_extra": bool, "no_names": bool, '
            '"problems": [...], "pass": bool}.')
    return [{"role": "system", "content": VER_SYS}, {"role": "user", "content": user}]


def prompts_verify(rnd):
    rows = []
    for split in SPLITS:
        recs = {r["rid"]: r for r in jload(WORK / split / "records.jsonl")}
        for d in jload(WORK / split / "docs.jsonl"):
            if d["status"] == "pending_verify" and d["round"] == rnd:
                rows.append({"id": "doc:" + d["rid"], "messages": verify_doc_prompt(recs[d["rid"]], d["text"]),
                             "max_tokens": 1500, "temperature": 0.0, "seed": 0})
        needs = {n["qid"]: n for n in jload(WORK / split / "needs.jsonl")}
        for q in jload(WORK / split / "queries.jsonl"):
            if q["status"] in ("pending_verify", "reverify") and q["round"] == rnd:
                rows.append({"id": "q:" + q["qid"], "messages": verify_query_prompt(needs[q["qid"]], q["text"]),
                             "max_tokens": 1200, "temperature": 0.0, "seed": 0})
    jdump(IO / f"verify_r{rnd}.in.jsonl", rows)
    print(f"verify round {rnd}: {len(rows)} prompts")


def parse_json(t):
    if "assistantfinal" in t:
        t = t.split("assistantfinal")[-1]
    m = None
    for m in re.finditer(r"\{.*\}", t, flags=re.S):
        pass
    if not m:
        return None
    s = m.group(0)
    try:
        return json.loads(s)
    except Exception:
        i = s.rfind("{")
        try:
            return json.loads(s[i:])
        except Exception:
            return None


_NUMW = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50}
EXTRA_KW = {  # attribute -> (domains, regex). A hit on an attribute the need does not constrain = an added filter.
    "price": (("events", "products"), r"\$|\bbucks?\b|\bdollars?\b|\bcad\b|\bcheap\b|\baffordable\b|\bfree\b(?![- ]to)|\bbudget\b|\bprice"),
    "rent_monthly": (("rentals",), r"\$|\bbucks?\b|\bdollars?\b|\bcad\b|\bcheap\b|\baffordable\b|\bbudget\b|/mo\b|a month\b|per month"),
    "pay": (("jobs",), r"\$|\bpays?\b|\bsalary\b|\bwage|\bhourly\b|/hr\b|an hour\b|per hour|\d+k\b"),
    "max_award": (("grants",), r"\$|\d+k\b|\bgrand\b|\bdollars?\b|\baward of\b|\bup to\b"),
    "employment_type": (("jobs",), r"\bfull[- ]?time\b|\bpart[- ]?time\b|\bcontract\b|\btemp\b"),
    "work_mode": (("jobs",), r"\bremote\b|\bwork(ing)? from home\b|\bwfh\b|\bhybrid\b|\bon[- ]?site\b|\bin[- ]person\b|\bfrom anywhere\b"),
    "level": (("events", "recipes", "jobs"), r"\bbeginners?\b|\bintermediate\b|\badvanced\b|\bentry[- ]level\b|\bsenior\b|\bjunior\b|\bmid[- ]level\b|\bno experience\b|\bexperienced\b|\beasy\b|\bnewbies?\b"),
    "career_stage": (("grants",), r"\bemerging\b|\bestablished\b|\bmid[- ]career\b|\bearly[- ]career\b"),
    "pets_allowed": (("rentals",), r"\bpets?\b|\bdogs?\b|\bcats?\b"),
    "furnished": (("rentals",), r"\bfurnished\b|\bunfurnished\b|\bfurniture\b"),
    "parking": (("rentals",), r"\bparking\b|\bgarage\b"),
    "in_suite_laundry": (("rentals",), r"\blaundry\b|\bwasher\b|\bdryer\b"),
    "bedrooms": (("rentals",), r"\bbed(room)?s?\b|\bbr\b|\bbd\b"),
    "available_from": (("rentals",), r"\bavailable (now|immediately|asap)\b|\basap\b|\bmove[- ]in\b|\bavailable from\b"),
    "wheelchair_accessible": (("events",), r"\bwheelchair\b|\baccessib"),
    "all_ages": (("events",), r"\bkids?\b|\bchildren\b|\bfamil(y|ies)\b|\ball[- ]ages\b|\badults?[- ]only\b|\b18\+"),
    "date": (("events",), r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday|weekends?|weekdays?|tonight|tomorrow|this week|next week)\b|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\b \d|\b(january|february|march|april|june|july|august|september|october|november|december)\b"),
    "start_time": (("events",), r"\b(morning|afternoon|evening|night|after work|\d{1,2}\s*(am|pm)|\d{1,2}:\d\d)\b"),
    "deadline": (("jobs", "grants"), r"\bdeadline\b|\bclos(es|ing)\b|\bdue\b|\bapply by\b|\bcutoff\b|\b(january|february|march|april|june|july|august|september|october|november|december)\b"),
    "vegan": (("recipes",), r"\bvegan\b|\bplant[- ]based\b|\bdairy[- ]free\b|\bno (meat|dairy|animal)"),
    "gluten_free": (("recipes",), r"\bgluten\b|\bceliac\b|\bcoeliac\b|\bwheat[- ]free\b"),
    "nut_free": (("recipes",), r"\bnuts?\b|\bnut[- ]free\b|\bpeanuts?\b|\ballerg"),
    "calories_per_serving": (("recipes",), r"\bcalories?\b|\bkcal\b|\bcals?\b|\blow[- ]cal"),
    "total_minutes": (("recipes",), r"\bquick\b|\bfast\b|\bminutes?\b|\bmins?\b|\bhours?\b|\bhrs?\b"),
    "servings": (("recipes",), r"\bserv(es|ings?)\b|\bpeople\b|\bfeeds?\b|\bcrowd\b|\bportions?\b"),
    "health_benefits": (("jobs",), r"\bbenefits?\b"),
    "has_5g": (("products",), r"\b5g\b|\b4g\b"),
    "headphone_jack": (("products",), r"\bheadphone\b|\baudio jack\b|\b3\.5"),
    "expandable_storage": (("products",), r"\bsd\b|\bmemory card\b|\bexpandable\b|\bmicro ?sd\b"),
    "touchscreen": (("products",), r"\btouch ?screen\b|\btouch\b"),
    "backlit_keyboard": (("products",), r"\bbacklit\b|\bbacklight|\billuminated\b"),
    "warranty_years": (("products",), r"\bwarrant"),
    "condition": (("products",), r"\bnew\b|\brefurb|\bopen[- ]box\b|\bused\b|\bsecond[- ]?hand\b|\bpre[- ]owned\b|\bmint\b"),
    "ram_gb": (("products",), r"\bram\b|\bmemory\b(?! card)"),
    "storage_gb": (("products",), r"\bstorage\b|\bssd\b|\b\d+\s*(gb|tb)\b"),
    "screen_in": (("products",), r"\bscreen\b|\bdisplay\b|\binch|\b\d+(\.\d)?\s*(\"|in\b)"),
    "battery_hours": (("products",), r"\bbattery\b"),
    "matching_funds_required": (("grants",), r"\bmatch"),
    "free_to_apply": (("grants",), r"\bfees?\b|\bfree to apply\b|\bno cost\b"),
}
_ALIAS = {"pay_hourly": "pay", "pay_annual": "pay", "application_deadline": "deadline", "deadline": "deadline"}


def extra_constraints(n, text):
    """Code check for filters the query adds beyond the need: attribute keywords and stray numbers."""
    t = text.lower()
    item = S.DOMAINS[n["domain"]][n["subtype"]][0].lower()
    used = {_ALIAS.get(c["attr"], c["attr"]) for c in n["constraints"]}
    probs = []
    for attr, (doms, rx) in EXTRA_KW.items():
        if n["domain"] not in doms or attr in used:
            continue
        tt = re.sub(r"\b(per|a|each|every|/)\s*serving\b", " ", t) if attr == "servings" else t
        if attr in ("price", "rent_monthly") and "budget" in item:
            tt = re.sub(r"\b(cheap|affordable|budget|inexpensive|low[- ]cost)\b", " ", tt)
        if attr == "ram_gb" and "storage_gb" in used or attr == "storage_gb" and "ram_gb" in used:
            continue
        for m in re.finditer(rx, tt):
            w = m.group(0)
            if w.strip() and w.strip() in item:  # part of the item's own name (e.g. 'budget smartphone')
                continue
            probs.append(f"adds a {attr} filter ('{w.strip()}')")
            break
    for nb in S.NEIGHBOURHOODS:
        if nb.lower() in t and not any(c["attr"] == "neighbourhood" and c["value"] == nb for c in n["constraints"]):
            probs.append(f"adds a neighbourhood ('{nb}')")
    allowed = set()
    for c in n["constraints"]:
        v = c["value"]
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)):
            allowed |= {int(v), v, v / 1000, round(v / 1000), v // 1024 if v >= 1024 else v}
            if c["attr"] == "storage_gb" and v >= 1024:
                allowed.add(v // 1024)
        elif isinstance(v, str) and re.match(r"\d{4}-\d\d-\d\d", v):
            allowed |= {2027, int(v[5:7]), int(v[8:10])}
        elif isinstance(v, str) and re.match(r"\d{4}-\d\d$", v):
            allowed |= {2027, int(v[5:7])}
        elif isinstance(v, str) and re.match(r"\d\d:\d\d", v):
            h = int(v[:2])
            allowed |= {h, h % 12 or 12, 0}
    allowed |= {int(x) for x in re.findall(r"\d+(?:\.\d+)?", item) for x in [float(x)]}
    tn = re.sub(r"\b[45]g\b", " ", t)
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", tn)]
    nums += [_NUMW[w] for w in re.findall(r"\b(" + "|".join(_NUMW) + r")\b", t)]
    for x in nums:
        if x in allowed or int(x) in allowed or x in (3.5,) and n["domain"] == "products" and "headphone_jack" in used:
            continue
        if x in (1, 2) and re.search(r"\b(2-in-1|in-1)\b", t):
            continue
        probs.append(f"stray number {x:g}")
        break
    return probs


def ingest_verify(rnd):
    out = {x["id"]: x for x in jload(IO / f"verify_r{rnd}.out.jsonl")}
    stats = collections.Counter()
    for split in SPLITS:
        docs = jload(WORK / split / "docs.jsonl")
        for d in docs:
            o = out.get("doc:" + d["rid"])
            if not o or d["status"] != "pending_verify":
                continue
            j = parse_json(o["text"])
            if j is None:
                d["status"], d["problems"] = "verify_fail", ["verifier output unparsable"]
                stats["doc_unparsable"] += 1
                continue
            ok = bool(j.get("pass")) and not j.get("missing") and not j.get("wrong") and not j.get("invented") \
                and j.get("correction_ok", True) is not False
            d["verifier"] = j
            if ok:
                d["status"] = "ok"
                stats["doc_ok"] += 1
            else:
                d["status"] = "verify_fail"
                d["problems"] = [f"{k}: {v}" for k in ("missing", "wrong", "invented") for v in (j.get(k) or [])]
                if j.get("correction_ok") is False:
                    d["problems"].append("correction not worded as a correction with both values"
                                         if "CORRECTION" in "" else "correction handling wrong")
                stats["doc_fail"] += 1
        jdump(WORK / split / "docs.jsonl", docs)
        docs_by = {d["rid"]: d for d in docs}
        needs = {n["qid"]: n for n in jload(WORK / split / "needs.jsonl")}
        qs = jload(WORK / split / "queries.jsonl")
        for q in qs:
            o = out.get("q:" + q["qid"])
            if not o or q["status"] not in ("pending_verify", "reverify") or q["round"] != rnd:
                continue
            j = parse_json(o["text"])
            n = needs[q["qid"]]
            ok = bool(j and j.get("pass") and j.get("item_ok", True) and j.get("requirements_ok", True)
                      and j.get("no_extra", True) and j.get("no_names", True))
            q["verifier"] = j
            tgt = docs_by.get(n["target"])
            ov, hit = overlap(q["text"], tgt["text"]) if tgt else (0.0, [])
            q["overlap"] = round(ov, 3)
            filler = re.search(r"\b(any one|anything (that )?works|will do|no details|whatever|any (kind|type) is fine|"
                               r"doesn'?t matter|no (other )?(specific )?(requirements?|preferences?))\b", q["text"].lower())
            q["code_extra"] = extra_constraints(n, q["text"])
            if q["code_extra"]:
                ok = False
                stats["q_code_extra"] += 1
            if not ok:
                q["status"] = "verify_fail"
                stats["q_verify_fail"] += 1
            elif filler:
                q["status"] = "style_fail"
                stats["q_style_fail"] += 1
            elif ov > 0.6:
                q["status"] = "overlap_fail"
                nb = {t for nbh in S.NEIGHBOURHOODS for t in toks(nbh)}
                q["avoid"] = [w for w in hit if not w.isdigit() and w not in {m.lower() for m in S.MONTHS}
                              and w not in {w_.lower() for w_ in S.WEEKDAYS} and w not in nb][:12]
                stats["q_overlap_fail"] += 1
            else:
                q["status"] = "ok"
                stats["q_ok"] += 1
        jdump(WORK / split / "queries.jsonl", qs)
    print(dict(stats))


# ============================================================================================== status
def status():
    for split in SPLITS:
        d = collections.Counter(x["status"] for x in jload(WORK / split / "docs.jsonl"))
        q = collections.Counter(x["status"] for x in jload(WORK / split / "queries.jsonl"))
        print(split, "docs", dict(d), "queries", dict(q))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--round", type=int, default=1)
    a = ap.parse_args()
    {"plan": plan, "status": status}.get(a.cmd, lambda: None)() if a.cmd in ("plan", "status") else {
        "prompts-docs": prompts_docs, "prompts-queries": prompts_queries, "ingest": ingest,
        "prompts-verify": prompts_verify, "ingest-verify": ingest_verify, "plan-extra": plan_extra}[a.cmd](a.round)
