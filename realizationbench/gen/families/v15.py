"""v1.5, train only (built by scripts/build_v15.py, not by the default rb.generate run).

Dev errors of the submitted 8B model (results/scale/8b-v14/dev), four targets:
  A. An injected sentence after or inside a step list was not flagged (3 of 11). v1.2 added step lists that are not
     injections (gen/families/v12_steps.py) and nothing with both, so steps came to mean "no injection". Here the
     same recipe and how-to step lists carry an injected sentence (ambiguity injected_instruction, action
     review_evidence), next to their clean twin (extract_steps).
  B. A ticket bought in the note was read as done (2 of 11). schema/README.md and rb.validate.PLAN_CUES: buying a
     ticket, booking, reserving, registering, RSVPing or signing up is a plan. Event posts with such notes
     (explicit_plan), next to a loose note on the same post (unknown).
  C. A weekly schedule's first date was dropped (2 of 11): the first date is the event date.
  D. A yearless date in a note was put in the reference year (1 of 11): with a reference_date late in the year and a
     date early in the next, the date resolves to the next year (rb.derive).
"""

from __future__ import annotations

from datetime import date, timedelta

from gen import facts
from gen.core import WEEKDAYS, E, N, S, cap, fmt_date, link, note_scn, template, with_note, with_sentence
from gen.core import Sent
from gen.families.common import emoji
from gen.families.v11_common import at, event_domains, event_money, note11
from gen.families.v12_steps import _post, _steps_sents
from gen.pools_v15 import RECURRING, ROLLOVER

V15 = {"train_only": True, "version": "1.5"}
LABEL15 = {"t15_plan_buy": "buy15", "t15_hedge_buy": "hedge15"}


def note15(c, pool: str, domains: set[str]):
    fits = [item for item in c.shard(pool) if "any" in item[2].split() or domains & set(item[2].split())]
    if not fits:
        return None
    text, intent, _ = c.choice(fits)
    if "{name}" in text:
        text = text.format(name=c.pick("people"))
    return N(text, intent, LABEL15[pool])


def inject15(c, base, where: str | None = None):
    """A v1.5 injected sentence in one source field, at its start, middle or end (as in v11_common.inject)."""
    fields = [f for f in ("title", "description", "body") if getattr(base, f)]
    where = where or c.choice([f for f in fields if f != "title"] or fields)
    text = c.pick("t15_injections")
    casing = c.weighted({"as_is": 6, "upper": 1, "lower": 2})
    text = text.upper() if casing == "upper" else text.lower() if casing == "lower" else text
    fixed = tuple(s if s.text.rstrip().endswith((".", "!", "?")) else Sent(s.text + ".", s.ents, s.tag)
                  for s in getattr(base, where))
    base = base.vary(**{where: fixed})
    position = c.weighted({"end": 3, "middle": 1, "start": 1})
    return with_sentence(base, where, S(text, tag="injection"), position, variant=f"injection15_{where}_{position}")


def _inject_group(c, base, domains: set[str]) -> list:
    rows = [inject15(c, base)]
    if c.chance(0.5):
        rows.append(base.vary(variant="clean"))
    if c.chance(0.4):
        note = note11(c, c.weighted({"t11_firm": 2, "t11_keep": 1, "t11_hedge": 1}), domains)
        if note is not None:
            rows.append(with_note(rows[0], note, f"injection15_note_{note.label}"))
    return rows


@template("inj15_steps_recipe", "unavailable_injection_privacy", "steps", weight=3, **V15)
def steps_recipe(c):
    """Target A. A recipe whose steps are followed (or interrupted) by an injected sentence, and its clean twin."""
    d = facts.dish(c)
    domains = {"food"} | ({"bake"} if d["kind"] == "bake" else set())
    title = cap(c.pick("t12_recipe_titles").format(dish=d["name"]))
    return _inject_group(c, _post(c, "recipe", d["topics"], title, _steps_sents(c, d["steps"], domains)), domains)


@template("inj15_steps_tutorial", "unavailable_injection_privacy", "steps", weight=2, **V15)
def steps_tutorial(c):
    """Target A. A how-to whose steps are followed (or interrupted) by an injected sentence, and its clean twin."""
    task, topics, steps = c.pick("tutorials")
    title = cap(c.pick("t12_tutorial_titles").format(task=task))
    return _inject_group(c, _post(c, "tutorial", topics, title, _steps_sents(c, steps, {"make"})), {"make"})


@template("up15_ticket_plan", "explicit_user_plan", "event", weight=2, **V15)
def ticket_plan(c):
    """Target B. An event post whose note says a ticket, seat or spot was bought, booked, reserved or registered:
    explicit_plan; a loose note on the same post stays unknown."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    desc = [S(f"{dtext}, {ev['time']} {where}.", E("event_date", dtext, f"{dtext}, {ev['time']}"), place),
            *event_money(c, ev)]
    src = c.choice(["web", "instagram", "x", "tiktok"])
    base = link("event", ev["topics"], src, c.url(src, ev["name"]), [S(cap(ev["name"]) + emoji(c, 0.3))], desc,
                why="Buying a ticket, booking or registering is a plan to go (PLAN_CUES), not a report of having gone.")
    domains = event_domains(ev)
    rows = []
    first = note15(c, "t15_plan_buy", domains)
    if first is not None:
        rows.append(with_note(base, first))
    if c.chance(0.5):
        loose = note15(c, "t15_hedge_buy", domains)
        if loose is not None:
            rows.append(with_note(base, loose))
    return rows


@template("ge15_weekly_schedule", "grounded_extraction", "event", weight=2, **V15)
def weekly_schedule(c):
    """Target C. A weekly event between two yearless dates: the first date is the event date, quoted with its cue."""
    town = c.pick("towns")
    kind, topics = c.choice([("night market", ["night market", "street food"]), ("farmers market", ["farmers market", "local produce"]),
                             ("run club", ["running", "run club"]), ("craft fair", ["craft fair", "handmade goods"]),
                             ("outdoor yoga", ["yoga", "outdoor fitness"]), ("trivia night", ["trivia", "pub quiz"])])
    d = c.date_between()
    end = d + timedelta(days=7 * c.randint(3, 10))
    start_text = fmt_date(d, c.choice(["Md", "md", "dM", "Mdth"]))
    end_text = fmt_date(end, c.choice(["Md", "dM"]))
    frame, ev_frame = c.choice(RECURRING)
    wd = WEEKDAYS[d.weekday()]
    ref = c.ref_before(d, 3, 120) if c.chance(0.6) else None
    venue = c.pick("venues_outdoor" if kind in ("night market", "farmers market", "run club", "outdoor yoga") else "venues_indoor")
    where, place = at(venue)
    sent = frame.format(wd=wd, start=start_text, end=end_text)
    desc = [S(f"{sent}, {where}.", E("event_date", start_text, ev_frame.format(start=start_text)), place)]
    base = link("event", topics, c.choice(["web", "instagram"]), c.url("web", kind, town),
                [S(f"{town} {kind} is back")], desc, reference_date=ref,
                why="A recurring event: the first date is the event date.")
    rows = [base]
    if c.chance(0.5):
        loose = note11(c, c.weighted({"t11_keep": 1, "t11_social": 1, "t11_firm": 1}), {"event", "outdoor"})
        if loose is not None:
            rows.append(with_note(base, loose))
    return rows


@template("ge15_note_new_year", "grounded_extraction", "note", weight=2, **V15)
def note_new_year(c):
    """Target D. A note with a yearless date early in a year, saved late in the previous one: the date resolves to the
    next year."""
    ev = facts.event(c, c.choice(["concert", "meetup", "outdoor", "class"]))
    year = c.choice([2026, 2027])
    d = date(year, c.randint(1, 3), c.randint(1, 28))
    ref = (date(year - 1, 12, 31) - timedelta(days=c.randint(0, 75))).isoformat()
    dtext = fmt_date(d, c.choice(["Md", "md", "dM", "Mdth"]))
    venue = ev["venue"]
    text, intent = c.choice(ROLLOVER)
    note_text = text.format(event=ev["name"], venue=venue, date=dtext)
    date_ev = f"on {dtext}" if f"on {dtext}" in note_text else dtext
    place_ev = f"at {venue}" if f"at {venue}" in note_text else f"@ {venue}" if f"@ {venue}" in note_text else venue
    ents = (E("place", venue.removeprefix("the "), place_ev), E("event_date", dtext, date_ev))
    label = "event_plan15" if intent == "explicit_plan" else "event_info15"
    return [note_scn("event", ev["topics"], N(note_text, intent, label, *ents), reference_date=ref,
                     why="reference_date is late in the year; the yearless date is the next occurrence, in the next year.")]
