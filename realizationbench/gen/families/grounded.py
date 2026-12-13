"""Family grounded_extraction: several entities per row, in many date, currency and layout conventions.

Dates come with a year, without a year plus a reference_date that settles them, or without either (quoted,
not normalized). Prices use codes, prefixed symbols, a bare $ (quoted, not normalized) or "free".
"""

from __future__ import annotations

from datetime import timedelta

from gen import facts, pools
from gen.core import MONTHS, WEEKDAYS, E, N, S, cap, fmt_date, link, note_scn, template
from gen.families.common import emoji, filler, group

F = "grounded_extraction"
VOLUNTEER_AUDIENCE = {"volunteers aged 15 and up", "anyone 16 or older", "adults 19 and over", "teens aged 13 to 17",
                      "families with kids under 10", "complete beginners", "first-time attendees", "adults of every fitness level"}
NOTE_OPTS = {"share": 3, "maybe": 3, "plan_event": 2, "reference": 1}
BASE_NOTE = {"none": 8, "share": 1, "maybe": 1}


def when(c, d, mode: str | None = None) -> tuple[str, str | None]:
    """A date's text and the reference_date it needs: with a year, yearless plus a settling reference_date,
    or yearless alone (stays unnormalized)."""
    mode = mode or c.weighted({"year": 5, "ref": 3, "bare": 2})
    if mode == "year":
        return c.date_text(d, True), None
    return c.date_text(d, False), (c.ref_before(d) if mode == "ref" else None)


def at(venue: str) -> tuple[str, "E"]:
    """'at <venue>' and its place entity (a leading 'the' is not part of the name)."""
    return f"at {venue}", E("place", venue.removeprefix("the "), f"at {venue}")


def money_sent(c, ev, lead: str = "Tickets") -> list:
    if ev["free"]:
        ph = cap(c.choice(pools.FREE_PHRASES))
        return [S(f"{ph}.", E("amount", "Free" if "Free" in ph else "free", ph))]
    if ev["price"]:
        return [S(f"{lead} {ev['price']}.", E("amount", ev["price"], f"{lead} {ev['price']}"))]
    return []


def elig_sent(c, ev) -> list:
    if not ev["elig"]:
        return []
    frame = c.choice(["Open to {e}.", "For {e}.", "Suitable for {e}."])
    lead = frame.split(" {e}")[0]
    return [S(frame.format(e=ev["elig"]), E("eligibility", ev["elig"], f"{lead} {ev['elig']}"))]


def _notes(c, base, done_ok: bool = False):
    opts = dict(NOTE_OPTS) | ({"done_event": 1} if done_ok and not base.reference_date else {})
    return group(c, base, opts, (0, 1), base_note=BASE_NOTE)


@template("ge_event_page", F, "event")
def event_page(c):
    """Event web page: date, time, venue, price and sometimes who may attend, in the description."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
    dtext, ref = when(c, ev["date"], c.weighted({"year": 6, "ref": 3, "bare": 1}))
    where, place = at(ev["venue"])
    desc = [S(f"{dtext}, {ev['time']} {where}.", E("event_date", dtext, f"{dtext}, {ev['time']}"), place),
            *money_sent(c, ev), *elig_sent(c, ev), *filler(c, "web")]
    base = link("event", ev["topics"], "web", c.url("web", ev["name"], ev["town"]), [S(cap(ev["name"]))], desc,
                reference_date=ref, why="An event page: every grounded detail is quoted from the description.")
    return _notes(c, base, done_ok=True)


@template("ge_event_caption_icons", F, "event")
def event_caption_icons(c):
    """Photo or video caption with icon-led details on one line."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
    src = c.choice(["instagram", "tiktok"])
    dtext, ref = when(c, ev["date"], c.weighted({"year": 2, "ref": 4, "bare": 4}))
    parts = [S(f"🗓 {dtext} ·", E("event_date", dtext, f"🗓 {dtext}")), S(f"⏰ {ev['time']} ·"),
             S(f"📍 {ev['venue']}", E("place", ev["venue"].removeprefix("the "), f"📍 {ev['venue']}"))]
    if ev["price"]:
        parts.append(S(f"· 🎟 {ev['price']}", E("amount", ev["price"], f"🎟 {ev['price']}")))
    elif ev["free"]:
        parts.append(S("· 🎟 free entry", E("amount", "free", "free entry")))
    base = link("event", ev["topics"], src, c.url(src), [S(f"{cap(ev['name'])}{emoji(c, 0.7)}")],
                [*parts, *filler(c, src)], reference_date=ref, why="Details sit in an icon list in the caption.")
    return _notes(c, base)


@template("ge_event_forum_post", F, "event")
def event_forum_post(c):
    """Forum post with the event details buried among chatty sentences."""
    ev = facts.event(c, c.choice(["meetup", "outdoor", "concert"]))
    dtext, ref = when(c, ev["date"], c.weighted({"year": 4, "ref": 3, "bare": 3}))
    where, place = at(ev["venue"])
    chat = c.sample(pools.CHATTER, 3)
    body = [S(chat[0]), S(f"It's on {dtext} {where}, starting at {ev['time']}.", E("event_date", dtext, f"on {dtext}"), place),
            S(chat[1]), *money_sent(c, ev, c.choice(["Entry is", "Tickets are"])), S(chat[2]), *filler(c, "reddit")]
    title = c.choice([f"{cap(ev['name'])} is happening again", f"Anyone going to the {ev['name']}?",
                      f"PSA: {ev['name']} is back"])
    base = link("event", ev["topics"], "reddit", c.url("reddit", title), [S(title)], (), body, reference_date=ref,
                why="The facts are in the middle of a chatty post body.")
    return _notes(c, base, done_ok=True)


@template("ge_event_dayfirst", F, "event")
def event_dayfirst(c):
    """Day-first dates, 24-hour times and euro or pound prices."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup"]))
    d = ev["date"]
    dtext = fmt_date(d, c.choice(["dMy", "WdMy"]))
    hour = c.choice(["19:00", "18:30", "20:00", "10:30", "14:00"])
    price = c.money(8, 45, styles=["€", "£", "EUR", "GBP_first"], step=1)
    where, place = at(ev["venue"])
    desc = [S(f"{dtext}, {hour}, {where}.", E("event_date", dtext, f"{dtext}, {hour}"), place),
            S(f"Tickets {price}.", E("amount", price, f"Tickets {price}")), *elig_sent(c, ev)]
    base = link("event", ev["topics"], "web", c.url("web", ev["name"], ev["town"]), [S(cap(ev["name"]))], desc,
                why="Day-first date and a currency-marked price: both normalized.")
    return _notes(c, base, done_ok=True)


@template("ge_event_pipe_listing", F, "event")
def event_pipe_listing(c):
    """A listing line with pipe separators and an ISO date."""
    ev = facts.event(c, c.choice(["concert", "meetup", "class"]))
    iso = ev["date"].isoformat()
    src = c.choice(["x", "web"])
    venue = ev["venue"]
    text = f"{cap(ev['name'])} | {iso} | {venue}"
    ents = [E("event_date", iso, f"| {iso}"), E("place", venue.removeprefix("the "), venue)]
    if ev["price"]:
        text += f" | {ev['price']}"
        ents.append(E("amount", ev["price"], f"| {ev['price']}"))
    base = link("event", ev["topics"], src, c.url(src, ev["name"], ev["town"]), [S(text, *ents)], (),
                why="An ISO date carries its year: normalized as written.")
    return _notes(c, base, done_ok=True)


@template("ge_event_relative_day", F, "event")
def event_relative_day(c):
    """A post that only says 'this Saturday' or 'tomorrow night': quoted, never resolved."""
    ev = facts.event(c, c.choice(["meetup", "outdoor", "concert"]))
    rel = c.choice(pools.RELATIVE_DATES)
    src = c.choice(["x", "instagram", "tiktok"])
    where, place = at(ev["venue"])
    title = [S(f"{cap(ev['name'])} {rel} {where}!", E("event_date", rel), place)]
    desc = money_sent(c, ev, "Entry")
    base = link("event", ev["topics"], src, c.url(src), title, desc,
                why="A relative day names no calendar date, so it is quoted and stays null.")
    return _notes(c, base)


@template("ge_event_register_by", F, "event")
def event_register_by(c):
    """Event with a registration deadline before the event day."""
    ev = facts.event(c, c.choice(["outdoor", "class"]))
    d = ev["date"]
    dl = d - timedelta(days=c.randint(3, 30))
    mode = c.weighted({"year": 6, "ref": 3})
    if mode == "year":
        dtext, dltext, ref = c.date_text(d, True), c.date_text(dl, True), None
    else:
        dtext, dltext = c.date_text(d, False), c.date_text(dl, False)
        ref = (dl - timedelta(days=c.randint(3, 100))).isoformat()
    lead = c.choice(["Register by", "Registration closes", "Sign-ups close"])
    where, place = at(ev["venue"])
    desc = [S(f"Event day: {dtext} {where}.", E("event_date", dtext, f"Event day: {dtext}"), place),
            S(f"{lead} {dltext}.", E("deadline", dltext, f"{lead} {dltext}")), *money_sent(c, ev, "Fee:"),
            *elig_sent(c, ev)]
    base = link("event", ev["topics"], "web", c.url("web", ev["name"], ev["town"]), [S(cap(ev["name"]))], desc,
                reference_date=ref, why="The registration close date is the deadline; the event day is the event date.")
    return _notes(c, base, done_ok=True)


@template("ge_class_series", F, "event")
def class_series(c):
    """A weekly class series: the first session is the event date."""
    craft, topics = c.choice(facts.CRAFTS)
    d = c.date_between()
    n = c.choice(["Four", "Six", "Eight"])
    wd = WEEKDAYS[d.weekday()]
    dtext, ref = when(c, d, c.weighted({"year": 6, "ref": 4}))
    venue = c.pick("venues_indoor")
    where, place = at(venue)
    price = c.money(60, 240, step=10)
    desc = [S(f"{n} {wd}s starting {dtext}, {where}.", E("event_date", dtext, f"starting {dtext}"), place),
            S(f"{price} for the series, materials included.", E("amount", price, f"{price} for the series"))]
    base = link("event", topics, c.choice(["web", "instagram"]), "", [S(f"{cap(craft)}: {n.lower()}-week course")], desc,
                reference_date=ref, why="A series starting on one date: the first session is the event date.")
    base = base.vary(url=c.url(base.source, craft))
    return _notes(c, base)


@template("ge_restaurant_page", F, "place")
def restaurant_page(c):
    """A restaurant or venue page with an address line and a price."""
    name, kind, topics, food = facts.place(c)
    town = c.pick("towns")
    if food and kind in facts.CAFE_KINDS:
        price = c.money(4, 16, styles=["CA$", "£", "€", "bare$", "$ CAD", "US$"], step=1)
        lead = c.choice(["Most items under", "Drinks from", "Pastries from"])
        hours = c.choice(["Open daily.", "Closed on Mondays.", "Walk-ins welcome.", "Laptop-friendly before noon."])
    elif food:
        price = c.money(12, 48, styles=["CA$", "£", "€", "bare$", "$ CAD", "US$"], step=1)
        lead = c.choice(["Mains from", "Set menu", "Lunch special", "Average plate"])
        hours = c.choice(["Open daily.", "Closed on Mondays.", "Walk-ins welcome.", "Bookings recommended."])
    else:
        price = c.money(5, 30, styles=["CA$", "£", "€", "bare$", "$ CAD", "US$"], step=1)
        lead = c.choice(["Day pass", "Entry", "Admission", "Parking"])
        hours = c.choice(["Open dawn to dusk.", "Open year-round.", "Busiest on weekends.", "Dogs welcome on leash."])
    desc = [S(f"{facts.address(c)}, {town}."), S(f"{lead} {price}.", E("amount", price, f"{lead} {price}")), S(hours)]
    title = S(f"{name} | {cap(kind)} in {town}", E("place", name))
    base = link("place_activity", topics, "web", c.url("web", name, name), [title], desc,
                why="A place to go with no fixed time: place_activity, with its name and price quoted.")
    return group(c, base, {"maybe": 3, "share": 2, "plan_place": 2, "done_place": 1, "reference": 1}, (0, 1), BASE_NOTE)


@template("ge_trail_report", F, "place")
def trail_report(c):
    """A trip report about a place, with distances and a fee."""
    name, kind, topics, _ = facts.place(c, food=False)
    km = c.choice(["4 km", "6.5 km", "9 km", "12 km", "3 miles", "7 miles"])
    fee = c.money(5, 25, styles=["CA$", "$ CAD", "bare$", "US$", "£"], step=1)
    body = [S(f"Spent the afternoon at {name}, about {km} round trip.", E("place", name, f"at {name}")),
            S(c.choice(["Mostly flat with one steep bit.", "Lots of shade.", "Bring water, there's none on site.",
                        "Busy before noon, quiet after."])),
            S(f"Parking is {fee} for the day.", E("amount", fee, f"Parking is {fee}")), *filler(c, "reddit")]
    title = c.choice([f"Trip report: {name}", f"{name} was worth the drive", f"Quick review of {name}"])
    base = link("place_activity", topics, "reddit", c.url("reddit", title), [S(title)], (), body,
                why="A trip report: the place is named in the body; the parking fee is the money amount.")
    return group(c, base, {"maybe": 3, "share": 2, "plan_place": 2, "done_place": 1}, (0, 1), BASE_NOTE)


@template("ge_product_listing", F, "product")
def product_listing(c):
    """A shop listing with a price written with a currency code."""
    product, topics, (lo, hi) = c.pick("products")
    brand = c.pick("brands")
    price = c.money(lo, hi, styles=["CAD_first", "CAD", "USD", "EUR", "GBP_first", "$ CAD", "US$", "bare$"], step=1,
                    cents=True)
    desc = [S(f"{price}.", E("amount", price)),
            S(c.choice(["Ships in 2 to 4 business days.", "In stock.", "Limited colours left.", "Two-year warranty."]))]
    base = link("other", topics, "web", c.url("web", product, brand), [S(f"{cap(product)} | {brand}")], desc,
                why="A product page fits no other category: other, with its price quoted.")
    return group(c, base, {"maybe": 3, "share": 3, "reference": 1}, (0, 1), BASE_NOTE)


@template("ge_volunteer_call", F, "event")
def volunteer_call(c):
    """A call for volunteers for one day, with an age rule."""
    ev = facts.event(c, "outdoor")
    dtext, ref = when(c, ev["date"], c.weighted({"year": 5, "ref": 3, "bare": 2}))
    fits = [a for a in c.shard("audience") if a in VOLUNTEER_AUDIENCE]
    elig = c.choice(fits) if fits else c.pick("audience")
    where, place = at(ev["venue"])
    src = c.choice(["web", "x", "instagram"])
    title = c.choice([f"Volunteers needed: {ev['name']}", f"Help out at the {ev['name']}"])
    desc = [S(f"Join us on {dtext} {where}.", E("event_date", dtext, f"on {dtext}"), place),
            S(f"Open to {elig}.", E("eligibility", elig, f"Open to {elig}")),
            S(c.choice(["Gloves and snacks provided.", "Sign in at the blue tent.", "No experience needed."]))]
    base = link("event", ["volunteering", ev["topics"][0]] if ev["topics"][0] != "volunteering" else ev["topics"], src,
                c.url(src, title), [S(title)], desc, reference_date=ref,
                why="A volunteering day: event date, place and who may take part are quoted.")
    return _notes(c, base)


@template("ge_online_session", F, "event")
def online_session(c):
    """An online session: a date and price, but no place."""
    ev = facts.event(c, "webinar")
    dtext, ref = when(c, ev["date"], c.weighted({"year": 6, "ref": 3, "bare": 1}))
    src = c.choice(["web", "youtube", "x"])
    desc = [S(f"Live online on {dtext} at {ev['time']}.", E("event_date", dtext, f"on {dtext}")),
            *money_sent(c, ev, "Registration"), S(c.choice(["The recording is sent afterwards.", "Bring your questions.",
                                                          "Captions available."]))]
    base = link("event", ev["topics"], src, c.url(src, ev["name"]), [S(ev["name"])], desc, reference_date=ref,
                why="An online event: no named place, so place is null.")
    return _notes(c, base)


@template("ge_note_copied_details", F, "note", weight=3)
def note_copied_details(c):
    """A note where the user copied an event's details, without saying what they will do."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
    dtext = c.date_text(ev["date"], True)
    venue = ev["venue"]
    parts = [f"{ev['name']} at {venue}", dtext]
    ents = [E("place", venue.removeprefix("the "), f"at {venue}"), E("event_date", dtext)]
    if ev["price"]:
        parts.append(ev["price"])
        ents.append(E("amount", ev["price"]))
    text = ", ".join(parts)
    note = N(text, "unknown", "copied_details", *ents)
    return [note_scn("event", ev["topics"], note, why="A note holding copied details only: no stated plan.")]


@template("ge_recurring_market", F, "event")
def recurring_market(c):
    """A weekly event running between two yearless dates."""
    town = c.pick("towns")
    kind, topics = c.choice([("night market", ["night market", "street food"]), ("farmers market", ["farmers market", "local produce"]),
                             ("makers market", ["makers market", "handmade goods"]), ("flea market", ["flea market", "vintage finds"])])
    d = c.date_between()
    end = d + timedelta(days=7 * c.randint(4, 12))
    wd = WEEKDAYS[d.weekday()]
    start_text = fmt_date(d, c.choice(["Md", "md", "dM"]))
    end_text = fmt_date(end, "Md")
    ref = c.ref_before(d, 3, 120) if c.chance(0.6) else None
    venue = c.pick("venues_outdoor")
    where, place = at(venue)
    desc = [S(f"Every {wd} from {start_text} to {end_text}, {where}.", E("event_date", start_text, f"from {start_text}"), place)]
    if c.chance(0.6):
        ph = cap(c.choice(pools.FREE_PHRASES))
        desc.append(S(f"{ph}.", E("amount", "Free" if "Free" in ph else "free", ph)))
    base = link("event", topics, "web", c.url("web", kind, town), [S(f"{town} {cap(kind)} returns")], desc,
                reference_date=ref, why="A recurring event: the first date is the event date.")
    return _notes(c, base)


@template("ge_numeric_date", F, "event")
def numeric_date(c):
    """A numeric day/month date that could be read two ways: quoted, never normalized."""
    ev = facts.event(c, c.choice(["meetup", "concert", "class"]))
    d = ev["date"]
    num = c.choice([f"{d.day:02d}/{d.month:02d}", f"{d.month}/{d.day}", f"{d.day:02d}.{d.month:02d}."])
    num = num.rstrip(".")
    src = c.choice(["instagram", "x", "tiktok"])
    where, place = at(ev["venue"])
    title = [S(f"{cap(ev['name'])} on {num} {where}{emoji(c)}", E("event_date", num, f"on {num}"), place)]
    base = link("event", ev["topics"], src, c.url(src), title, money_sent(c, ev, "Tickets"),
                why="A numeric date like 03/04 is ambiguous: quoted, not normalized.")
    return _notes(c, base)


@template("ge_date_range", F, "event")
def date_range(c):
    """A two- or three-day event written as a range: the first day counts."""
    d = c.date_between()
    if d.day > 26:
        d = d.replace(day=c.randint(1, 26))
    span = c.randint(1, 2)
    town = c.pick("towns")
    kind, topics = c.choice([("folk festival", ["folk festival", "live music"]), ("book fair", ["book fair", "books"]),
                             ("comic convention", ["comics", "fan convention"]), ("garden show", ["garden show", "gardening"]),
                             ("film festival", ["film festival", "movies"]), ("board game convention", ["board games", "game convention"])])
    rtext = f"{MONTHS[d.month - 1]} {d.day}-{d.day + span}, {d.year}"
    venue = c.pick("venues_outdoor" if "festival" in kind else "venues_indoor")
    where, place = at(venue)
    price = c.money(15, 120, step=5)
    desc = [S(f"{rtext} {where}.", E("event_date", rtext), place),
            S(f"Weekend passes {price}.", E("amount", price, f"Weekend passes {price}"))]
    base = link("event", topics, "web", c.url("web", kind, town), [S(f"{town} {cap(kind)}")], desc,
                why="A date range: the first day is normalized.")
    return _notes(c, base, done_ok=True)


@template("ge_ticket_tiers", F, "event")
def ticket_tiers(c):
    """Two ticket prices: the first one stated is the primary amount."""
    ev = facts.event(c, "concert")
    style = c.choice(["CA$", "$ CAD", "€", "£", "US$", "bare$"])
    p1 = c.randint(3, 9) * 5
    first, second = facts.money_text(p1, style), facts.money_text(p1 + 5, style)
    dtext, ref = when(c, ev["date"], c.weighted({"year": 6, "ref": 4}))
    where, place = at(ev["venue"])
    desc = [S(f"{dtext} {where}.", E("event_date", dtext), place),
            S(f"Tickets {first} in advance, {second} at the door.", E("amount", first, f"Tickets {first} in advance"))]
    base = link("event", ev["topics"], c.choice(["web", "instagram"]), "", [S(cap(ev["name"]))], desc, reference_date=ref,
                why="Two prices: the first stated (advance) is the primary amount.")
    base = base.vary(url=c.url(base.source, ev["name"], ev["town"]))
    return _notes(c, base, done_ok=True)


@template("ge_note_place_info", F, "note", weight=3)
def note_place_info(c):
    """A note with a place's address and price, with and without a hedge."""
    name, kind, topics, food = facts.place(c)
    if food and kind in facts.CAFE_KINDS:
        lead, price = c.choice(["drinks from", "most items under", "pastries from"]), c.money(4, 16, step=1)
    elif food:
        lead, price = c.choice(["mains from", "set menu", "lunch special"]), c.money(12, 48, step=1)
    else:
        lead, price = c.choice(["day pass", "entry", "parking"]), c.money(5, 30, step=1)
    addr = facts.address(c)
    info = f"{name}, {addr}, {lead} {price}"
    ents = (E("place", name), E("amount", price, f"{lead} {price}"))
    plain = note_scn("place_activity", topics, N(info, "unknown", "place_info", *ents),
                     why="Details the user wrote down, with no stated plan.")
    hedge = note_scn("place_activity", topics, N(f"want to try {info}", "inspiration", "place_hedge", *ents),
                     variant="note_hedge", why="Wanting to try is interest, not a plan.")
    return [plain, hedge] if c.chance(0.6) else [c.choice([plain, hedge])]


@template("ge_note_product_price", F, "note", weight=2)
def note_product_price(c):
    """A note recording a product and its price."""
    product, topics, (lo, hi) = c.pick("products")
    brand = c.pick("brands")
    price = c.money(lo, hi, step=1, cents=True)
    text = c.choice([f"{product} from {brand}, {price}", f"{brand} {product} was {price}"])
    rows = [note_scn("other", topics, N(text, "unknown", "price_info", E("amount", price)),
                     why="A product noted with its price: other, nothing to do.")]
    if c.chance(0.5):
        rows.append(note_scn("other", topics, N(f"{text}, for reference", "reference", "price_ref", E("amount", price)),
                             variant="note_reference", why="Kept to look up later: reference."))
    return rows


@template("ge_note_yearless", F, "note", weight=3)
def note_yearless(c):
    """A note with a yearless date that reference_date settles, with and without the user's plan."""
    ev = facts.event(c, c.choice(["concert", "meetup", "outdoor", "class"]))
    dtext = c.date_text(ev["date"], False, styles=["Md", "md", "dM", "Mdth"])
    ref = c.ref_before(ev["date"], 2, 120)
    venue = ev["venue"]
    ents = (E("place", venue.removeprefix("the "), f"at {venue}"), E("event_date", dtext, f"on {dtext}"))
    plain = note_scn("event", ev["topics"], N(f"{ev['name']} at {venue} on {dtext}", "unknown", "event_info", *ents),
                     reference_date=ref, why="reference_date settles the yearless date in the note.")
    plan = note_scn("event", ev["topics"], N(f"going to the {ev['name']} at {venue} on {dtext}", "explicit_plan", "event_plan", *ents),
                    reference_date=ref, variant="note_plan", why="The note states the user's plan for a future date.")
    return [plain, plan] if c.chance(0.6) else [c.choice([plain, plan])]
