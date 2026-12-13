"""Family contradiction: the input disagrees with itself.

The contested slot is left null (never guessed) and the row is flagged conflicting_evidence with
review_evidence. A sibling without the contradicting sentence or note shows the same slot grounded.
"""

from __future__ import annotations

from datetime import date, timedelta

from gen import facts
from gen.core import WEEKDAYS, E, N, S, cap, fmt_date, link, template, with_note, without_tag

F = "contradiction"


def at(venue: str):
    return f"at {venue}", E("place", venue.removeprefix("the "), f"at {venue}")


def with_clean(c, base, clean, p=0.45):
    return [base, clean] if c.chance(p) else [base]


@template("ct_note_price", F, "price")
def note_price(c):
    """The page says free; the user's note says it costs something now."""
    ev = facts.event(c, c.choice(["outdoor", "meetup"]))
    ev["free"] = True
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    phrase = cap(c.choice(["Free admission", "Free entry", "Entry is free"]))
    desc = [S(f"{dtext} {where}.", E("event_date", dtext), place),
            S(f"{phrase}.", E("amount", "Free" if "Free" in phrase else "free", phrase))]
    base = link("event", ev["topics"], "web", c.url("web", ev["name"], ev["town"]), [S(cap(ev["name"]))], desc,
                conflict_slots=frozenset({"amount"}), why="Page and note disagree on the price: amount stays null.")
    price = c.money(3, 15, styles=["bare$", "CA$", "£", "€"], step=1)
    frame = c.choice(["pretty sure it's {p} at the door now", "{n} said it costs {p} this year", "heard it's {p} now"])
    note = N(frame.format(p=price, n=c.pick("people")), "unknown", "price_conflict", tag="conflict")
    return with_clean(c, with_note(base, note, "note_conflict"), base.vary(variant="no_note_clean"))


@template("ct_two_prices", F, "price")
def two_prices(c):
    """Two different prices for the same ticket."""
    ev = facts.event(c, "concert")
    style = c.choice(["CA$", "$ CAD", "€", "£", "US$", "bare$"])
    p1 = c.randint(3, 10) * 5
    first, second = facts.money_text(p1, style), facts.money_text(p1 + c.choice([5, 10, 15]), style)
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    title = [S(f"{cap(ev['name'])}, tickets {first}", E("amount", first, f"tickets {first}"))]
    desc = [S(f"{dtext} {where}.", E("event_date", dtext), place),
            S(f"All tickets are {second} each.", tag="conflict")]
    base = link("event", ev["topics"], c.choice(["web", "instagram"]), "", title, desc,
                conflict_slots=frozenset({"amount"}), why="Title and description give different prices.")
    base = base.vary(url=c.url(base.source, ev["name"], ev["town"]))
    return with_clean(c, base, without_tag(base, "conflict", "no_conflict"))


@template("ct_weekday_body", F, "date")
def weekday_body(c):
    """The title gives a dated weekday; the body names a different weekday."""
    ev = facts.event(c, c.choice(["meetup", "concert"]))
    d = ev["date"]
    dtext = fmt_date(d, c.choice(["WMdy", "wmdy"]))
    other = WEEKDAYS[(d.weekday() + c.choice([1, 6])) % 7]
    venue = ev["venue"]
    title = [S(f"{cap(ev['name'])} this {dtext}", E("event_date", dtext, f"this {dtext}"))]
    body = [S(c.choice(["Bring a friend.", "First timers welcome."])),
            S(f"See you {other} at {venue}!", E("place", venue.removeprefix("the "), f"at {venue}"), tag="conflict")]
    base = link("event", ev["topics"], "reddit", c.url("reddit", ev["name"]), title, (), body,
                conflict_slots=frozenset({"event_date"}), why="The title says one weekday, the body another.")
    return [base]


@template("ct_two_dates", F, "date")
def two_dates(c):
    """The title and description give different dates."""
    ev = facts.event(c, c.choice(["class", "outdoor", "concert"]))
    d = ev["date"]
    d2 = d + timedelta(days=c.choice([1, 7, 14, -7]))
    t1, t2 = c.date_text(d, True), c.date_text(d2, True)
    where, place = at(ev["venue"])
    title = [S(f"{cap(ev['name'])}: {t1}", E("event_date", t1))]
    desc = [S(f"Join us on {t2} {where}.", place, tag="conflict")]
    base = link("event", ev["topics"], c.choice(["web", "instagram", "x"]), "", title, desc,
                conflict_slots=frozenset({"event_date"}), why="Two different dates for one event: event_date stays null.")
    base = base.vary(url=c.url(base.source, ev["name"]))
    return [base]


@template("ct_weekday_mismatch", F, "date")
def weekday_mismatch(c):
    """A date whose written weekday is wrong for that day."""
    ev = facts.event(c, c.choice(["meetup", "class", "outdoor"]))
    d = ev["date"]
    wrong = WEEKDAYS[(d.weekday() + c.randint(1, 6)) % 7]
    dtext = f"{wrong}, {fmt_date(d, 'Mdy')}"
    where, place = at(ev["venue"])
    desc = [S(f"{dtext}, {ev['time']}.", E("event_date", dtext), tag="conflict"), S(f"Meet {where}.", place)]
    base = link("event", ev["topics"], "web", c.url("web", ev["name"], ev["town"]), [S(cap(ev["name"]))], desc,
                conflict_slots=frozenset({"event_date"}), why="The weekday contradicts the date: event_date stays null.")
    return [base]


@template("ct_note_moved", F, "note")
def note_moved(c):
    """The page gives a date; the user's note says it moved."""
    ev = facts.event(c, c.choice(["meetup", "class", "outdoor", "concert"]))
    d = ev["date"]
    dtext = fmt_date(d, c.choice(["WMdy", "Mdy"]))
    where, place = at(ev["venue"])
    base = link("event", ev["topics"], c.choice(["web", "instagram"]), "", [S(cap(ev["name"]))],
                [S(f"{dtext} {where}.", E("event_date", dtext), place)],
                conflict_slots=frozenset({"event_date"}), why="Source and note disagree on the date.")
    base = base.vary(url=c.url(base.source, ev["name"]))
    moved = WEEKDAYS[(d.weekday() + 1) % 7]
    frame = c.choice([f"they moved it to {moved}", f"{c.pick('people')} says it's on {moved} now",
                      f"pretty sure this got pushed to {moved}"])
    note = N(frame, "unknown", "date_conflict", tag="conflict")
    return with_clean(c, with_note(base, note, "note_conflict"), base.vary(variant="no_note_clean"))


@template("ct_done_before_event", F, "timing")
def done_before_event(c):
    """The user reports finishing something that, per reference_date, has not happened yet."""
    ev = facts.event(c, c.choice(["outdoor", "concert", "class"]))
    d = ev["date"]
    ref = (d - timedelta(days=c.randint(10, 120))).isoformat()
    dtext = c.date_text(d, True)
    where, place = at(ev["venue"])
    base = link("event", ev["topics"], "web", c.url("web", ev["name"], ev["town"]), [S(cap(ev["name"]))],
                [S(f"{dtext} {where}.", E("event_date", dtext), place)], reference_date=ref,
                why="A completion claim about an event still ahead of reference_date: the self-report is kept "
                    "as intent and the timing conflict is flagged.")
    text, intent = c.pick("notes_done_event")
    text = text.format(name=c.pick("people")) if "{name}" in text else text
    return [with_note(base, N(text, intent, "done_event", tag="conflict"), "note_done_conflict")]


@template("ct_two_deadlines", F, "deadline")
def two_deadlines(c):
    """The caption and the FAQ give different deadlines."""
    o = facts.opportunity(c, c.choice(["scholarship", "grant", "contest", "fellowship"]))
    d = o["deadline"]
    d2 = d + timedelta(days=c.choice([3, 7, 14, 30]))
    t1, t2 = c.date_text(d, True), c.date_text(d2, True)
    title = [S(f"{o['name']}: apply by {t1}.", E("deadline", t1, f"apply by {t1}"))]
    body = [S(f"{o['amount']} for {o['elig']}.", E("amount", o["amount"]), E("eligibility", o["elig"], f"for {o['elig']}")),
            S(f"FAQ: applications close {t2}.", tag="conflict")]
    base = link("opportunity", o["topics"], c.choice(["web", "reddit"]), "", title, (), body,
                conflict_slots=frozenset({"deadline"}), why="Two deadlines: the slot stays null and the conflict is flagged.")
    base = base.vary(url=c.url(base.source, o["name"]))
    return with_clean(c, base, without_tag(base, "conflict", "no_conflict"))


@template("ct_two_venues", F, "place")
def two_venues(c):
    """The listing and the closing line name different venues."""
    ev = facts.event(c, c.choice(["meetup", "class", "concert"]))
    a, b = c.picks("venues_indoor", 2)
    dtext = c.date_text(ev["date"], True)
    desc = [S(f"{dtext} at {a}.", E("event_date", dtext), E("place", a.removeprefix("the "), f"at {a}")),
            S(f"Doors at {ev['time']}, see you all at {b}!", tag="conflict")]
    base = link("event", ev["topics"], c.choice(["web", "instagram"]), "", [S(cap(ev["name"]))], desc,
                conflict_slots=frozenset({"place"}), why="Two venues for one event: place stays null.")
    base = base.vary(url=c.url(base.source, ev["name"]))
    return with_clean(c, base, without_tag(base, "conflict", "no_conflict"))


@template("ct_note_self", F, "note")
def note_self(c):
    """A note that contradicts itself about the day."""
    ev = facts.event(c, c.choice(["class", "meetup", "concert"]))
    d = ev["date"]
    dtext = fmt_date(d, c.choice(["WMdy", "wmdy", "WdMy"]))
    other = WEEKDAYS[(d.weekday() + c.choice([1, 6])) % 7]
    venue = ev["venue"]
    from gen.core import Note, note_scn
    note = Note((S(f"{ev['name']} at {venue}, {dtext}.", E("event_date", dtext), E("place", venue.removeprefix("the "), f"at {venue}")),
                 S(f"Wait, the email said {other}?", tag="conflict")), "unknown", "self_conflict")
    return [note_scn("event", ev["topics"], note, conflict_slots=frozenset({"event_date"}),
                     why="The note gives two days: event_date stays null and the conflict is flagged.")]
