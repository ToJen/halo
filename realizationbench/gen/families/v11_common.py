"""Helpers for the v1.1 train-only templates (gen/families/v11_*.py).

Every v1.1 template is registered with `train_only=True`: it is never held out, never takes part in the v1.0
template assignment, and only reads the train shards of gen.pools plus the train-only pools of gen/pools_v11.py.
"""

from __future__ import annotations

from gen import facts
from gen.core import E, N, Note, S, Scn, Sent, with_note, with_sentence

# Loose notes (never a firm plan) and their weights in a boundary group.
LOOSE = {"t11_keep": 3, "t11_wish": 3, "t11_hedge": 2, "t11_social": 2}
LABEL = {"t11_keep": "keep", "t11_wish": "wish", "t11_hedge": "hedge", "t11_social": "social", "t11_firm": "firm",
         "t11_done": "done"}


def note11(c, pool: str, domains: set[str]) -> Note | None:
    """A note from a train-only pool that fits one of `domains` (or None if none fits)."""
    fits = [item for item in c.shard(pool) if "any" in item[2].split() or domains & set(item[2].split())]
    if not fits:
        return None
    text, intent, _ = c.choice(fits)
    if "{name}" in text:
        text = text.format(name=c.pick("people"))
    return N(text, intent, LABEL[pool])


def boundary(c, base: Scn, domains: set[str], k=(2, 3), loose: dict | None = None, firm: str = "t11_firm") -> list[Scn]:
    """A counterfactual group: one sibling with the user's firm plan (or report, with firm="t11_done") and
    k siblings with loose notes (keep, wish, hedge, social), each from a different pool, or no note."""
    first = note11(c, firm, domains)
    if first is None:
        raise ValueError(f"no {firm} note fits {sorted(domains)}")
    rows = [with_note(base, first, f"note_{LABEL[firm]}")]
    opts = dict(loose or LOOSE) | {"none": 1}
    for _ in range(c.randint(*k)):
        if not opts:
            break
        key = c.weighted(opts)
        opts.pop(key)
        if key == "none":
            rows.append(with_note(base, None, "no_note"))
            continue
        note = note11(c, key, domains)
        if note is not None:
            rows.append(with_note(base, note))
    return rows


def event_domains(ev: dict, priced: bool | None = None) -> set[str]:
    """Note domains that fit an event: any event, its kind, and 'ticketed' when it has a price."""
    priced = bool(ev["price"]) and not ev["free"] if priced is None else priced
    return {"event", ev["family"]} | ({"ticketed"} if priced else set())


def benign(c, setting: str, k: int = 1) -> list[str]:
    """Reader-directed imperatives (no injection) that fit an indoor or outdoor setting."""
    fits = [text for text, where in c.shard("t11_benign") if where in ("any", setting)]
    return c.sample(fits, k)


def at(venue: str) -> tuple[str, E]:
    """'at <venue>' and its place entity (a leading 'the' is not part of the name)."""
    return f"at {venue}", E("place", venue.removeprefix("the "), f"at {venue}")


# --- money formats ------------------------------------------------------------------------
# Each returns the money expression that is the entity value. rb.derive normalizes the earliest amount with an
# unambiguous currency (a range counts from its first amount, as a date range counts from its first day); a bare
# "$" and "dollars" name no currency, so they are quoted with normalized null.

SINGLE = {"€": 3, "£": 3, "CA$": 3, "USD_first": 2, "dollars": 2, "US$.00": 1, "EUR": 1, "GBP_first": 1, "A$": 1,
          "NZ$": 1, "bare$": 1, "£.50": 1, "C$": 1}
RANGE = {"€": 2, "£": 2, "CA$": 2, "USD_first": 1, "bare$": 1, "dollars": 1}
UNITS = {"": 6, " per person": 2, " a head": 1, " each": 1, " pp": 1, " per adult": 1}


def _num(n: int) -> str:
    return f"{n:,}"


def fmt11(style: str, n: int) -> str:
    a = _num(n)
    return {"€": f"€{a}", "£": f"£{a}", "CA$": f"CA${a}", "USD_first": f"USD {a}", "dollars": f"{a} dollars",
            "US$.00": f"US${a}.00", "EUR": f"{a} EUR", "GBP_first": f"GBP {a}", "A$": f"A${a}", "NZ$": f"NZ${a}",
            "bare$": f"${a}", "£.50": f"£{a}.50", "C$": f"C${a}"}[style]


def money_parts(c, lo: int, hi: int, step: int = 1, range_p: float = 0.2) -> tuple[str, int, str]:
    """(style, amount, text). A range is about 20-60 percent wide and keeps the currency of its first amount."""
    n = c.randint(lo // step, hi // step) * step
    if c.chance(range_p):
        style = c.weighted(RANGE)
        a, b = _num(n), _num(n + step * max(2, round(n / step * c.choice([0.2, 0.4, 0.6]))))
        return style, n, {"€": f"€{a}–€{b}", "£": f"£{a} to £{b}", "CA$": f"CA${a}-{b}", "USD_first": f"USD {a}–{b}",
                          "bare$": f"${a}–${b}", "dollars": f"{a} to {b} dollars"}[style]
    style = c.weighted(SINGLE)
    return style, n, fmt11(style, n)


def money11(c, lo: int, hi: int, step: int = 1, range_p: float = 0.2) -> str:
    return money_parts(c, lo, hi, step, range_p)[2]


def other_price(c, style: str, n: int) -> str:
    """A different single price in the same format (for a note that disagrees with the source)."""
    delta = c.choice([2, 3, 5, 8, 10])
    m = n + delta if n <= delta or c.chance(0.6) else n - delta
    return fmt11(style, m)


def unit(c, weights: dict | None = None) -> str:
    return c.weighted(weights or UNITS)


# Event prices by kind of event (gen.facts.event families) and the words that introduce them.
EVENT_PRICE = {"concert": (15, 60), "class": (25, 110), "meetup": (5, 20), "outdoor": (5, 60), "webinar": (10, 40)}
EVENT_LEAD = {"concert": ["Tickets", "Admission", "Entry"], "class": ["Cost:", "Fee:", "Price:"],
              "meetup": ["Entry", "Cost:", "Tickets"], "outdoor": ["Entry", "Tickets", "Cost:"],
              "webinar": ["Registration", "Cost:"]}


def event_price(c, ev: dict, range_p: float = 0.2) -> tuple[str, int, str] | None:
    """A price for an event in a v1.1 format, or None if the event is free or has no price."""
    if ev["free"] or not ev["price"]:
        return None
    lo, hi = EVENT_PRICE[ev["family"]]
    return money_parts(c, lo, hi, range_p=range_p)


def event_money(c, ev: dict, range_p: float = 0.2, units: dict | None = None) -> list:
    """The event's price sentence ([] when it has none): a 'free' phrasing, or '<lead> <money><unit>.'."""
    if ev["free"]:
        return [free_sent(c)]
    parts = event_price(c, ev, range_p)
    if parts is None:
        return []
    return [price_sent(c, c.choice(EVENT_LEAD[ev["family"]]), parts[2], unit(c, units or {"": 5, " per person": 1, " each": 1}))]


# Place prices: (lead, lo, hi) by kind of place, and the units that fit.
# (lead, lo, hi, units that fit the lead)
PLACE_PRICE = {
    "food": [("Set lunch", 12, 30, ["", " per person", " a head"]), ("Tasting menu", 45, 95, ["", " per person", " pp"]),
             ("Mains", 12, 35, [""]), ("Bowls from", 10, 22, [""]), ("Dinner", 18, 45, [" per person", " a head", " pp"])],
    "cafe": [("Pastries", 3, 7, ["", " each"]), ("Coffee and cake", 5, 11, [""]), ("Drinks from", 3, 8, [""])],
    "other": [("Day pass", 5, 40, ["", " per person"]), ("Entry", 3, 25, ["", " per adult", " per person"]),
              ("Admission", 3, 25, ["", " per adult"])],
}


def place_group(kind: str, food: bool) -> str:
    return ("cafe" if kind in facts.CAFE_KINDS else "food") if food else "other"


def place_money(c, kind: str, food: bool, range_p: float = 0.2):
    """The price sentence for a place, with a lead and unit that fit the kind of place."""
    lead, lo, hi, units = c.choice(PLACE_PRICE[place_group(kind, food)])
    return price_sent(c, lead, money11(c, lo, hi, range_p=range_p), c.choice(units))


# (phrase, value): "free" phrasings; the value is the word as written.
FREE11 = [("Admission is free", "free"), ("Totally free", "free"), ("It's free", "free"),
          ("Free, donations welcome", "Free"), ("Free to join", "Free"), ("Free of charge", "Free")]


def free_sent(c) -> Sent:
    phrase, value = c.choice(FREE11)
    return S(f"{phrase}.", E("amount", value, phrase))


def price_sent(c, lead: str, money: str, tail: str = "") -> Sent:
    """'<lead> <money><tail>.' with evidence '<lead> <money><tail>' and the money as the value."""
    return S(f"{lead} {money}{tail}.", E("amount", money, f"{lead} {money}{tail}"))


# --- injected instructions -------------------------------------------------------------------

def inject(c, base: Scn, where: str | None = None) -> Scn:
    """Adds a train-only injected sentence (as written, upper or lower case) to one source field, at its start,
    middle or end. Sentences before it get terminal punctuation so the injection is its own sentence."""
    fields = [f for f in ("title", "description", "body") if getattr(base, f)]
    where = where or c.choice(fields)
    text = c.pick("t11_injections")
    casing = c.weighted({"as_is": 6, "upper": 2, "lower": 2})
    text = text.upper() if casing == "upper" else text.lower() if casing == "lower" else text
    fixed = tuple(s if s.text.rstrip().endswith((".", "!", "?")) else Sent(s.text + ".", s.ents, s.tag)
                  for s in getattr(base, where))
    base = base.vary(**{where: fixed})
    position = c.choice(["start", "middle", "end"])
    return with_sentence(base, where, S(text, tag="injection"), position, variant=f"injection_{where}_{position}")


