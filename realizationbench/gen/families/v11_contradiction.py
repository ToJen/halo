"""v1.1, train only. Contradictions and their hard negatives (family contradiction).

Dev failure: a note that disagreed with the source on a price ("Free admission" vs a price in the note) was
turned into an amount (0/6 contradiction rows passed). Here the user's note or a second source sentence
disagrees on a price, a date, a venue, a deadline or who may take part: that slot stays null, ambiguity is
conflicting_evidence and the action is review_evidence (schema/README.md). Siblings are hard negatives: the
note adds a detail or a missing slot, repeats the source's price, or mentions a price for something else;
none of them is a contradiction.
"""

from __future__ import annotations

import re
from datetime import timedelta

from gen import facts
from gen.core import WEEKDAYS, E, N, S, cap, link, template, with_note, without_tag
from gen.families.v11_common import EVENT_LEAD, EVENT_PRICE, at, event_price, free_sent, money11, note11, other_price, price_sent

F = "contradiction"
# Audiences tied to one activity (swimmers, riders, players...) would not fit an arbitrary event.
GEAR_WORDS = re.compile(r"swim|dog|rider|runner|player|volunteer|member")
WHY = "The note disagrees with the source on {slot}: that slot stays null and the conflict is flagged."


def _fill(c, frame: str, **kw) -> str:
    if "{name}" in frame:
        kw["name"] = c.pick("people")
    return frame.format(**kw)


def _hard_negatives(c, base, options: dict, k: tuple[int, int], src_price: str | None = None,
                    has_price: bool = True, has_place: bool = True, price_range: tuple[int, int] = (5, 40)) -> list:
    """Siblings that do not contradict the source."""
    opts = dict(options)
    if not has_price or src_price is None:
        opts.pop("agree", None)
    if has_price:
        opts.pop("add_price", None)
    if has_place:
        opts.pop("add_place", None)
    out = []
    for _ in range(c.randint(*k)):
        if not opts:
            break
        key = c.weighted(opts)
        opts.pop(key)
        if key == "none":
            out.append(with_note(base, None, "no_note"))
        elif key == "detail":
            out.append(with_note(base, N(c.pick("t11_add_detail"), "unknown", "adds_detail")))
        elif key == "detail_opp":
            out.append(with_note(base, N(c.pick("t11_add_detail_opp"), "unknown", "adds_detail")))
        elif key == "agree":
            text = _fill(c, c.pick("t11_agree_price"), p=src_price)
            out.append(with_note(base, N(text, "unknown", "agrees", E("amount", src_price))))
        elif key == "aside":
            text = _fill(c, c.pick("t11_aside_price"), p=money11(c, 2, 6, range_p=0))
            out.append(with_note(base, N(text, "unknown", "aside_price", tag="aside")))
        elif key == "add_price":
            frame, ev = c.pick("t11_add_price")
            p = money11(c, *price_range, range_p=0.15)
            name = c.pick("people")
            out.append(with_note(base, N(frame.format(p=p, name=name), "unknown", "adds_price",
                                         E("amount", p, ev.format(p=p, name=name)))))
        elif key == "add_place":
            venue = c.pick("venues_indoor")
            text = _fill(c, c.pick("t11_add_place"), v=venue)
            out.append(with_note(base, N(text, "unknown", "adds_place", E("place", venue.removeprefix("the "), f"at {venue}"))))
        elif key == "firm":
            out.append(with_note(base, note11(c, "t11_firm", {"apply"}), "note_firm"))
    return out


def _event(c, families=("concert", "class", "meetup", "outdoor")):
    ev = facts.event(c, c.choice(list(families)))
    src = c.choice(["web", "instagram", "x"])
    return ev, src, c.url(src, ev["name"], ev["town"])


@template("ct11_note_price", F, "price", weight=3, train_only=True)
def note_price(c):
    """The post gives a price or says free; the user's note gives a different price."""
    ev, src, url = _event(c)
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    parts = None if ev["free"] or c.chance(0.2) else event_price(c, {**ev, "price": True}, range_p=0)
    free = parts is None
    style, n, src_price = parts if parts else (None, None, None)
    money = free_sent(c) if free else price_sent(c, c.choice(EVENT_LEAD[ev["family"]]), src_price)
    base = link("event", ev["topics"], src, url, [S(cap(ev["name"]))],
                [S(f"{dtext} {where}.", E("event_date", dtext), place), money],
                conflict_slots=frozenset({"amount"}), why=WHY.format(slot="the price"))
    if free:
        text, intent = _fill(c, c.pick("t11_free_conflict"), p=money11(c, 3, 15, range_p=0)), "unknown"
    else:
        kind = c.weighted({"price": 5, "now_free": 2, "plan": 3})
        if kind == "price":
            text, intent = _fill(c, c.pick("t11_price_conflict"), p=other_price(c, style, n)), "unknown"
        elif kind == "now_free":
            text, intent = _fill(c, c.pick("t11_now_free_conflict")), "unknown"
        else:
            text, intent = _fill(c, c.pick("t11_price_conflict_plan"), p=other_price(c, style, n)), "explicit_plan"
    conflict = with_note(base, N(text, intent, "price_conflict", tag="conflict"), "note_conflict")
    return [conflict, *_hard_negatives(c, base, {"detail": 2, "agree": 2, "aside": 2, "none": 1}, (0, 1), src_price)]


@template("ct11_note_date", F, "date", weight=2, train_only=True)
def note_date(c):
    """The post gives a date; the user's note gives another date or weekday."""
    ev, src, url = _event(c)
    d = ev["date"]
    dtext = c.date_text(d, True)
    where, place = at(ev["venue"])
    has_price = c.chance(0.5) and (ev["price"] or ev["free"])
    desc = [S(f"{dtext} {where}.", E("event_date", dtext), place)]
    if has_price:
        desc.append(free_sent(c) if ev["free"] else price_sent(c, "Tickets", ev["price"]))
    base = link("event", ev["topics"], src, url, [S(cap(ev["name"]))], desc,
                conflict_slots=frozenset({"event_date"}), why=WHY.format(slot="the date"))
    if c.chance(0.4):
        other = WEEKDAYS[(d.weekday() + c.choice([1, 2, 3, 4, 5, 6])) % 7]
    else:
        other = c.date_text(d + timedelta(days=c.choice([1, 2, 7, -1, -7, 14])), c.chance(0.6))
    conflict = with_note(base, N(_fill(c, c.pick("t11_date_conflict"), d=other), "unknown", "date_conflict", tag="conflict"),
                         "note_conflict")
    return [conflict, *_hard_negatives(c, base, {"detail": 2, "add_price": 2, "none": 1}, (0, 1),
                                       has_price=bool(has_price), price_range=EVENT_PRICE[ev["family"]])]


@template("ct11_note_place", F, "place", weight=2, train_only=True)
def note_place(c):
    """The post names a venue; the user's note names another."""
    ev, src, url = _event(c, ("concert", "class", "meetup"))
    a, b = c.picks("venues_indoor", 2)
    dtext = c.date_text(ev["date"], True)
    where, place = at(a)
    desc = [S(f"{dtext} {where}.", E("event_date", dtext), place)]
    if ev["price"]:
        desc.append(price_sent(c, "Tickets", ev["price"]))
    base = link("event", ev["topics"], src, url, [S(cap(ev["name"]))], desc,
                conflict_slots=frozenset({"place"}), why=WHY.format(slot="the venue"))
    conflict = with_note(base, N(_fill(c, c.pick("t11_place_conflict"), v=b), "unknown", "place_conflict", tag="conflict"),
                         "note_conflict")
    return [conflict, *_hard_negatives(c, base, {"detail": 2, "none": 1, "add_price": 1}, (0, 1),
                                       has_price=bool(ev["price"]), price_range=EVENT_PRICE[ev["family"]])]


def _opportunity(c):
    o = facts.opportunity(c, c.choice(["scholarship", "grant", "contest", "bursary", "fellowship"]))
    dtext = c.date_text(o["deadline"], True)
    src = c.choice(["web", "instagram", "x", "reddit"])
    sents = [S(f"{o['amount']} for {o['elig']}.", E("amount", o["amount"]), E("eligibility", o["elig"], f"for {o['elig']}")),
             S(f"Applications due {dtext}.", E("deadline", dtext, f"Applications due {dtext}"))]
    return o, src, sents


@template("ct11_note_deadline", F, "deadline", weight=2, train_only=True)
def note_deadline(c):
    """An opportunity's deadline; the user's note gives a different one."""
    o, src, sents = _opportunity(c)
    base = link("opportunity", o["topics"], src, c.url(src, o["name"], o["org"]), [S(o["name"])], sents,
                conflict_slots=frozenset({"deadline"}), why=WHY.format(slot="the deadline"))
    other = c.date_text(o["deadline"] + timedelta(days=c.choice([-14, -7, -3, 3, 7, 21])), c.chance(0.7))
    conflict = with_note(base, N(_fill(c, c.pick("t11_deadline_conflict"), d=other), "unknown", "deadline_conflict",
                                 tag="conflict"), "note_conflict")
    return [conflict, *_hard_negatives(c, base, {"detail_opp": 2, "none": 1, "firm": 1}, (0, 1))]


@template("ct11_note_eligibility", F, "eligibility", weight=1, train_only=True)
def note_eligibility(c):
    """An opportunity says who may apply; the user's note says anyone can."""
    o, src, sents = _opportunity(c)
    base = link("opportunity", o["topics"], src, c.url(src, o["name"], o["org"]), [S(o["name"])], sents,
                conflict_slots=frozenset({"eligibility"}), why=WHY.format(slot="who may apply"))
    conflict = with_note(base, N(_fill(c, c.pick("t11_elig_conflict")), "unknown", "eligibility_conflict", tag="conflict"),
                         "note_conflict")
    return [conflict, *_hard_negatives(c, base, {"detail_opp": 2, "none": 1}, (0, 1))]


@template("ct11_source_free_vs_price", F, "price", weight=1, train_only=True)
def source_free_vs_price(c):
    """The description says free and the body gives a price (or the other way round)."""
    ev, src, url = _event(c, ("meetup", "outdoor", "concert"))
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    price = money11(c, *EVENT_PRICE[ev["family"]], range_p=0)
    if c.chance(0.5):
        stated = free_sent(c)
        clash = S(c.choice([f"Tickets cost {price} on the night.", f"Pay {price} when you arrive."]), tag="conflict")
    else:
        stated = price_sent(c, c.choice(["Tickets", "Entry"]), price)
        clash = S(c.choice(["No ticket needed, it's free.", "Entry is free for everyone."]), tag="conflict")
    body = [S(c.choice(["See you there!", "Bring a friend.", "Doors open early."])), clash]
    base = link("event", ev["topics"], src, url, [S(cap(ev["name"]))], [S(f"{dtext} {where}.", E("event_date", dtext), place), stated],
                body, conflict_slots=frozenset({"amount"}), why="The source contradicts itself on the price: amount stays null.")
    return [base, without_tag(base, "conflict", "no_conflict")] if c.chance(0.5) else [base]


@template("ct11_source_eligibility", F, "eligibility", weight=1, train_only=True)
def source_eligibility(c):
    """The post says who may take part, then says anyone can."""
    if c.chance(0.5):
        ev, src, url = _event(c, ("class", "outdoor", "meetup"))
        who = c.choice([a for a in c.shard("audience") if not GEAR_WORDS.search(a)])
        dtext = c.date_text(ev["date"], True)
        where, place = at(ev["venue"])
        desc = [S(f"{dtext} {where}.", E("event_date", dtext), place),
                S(f"Open to {who}.", E("eligibility", who, f"Open to {who}"))]
        base = link("event", ev["topics"], src, url, [S(cap(ev["name"]))], desc,
                    [S(c.pick("t11_source_elig_conflict"), tag="conflict")], conflict_slots=frozenset({"eligibility"}),
                    why="The source contradicts itself on who may take part: eligibility stays null.")
    else:
        o, src, sents = _opportunity(c)
        base = link("opportunity", o["topics"], src, c.url(src, o["name"], o["org"]), [S(o["name"])], sents,
                    [S(c.pick("t11_source_elig_conflict_opp"), tag="conflict")], conflict_slots=frozenset({"eligibility"}),
                    why="The source contradicts itself on who may apply: eligibility stays null.")
    return [base, without_tag(base, "conflict", "no_conflict")] if c.chance(0.5) else [base]


@template("ct11_adds_missing", F, "adds", weight=2, train_only=True)
def adds_missing(c):
    """Hard negatives: the source lacks a price or a venue and the note supplies it. Adding is not contradicting."""
    ev, src, url = _event(c, ("concert", "class", "meetup", "outdoor"))
    dtext = c.date_text(ev["date"], True)
    missing = c.choice(["price", "place"])
    if missing == "price":
        where, place = at(ev["venue"])
        desc = [S(f"{dtext} {where}.", E("event_date", dtext), place)]
    else:
        desc = [S(f"Happening {dtext}.", E("event_date", dtext, f"Happening {dtext}")),
                S(c.choice(["Location shared after sign-up.", "Venue to be announced."]))]
        if ev["price"]:
            desc.append(price_sent(c, "Tickets", ev["price"]))
    base = link("event", ev["topics"], src, url, [S(cap(ev["name"]))], desc,
                why="The note adds what the source leaves out; nothing disagrees, so it is grounded from the note.")
    opts = {"add_price": 3, "add_place": 3, "detail": 1, "none": 1}
    first = _hard_negatives(c, base, {"add_price" if missing == "price" else "add_place": 1}, (1, 1),
                            has_price=missing != "price", has_place=missing != "place", price_range=EVENT_PRICE[ev["family"]])
    rest = _hard_negatives(c, base, {k: v for k, v in opts.items() if not k.startswith("add")}, (0, 1))
    return first + rest
