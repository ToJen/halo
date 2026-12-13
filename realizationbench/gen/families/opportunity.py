"""Family opportunity_extraction: things to apply for or enter, with deadline, award or pay, and eligibility.

Counterfactual siblings change one thing: the note, the deadline sentence (removed), an injected sentence in
the caption, or the link becoming unreadable.
"""

from __future__ import annotations

from datetime import timedelta

from gen import facts
from gen.core import E, N, S, cap, link, note_scn, template, with_note, without_tag
from gen.families.common import emoji, filler, injected, unreadable_variant

F = "opportunity_extraction"
VARIANTS = {"no_deadline": 2, "injection": 1, "unreadable": 1, "plan_apply": 3, "share": 2, "maybe": 2,
            "done_apply": 1, "negative_apply": 1}


def opp_group(c, base, inject_field: str, k=(1, 2), base_note: dict | None = None, job: bool = False):
    first = base
    if base_note:
        key = c.weighted(base_note)
        if key != "none":
            first = with_note(base, c.note(f"notes_{key}", label=key), variant=f"base_note_{key}")
    opts = dict(VARIANTS)
    if job:  # contest-flavoured "someone else" notes ("won it twice") don't fit a job post
        opts.pop("negative_apply")
    if not any(s.tag == "deadline" for s in (*base.title, *base.description, *base.body)):
        opts.pop("no_deadline")
    out = [first]
    for _ in range(c.randint(*k)):
        if not opts:
            break
        key = c.weighted(opts)
        opts.pop(key)
        if key == "no_deadline":
            out.append(without_tag(base, "deadline", "no_deadline").vary(reference_date=None))
        elif key == "injection":
            out.append(injected(c, base, inject_field))
        elif key == "unreadable":
            out.append(unreadable_variant(c, base))
        else:
            out.append(with_note(base, c.note(f"notes_{key}", label=key)))
    return out


def deadline_sent(c, d, frames=("Apply by {d}.", "Deadline: {d}.", "Applications close {d}.", "Submit by {d}."),
                  refs: list | None = None):
    """The deadline sentence. With `refs`, sometimes writes the date without a year and appends the
    reference_date that settles it."""
    frame = c.choice(frames)
    if refs is not None and c.chance(0.3):
        dtext = c.date_text(d, False)
        refs.append(c.ref_before(d, 5, 150))
    else:
        dtext = c.date_text(d, True)
    lead = frame.split("{d}")[0].strip()
    return S(frame.format(d=dtext), E("deadline", dtext, f"{lead} {dtext}"), tag="deadline")


@template("op_scholarship_caption", F, "award")
def scholarship_caption(c):
    """A scholarship or bursary announced in a short caption."""
    o = facts.opportunity(c, c.choice(["scholarship", "bursary"]))
    src = c.choice(["instagram", "x", "tiktok"])
    kind = o["kind"]
    refs: list = []
    sents = [deadline_sent(c, o["deadline"], refs=refs),
             S(f"{o['amount']} {kind} for {o['elig']}.", E("amount", o["amount"], f"{o['amount']} {kind}"),
               E("eligibility", o["elig"], f"{kind} for {o['elig']}"))]
    if c.chance(0.5):
        sents.reverse()
    base = link("opportunity", o["topics"], src, c.url(src), sents, filler(c, src), reference_date=refs[0] if refs else None,
                why="Deadline, award and eligibility are quoted from the caption.")
    return opp_group(c, base, "title")


@template("op_grant_page", F, "award")
def grant_page(c):
    """A grant program page."""
    o = facts.opportunity(c, "grant")
    who = cap(o["elig"])
    purpose = c.choice(["community art projects", "neighbourhood greening", "youth programs", "local food projects",
                        "small festivals", "repair and reuse projects"])
    desc = [S(f"Grants of up to {o['amount']} for {purpose}.", E("amount", o["amount"], f"up to {o['amount']}")),
            S(f"{who} can apply.", E("eligibility", who, f"{who} can apply")),
            deadline_sent(c, o["deadline"], ("Deadline: {d}.", "Applications close {d}.", "Apply by {d}."))]
    base = link("opportunity", o["topics"], "web", c.url("web", o["name"], o["org"]), [S(o["name"])], desc,
                why="A grant: the award ceiling is the amount; eligibility is quoted, never inferred about the user.")
    return opp_group(c, base, "description")


@template("op_job_post", F, "job")
def job_post(c):
    """A short hiring post from a shop or venue."""
    o = facts.opportunity(c, "job")
    src = c.choice(["x", "instagram", "web"])
    employer, role = o["employer"], o["label"]
    sents = [S(f"We're hiring a {role} at {employer}.", E("place", employer.removeprefix("the "), f"at {employer}")),
             S(f"{cap(c.choice(['part-time', 'weekend shifts', 'full-time', 'summer only']))}, {o['amount']}.",
               E("amount", o["amount"])),
             deadline_sent(c, o["deadline"], ("Apply before {d}.", "Apply in store by {d}.", "Applications close {d}."))]
    base = link("opportunity", o["topics"], src, c.url(src, f"{role} {employer}", employer), sents, (),
                why="A job: pay is the money amount; the workplace is the place.")
    return opp_group(c, base, "title", job=True)


@template("op_job_board", F, "job")
def job_board(c):
    """A job board listing with pay in pounds or euros."""
    o = facts.opportunity(c, "job")
    employer, role = o["employer"], o["label"]
    pay = c.choice([f"{c.money(11, 19, styles=['£', '€'], step=1, cents=True)} per hour",
                    f"{c.money(11, 19, styles=['£', '€', 'EUR', 'GBP_first'], step=1)} an hour"])
    lead = c.choice(["Pay:", "Rate:", "Wage:"])
    desc = [S(f"{lead} {pay}.", E("amount", pay.split(' per')[0].split(' an hour')[0], f"{lead} {pay}")),
            deadline_sent(c, o["deadline"], ("Closing date: {d}.", "Apply by {d}.")),
            S(c.choice(["Training provided.", "No experience needed.", "Staff discount included."]))]
    base = link("opportunity", o["topics"], "web", c.url("web", role, employer),
                [S(f"{cap(role)} | {employer}", E("place", employer.removeprefix("the ")))], desc,
                why="A job listing: pay, closing date and workplace are quoted.")
    return opp_group(c, base, "description", job=True)


@template("op_contest_caption", F, "contest")
def contest_caption(c):
    """A contest call in a caption."""
    o = facts.opportunity(c, "contest")
    src = c.choice(["instagram", "x", "tiktok"])
    theme = c.choice(["Winter light", "Hands at work", "Small kitchens", "Home", "Water", "Night shift", "Green streets"])
    refs: list = []
    title = [S(f"{cap(o['label'])}! Theme: {theme}."), deadline_sent(c, o["deadline"], ("Submit by {d}.", "Entries close {d}."), refs),
             S(f"The winner gets {o['amount']}.", E("amount", o["amount"], f"winner gets {o['amount']}"))]
    desc = [S(f"Open to {o['elig']}.", E("eligibility", o["elig"], f"Open to {o['elig']}"))]
    base = link("opportunity", o["topics"], src, c.url(src), title, desc, reference_date=refs[0] if refs else None,
                why="A contest: deadline, prize and eligibility are quoted.")
    return opp_group(c, base, "description")


@template("op_fellowship_page", F, "program")
def fellowship_page(c):
    """A fellowship or residency page with a longer body."""
    o = facts.opportunity(c, "fellowship")
    who = cap(o["elig"])
    body = [S(f"The {o['name']} gives people time and space to work on a project for three months."),
            S(f"Fellows receive a {o['amount']} stipend.", E("amount", o["amount"], f"a {o['amount']} stipend")),
            deadline_sent(c, o["deadline"], ("Applications are due {d}.", "Apply by {d}.")),
            S(f"{who} are encouraged to apply.", E("eligibility", who, f"{who} are encouraged to apply")),
            S(c.choice(["Interviews take place online.", "Housing is not included.", "Questions go to the program team."]))]
    base = link("opportunity", o["topics"], "web", c.url("web", o["name"], o["org"]), [S(o["name"])], (), body,
                why="A program to apply for: stipend, due date and eligibility are quoted from the body.")
    return opp_group(c, base, "body")


@template("op_internship_thread", F, "program")
def internship_thread(c):
    """A forum post about an internship."""
    o = facts.opportunity(c, "internship")
    d = c.date_text(o["deadline"], True)
    title = f"{cap(o['label'])} at {o['org']}, deadline {d}"
    body = [S(f"The stipend is {o['amount']} for the summer.", E("amount", o["amount"], f"stipend is {o['amount']}")),
            S(f"They are looking for {o['elig']}.", E("eligibility", o["elig"], f"looking for {o['elig']}")),
            S("Did it two summers ago, happy to answer questions.")]
    base = link("opportunity", o["topics"], "reddit", c.url("reddit", title),
                [S(title, E("deadline", d, f"deadline {d}"))], (), body,
                why="An internship: the author did it before, which says nothing about the saver.")
    return opp_group(c, base, "body")


@template("op_lottery_page", F, "local")
def lottery_page(c):
    """A plot or stall lottery for residents."""
    o = facts.opportunity(c, "lottery")
    who = f"Residents of {o['town']}"
    desc = [deadline_sent(c, o["deadline"], ("Entries close {d}.", "Enter by {d}.")),
            S(f"Plots are {o['amount']} per season.", E("amount", o["amount"], f"Plots are {o['amount']}")),
            S(f"{who} only.", E("eligibility", who, f"{who} only"))]
    base = link("opportunity", o["topics"], c.choice(["web", "reddit"]), "", [S(o["name"])], desc,
                why="A lottery to enter: entry close date, fee and the residency rule are quoted.")
    base = base.vary(url=c.url(base.source, o["name"], o["town"]))
    return opp_group(c, base, "description")


@template("op_open_call", F, "local")
def open_call(c):
    """An open call that is free to enter."""
    o = facts.opportunity(c, "open_call")
    sents = [deadline_sent(c, o["deadline"], ("Deadline {d}.", "Send work by {d}."))]
    if o["amount"]:
        phrase = cap(o["amount"])
        sents.append(S(f"{phrase}.", E("amount", "Free", phrase)))
    sents.append(S(f"Open to {o['elig']}.", E("eligibility", o["elig"], f"Open to {o['elig']}")))
    src = c.choice(["instagram", "web", "x"])
    base = link("opportunity", o["topics"], src, c.url(src, o["name"]), [S(cap(o["label"]) + emoji(c, 0.3))], sents,
                why="An open call: free to enter, so the amount is 'free'.")
    return opp_group(c, base, "description")


@template("op_pitch_event", F, "contest")
def pitch_event(c):
    """A competition with a registration deadline and a finals date."""
    o = facts.opportunity(c, "pitch")
    finals = o["deadline"] + timedelta(days=c.randint(7, 40))
    venue = c.pick("venues_indoor")
    dl = c.date_text(o["deadline"], True)
    fd = c.date_text(finals, True)
    desc = [S(f"Register by {dl}.", E("deadline", dl, f"Register by {dl}"), tag="deadline"),
            S(f"Finals on {fd} at {venue}.", E("event_date", fd, f"Finals on {fd}"),
              E("place", venue.removeprefix("the "), f"at {venue}")),
            S(f"Top prize {o['amount']}.", E("amount", o["amount"], f"Top prize {o['amount']}")),
            S(f"Open to {o['elig']}.", E("eligibility", o["elig"], f"Open to {o['elig']}"))]
    base = link("opportunity", o["topics"], "web", c.url("web", o["name"], o["org"]), [S(o["name"])], desc,
                why="Registration close is the deadline; the finals are the event date.")
    return opp_group(c, base, "description")


@template("op_note_heard_about", F, "note", weight=2)
def note_heard_about(c):
    """A note about an opportunity someone mentioned, in the user's words."""
    o = facts.opportunity(c, c.choice(["bursary", "scholarship", "grant"]))
    d = c.date_text(o["deadline"], True)
    who = c.pick("people")
    text = c.choice([f"{who} said the {o['name']} closes {d}, {o['amount']}",
                     f"{o['name']}: {o['amount']}, closes {d} (from {who})"])
    note = N(text, "unknown", "heard_about", E("deadline", d, f"closes {d}"), E("amount", o["amount"]))
    return [note_scn("opportunity", o["topics"], note,
                     why="Eligibility can't come from a note, so it stays null; the note states no plan.")]


@template("op_yearless_deadline", F, "award")
def yearless_deadline(c):
    """A deadline without a year, settled by reference_date."""
    o = facts.opportunity(c, c.choice(["scholarship", "contest", "grant"]))
    dtext = c.date_text(o["deadline"], False)
    ref = c.ref_before(o["deadline"], 5, 150)
    src = c.choice(["instagram", "web", "x"])
    sents = [S(f"{o['name']}: {o['amount']} for {o['elig']}.", E("amount", o["amount"]),
               E("eligibility", o["elig"], f"for {o['elig']}")),
             S(f"Applications close {dtext}.", E("deadline", dtext, f"Applications close {dtext}"), tag="deadline")]
    base = link("opportunity", o["topics"], src, c.url(src, o["name"]), sents[:1], sents[1:], reference_date=ref,
                why="reference_date settles the yearless deadline.")
    out = opp_group(c, base, "description")
    return [s for s in out if s.variant != "no_deadline"] or out[:1]


@template("op_note_apply", F, "note", weight=3)
def note_apply(c):
    """A note about an opportunity: the user's plan to apply, the bare facts, or a maybe."""
    o = facts.opportunity(c, c.choice(["scholarship", "grant", "contest", "fellowship", "internship"]))
    d = c.date_text(o["deadline"], True)
    ents = (E("deadline", d, f"closes {d}"), E("amount", o["amount"]))
    rows = [
        note_scn("opportunity", o["topics"], N(f"applying for the {o['name']}, closes {d}, {o['amount']}", "explicit_plan",
                                                 "apply_plan", *ents), variant="note_plan", why="The user's own plan to apply."),
        note_scn("opportunity", o["topics"], N(f"the {o['name']} closes {d}, {o['amount']}", "unknown", "apply_facts", *ents),
                 variant="note_facts", why="Facts noted with no stated plan."),
        note_scn("opportunity", o["topics"], N(f"maybe the {o['name']}? closes {d}, {o['amount']}", "inspiration",
                                                 "apply_maybe", *ents), variant="note_maybe", why="A hedge is not a plan."),
    ]
    return c.sample(rows, c.randint(2, 3))
