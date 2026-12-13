"""v1.2, train only. Target C: amounts written as "a/an <amount> <noun>" (families opportunity_extraction and
grounded_extraction).

Dev errors of the Halo-trained model (results/halo-full/REPORT.md): when the source writes an amount as "a <amount>
<noun>" mid-sentence, the gold evidence is the whole noun phrase with its indefinite article and the model, never
having seen that in train, dropped the article. Train's only article case was the sentence-initial "The winner gets
$X" (evidence "winner gets $X"), a different construction that stays as it is. Here the source writes "comes with a
CA$3,000 grant", "take home an €800 prize", "an honorarium of £500" and the like on opportunity and event pages:
`evidence` is the article plus the amount and its noun (or "an <noun> of <amount>"), `value` is the money,
`normalized` follows rb/derive.py. The article follows how the amount is read aloud (v12_common.article_money).
"""

from __future__ import annotations

from gen import facts
from gen.core import E, S, cap, link, template
from gen.families.common import emoji
from gen.families.v11_common import EVENT_PRICE, at, event_domains
from gen.families.v12_common import V12, article_money, siblings

OPP_KINDS = {"grant": 3, "scholarship": 2, "bursary": 2, "contest": 3, "fellowship": 2, "internship": 1, "pitch": 1,
             "open_call": 1}
# (lo, hi, step) by kind of opportunity, overridden for nouns with their own scale
KIND_RANGE = {"grant": (500, 15000, 250), "scholarship": (500, 8000, 250), "bursary": (300, 4000, 100),
              "contest": (100, 5000, 50), "fellowship": (1000, 12000, 500), "internship": (1500, 4500, 100),
              "pitch": (500, 10000, 250), "open_call": (300, 5000, 100)}
NOUN_RANGE = {"travel grant": (200, 2000, 50), "materials grant": (100, 1500, 50), "living allowance": (600, 2500, 100),
              "production grant": (1000, 8000, 250), "equipment grant": (200, 3000, 50), "summer salary": (3000, 12000, 250),
              "commission": (500, 6000, 100), "artist fee": (300, 3000, 50), "honorarium": (150, 1500, 50),
              "allowance": (600, 2500, 100), "deposit": (10, 30, 1), "booking fee": (5, 15, 1),
              "suggested donation": (3, 20, 1), "donation": (3, 20, 1), "charge": (5, 40, 1), "drop-in fee": (10, 30, 1),
              "flat fee": (20, 80, 1), "race fee": (20, 80, 1), "day pass": (5, 40, 1), "wristband": (5, 25, 1)}
LOOSE_FIRST = {"none": 4, "t11_keep": 1, "t11_wish": 1, "t12_social": 1, "t12_keep": 1}
MORE = {"t11_firm": 3, "t11_hedge": 1, "t11_social": 1, "t12_social": 1, "t12_keep": 1}


def amount_sentence(c, kinds: set[str], np_pool: str, default: tuple[int, int, int]) -> S:
    """A sentence with "a/an <amount> <noun>" (or "an <noun> of <amount>") quoted whole as the amount evidence."""
    nps = [(f, n) for f, n, k in c.shard(np_pool) if kinds & set(k.split())]
    ofs = [(f, ev) for f, ev, k in c.shard("t12_amount_of") if kinds & set(k.split())]
    if ofs and c.chance(len(ofs) / (len(ofs) + 2 * len(nps))):
        frame, evidence = c.choice(ofs)
        noun = evidence.split()[1]
        _, money = article_money(c, *NOUN_RANGE.get(noun, default))
        return S(frame.format(money=money), E("amount", money, evidence.format(money=money)))
    frame, nouns = c.choice(nps)
    noun = c.choice(nouns.split("|"))
    art, money = article_money(c, *NOUN_RANGE.get(noun, default))
    np = f"{art} {money} {noun}"
    return S(frame.format(np=np), E("amount", money, np))


@template("op12_article_amount", "opportunity_extraction", "article_amount", weight=1, **V12)
def opp_article_amount(c):
    """Target C. A grant, award, prize, bursary, residency, internship or open call whose amount is written as
    "a/an <amount> <noun>": the evidence keeps the article; with a deadline and often eligibility."""
    kind = c.weighted(OPP_KINDS)
    o = facts.opportunity(c, kind)
    dtext = c.date_text(o["deadline"], True)
    frame, lead = c.pick("t12_deadline_frames")
    sents = [amount_sentence(c, {kind}, "t12_amount_np_opp", KIND_RANGE[kind]),
             S(frame.format(d=dtext), E("deadline", dtext, f"{lead} {dtext}"))]
    if c.chance(0.6):
        eframe, eev = c.pick("t12_eligibility_frames")
        sents.append(S(eframe.format(e=o["elig"]), E("eligibility", o["elig"], eev.format(e=o["elig"]))))
    if c.chance(0.4):
        sents = [sents[1], sents[0], *sents[2:]]
    src = c.choice(["web", "instagram", "x", "reddit"])
    body = src == "reddit"
    base = link("opportunity", o["topics"], src, c.url(src, o["name"], o["org"]), [S(o["name"])],
                () if body else sents, sents if body else (),
                why="An amount written as 'a/an <amount> <noun>' is quoted with its article and noun; the value is the "
                    "money alone.")
    return siblings(c, base, LOOSE_FIRST, MORE, {"apply"}, (0, 1))


@template("ge12_article_amount", "grounded_extraction", "article_amount", weight=1, **V12)
def event_article_amount(c):
    """Target C. A concert, class, meetup, market or race whose price is written as "a/an <amount> <noun>" (a cover
    charge, a drop-in fee, a suggested donation): the evidence keeps the article."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
    kinds = {ev["family"]} | ({"run"} if any(w in ev["name"] for w in ("run", "race", "marathon")) else set())
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    desc = [S(f"{dtext} {where}.", E("event_date", dtext), place),
            amount_sentence(c, kinds, "t12_amount_np_event", (*EVENT_PRICE[ev["family"]], 1))]
    src = c.choice(["web", "instagram", "x", "reddit"])
    base = link("event", ev["topics"], src, c.url(src, ev["name"], ev["town"]), [S(cap(ev["name"]) + emoji(c, 0.3))], desc,
                why="A price written as 'a/an <amount> <noun>' is quoted with its article and noun; the value is the "
                    "money alone.")
    return siblings(c, base, LOOSE_FIRST, MORE, event_domains(ev, priced=True), (0, 1))
