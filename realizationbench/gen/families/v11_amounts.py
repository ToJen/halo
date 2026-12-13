"""v1.1, train only. Money in many formats (family grounded_extraction).

Dev weak spot: amount had the lowest slot F1 (0.74). These rows vary the money format: €, £, CA$, C$, US$ with
".00", "USD 40", "40 EUR", "GBP 12", A$, NZ$, a bare $ and "40 dollars" (no unambiguous currency: quoted,
normalized null), ranges ("€20–€35", "£10 to £15", "CA$20-30"; normalized from the first amount, as a date range
is from its first day), per-person and per-unit prices, and new "free" phrasings. The span convention is the v1.0
one: `value` is the money expression (a whole range when there is one), `evidence` is the short lead before it
plus the money and any unit right after it ("Set lunch £14 per person").
"""

from __future__ import annotations

from gen import facts
from gen.core import E, N, S, cap, link, note_scn, template
from gen.families.common import emoji, filler, group
from gen.families.v11_common import PLACE_PRICE, UNITS, at, event_money, free_sent, money11, place_group, place_money, price_sent

F = "grounded_extraction"
NOTES = {"share": 3, "maybe": 3, "reference": 1, "plan_event": 1}
BASE_NOTE = {"none": 7, "share": 1, "maybe": 1}


@template("ge11_event_prices", F, "event", weight=3, train_only=True)
def event_prices(c):
    """An event listing whose price comes in one of many formats, or a new 'free' phrasing."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
    src = c.choice(["web", "instagram", "x", "reddit"])
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    money = event_money(c, ev, range_p=0.3, units=UNITS) or [free_sent(c)]
    desc = [S(f"{dtext} {where}.", E("event_date", dtext), place), *money, *filler(c, src)]
    base = link("event", ev["topics"], src, c.url(src, ev["name"], ev["town"]), [S(cap(ev["name"]) + emoji(c, 0.3))], desc,
                why="The price is quoted with its lead and unit; it is normalized only when the currency is unambiguous.")
    return group(c, base, NOTES, (0, 1), BASE_NOTE)


@template("ge11_place_prices", F, "place", weight=2, train_only=True)
def place_prices(c):
    """A place page with a per-person, per-day or ranged price."""
    name, kind, topics, food = facts.place(c)
    town = c.pick("towns")
    desc = [S(f"{facts.address(c)}, {town}."), place_money(c, kind, food, range_p=0.3),
            S(c.choice(["Open daily.", "Closed on Mondays.", "Walk-ins welcome.", "Book ahead on weekends."]))]
    base = link("place_activity", topics, "web", c.url("web", name, name), [S(f"{name} | {cap(kind)} in {town}", E("place", name))],
                desc, why="A place with its price: the money and its unit are quoted, the lead names what it buys.")
    return group(c, base, {"maybe": 3, "share": 2, "plan_place": 1, "reference": 1}, (0, 1), BASE_NOTE)


@template("ge11_class_prices", F, "event", weight=1, train_only=True)
def class_prices(c):
    """A workshop priced per session or per head."""
    craft, topics = c.choice(facts.CRAFTS)
    d = c.date_between()
    dtext = c.date_text(d, True)
    venue = c.pick("venues_indoor")
    where, place = at(venue)
    money = money11(c, 15, 120, range_p=0.15)
    tail = c.choice([" per session", " a head", " per person", ", materials included"])
    if tail.startswith(","):
        price = S(f"{money}{tail}.", E("amount", money))
    else:
        price = price_sent(c, c.choice(["Cost:", "Fee:", "Price:"]), money, tail)
    src = c.choice(["web", "instagram"])
    title = c.choice([f"{cap(craft)} workshop", f"Learn {craft}", f"{cap(craft)} for beginners"])
    base = link("event", topics, src, c.url(src, title), [S(title)],
                [S(f"Starts {dtext} {where}.", E("event_date", dtext, f"Starts {dtext}"), place), price],
                why="A class with its price per session or per head.")
    return group(c, base, NOTES, (0, 1), BASE_NOTE)


@template("ge11_note_prices", F, "note", weight=3, train_only=True)
def note_prices(c):
    """A note with a price in casual or formal money formats."""
    kind = c.choice(["place", "product", "event"])
    if kind == "place":
        name, pkind, topics, food = facts.place(c)
        lead, lo, hi, units = c.choice(PLACE_PRICE[place_group(pkind, food)])
        lead, money, tail = lead.lower(), money11(c, lo, hi, range_p=0.25), c.choice(units)
        text = f"{name}: {lead} {money}{tail}, {c.choice(['cash only', 'book ahead', 'closed Mondays'])}"
        note = N(text, "unknown", "price_info", E("place", name), E("amount", money, f"{lead} {money}{tail}"))
        return [note_scn("place_activity", topics, note, why="Details the user wrote down: place and price, no stated plan.")]
    if kind == "product":
        product, topics, (lo, hi) = c.pick("products")
        brand = c.pick("brands")
        money = money11(c, lo, hi, range_p=0)
        text = c.choice([f"{product} from {brand}, {money}", f"{brand} {product}: {money} with shipping"])
        note = N(text, "unknown", "price_info", E("amount", money))
        return [note_scn("other", topics, note, why="A product noted with its price: other, nothing to do.")]
    ev = facts.event(c, c.choice(["concert", "class"]))
    money = money11(c, *({"concert": (15, 60), "class": (25, 110)}[ev["family"]]), range_p=0.25)
    dtext = c.date_text(ev["date"], True)
    venue = ev["venue"]
    tail = c.choice([" each", " per person", ""])
    text = f"{ev['name']} at {venue}, {dtext}, tickets {money}{tail}"
    note = N(text, "unknown", "price_info", E("place", venue.removeprefix("the "), f"at {venue}"), E("event_date", dtext),
             E("amount", money, f"tickets {money}{tail}"))
    return [note_scn("event", ev["topics"], note, why="Copied event details with a price, no stated plan.")]
