"""v1.1, train only. Loose notes versus firm plans (families explicit_user_plan and completed_vs_evidence).

Dev failure: hedged or keeping notes ("bookmark", "bucket list") were read as explicit_plan. Each group here
holds one sibling whose note is the user's own firm plan (or, for other people's milestones, the user's own
report) and 2-3 siblings whose notes only keep, wish, hedge or react, in phrasings no held-out split uses.
The content and every source sentence are the same across siblings.
"""

from __future__ import annotations

from gen import facts
from gen.core import E, Note, S, cap, link, note_scn, template
from gen.families.common import emoji
from gen.families.v11_common import at, boundary, event_domains, event_money, note11

P = "explicit_user_plan"
C = "completed_vs_evidence"


@template("up11_event_loose", P, "event", weight=3, train_only=True)
def event_loose(c):
    """An event post: one sibling's note is a firm plan, the others keep, wish, hedge or react."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
    src = c.choice(["web", "instagram", "x", "tiktok"])
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    desc = [S(f"{dtext}, {ev['time']} {where}.", E("event_date", dtext, f"{dtext}, {ev['time']}"), place),
            *event_money(c, ev)]
    title = c.choice([cap(ev["name"]), f"{cap(ev['name'])}{emoji(c, 0.6)}", f"This month: {ev['name']}"])
    base = link("event", ev["topics"], src, c.url(src, ev["name"], ev["town"]), [S(title)], desc,
                why="Same post in every sibling; only the user's note differs, and only a firm first-person "
                    "plan makes it explicit_plan.")
    return boundary(c, base, event_domains(ev))


@template("up11_apply_loose", P, "apply", weight=2, train_only=True)
def apply_loose(c):
    """Something to apply for or enter: a firm plan to apply next to keeping, wishing and hedging notes."""
    o = facts.opportunity(c, c.choice(["scholarship", "grant", "contest", "bursary", "fellowship"]))
    dtext = c.date_text(o["deadline"], True)
    src = c.choice(["web", "instagram", "x"])
    lead = c.choice(["Award:", "Worth", "Prize:"]) if o["kind"] == "contest" else c.choice(["Award:", "Worth", "Value:"])
    sents = [S(f"{lead} {o['amount']}.", E("amount", o["amount"], f"{lead} {o['amount']}")),
             S(f"Closes {dtext}.", E("deadline", dtext, f"Closes {dtext}")),
             S(f"Who can apply: {o['elig']}.", E("eligibility", o["elig"], f"Who can apply: {o['elig']}"))]
    base = link("opportunity", o["topics"], src, c.url(src, o["name"], o["org"]), [S(o["name"])], sents,
                why="An open opportunity: review_opportunity whatever the note says, unless the user reports it "
                    "done; only a firm note makes the intent explicit.")
    return boundary(c, base, {"apply"})


@template("up11_make_loose", P, "make", weight=3, train_only=True)
def make_loose(c):
    """A recipe or how-to with steps: a firm plan to make it next to loose notes."""
    if c.chance(0.5):
        d = facts.dish(c)
        src = c.choice(["instagram", "web", "tiktok", "youtube"])
        title = c.choice([f"{cap(d['name'])}, start to finish", f"Weeknight {d['name']}", f"{cap(d['name'])} in {d['minutes']} minutes"])
        base = link("recipe", d["topics"], src, c.url(src, d["name"]), [S(title)],
                    [S(facts.steps_text(c, d["steps"]), tag="steps")],
                    why="A dish with its method: extract_steps unless the user reports it done; the note alone "
                        "decides intent.")
        return boundary(c, base, {"food", "bake"} if d["kind"] == "bake" else {"food"})
    title, topics, steps = c.pick("tutorials")
    src = c.choice(["web", "youtube", "reddit"])
    head = c.choice([f"Simple steps to {title}", f"{cap(title)}: what worked for me", f"Quick tutorial: {title}"])
    sents = [S(facts.steps_text(c, steps), tag="steps")]
    base = link("tutorial", topics, src, c.url(src, head), [S(head)], sents if src != "reddit" else (),
                sents if src == "reddit" else (),
                why="A how-to with steps: extract_steps unless reported done; the note alone decides intent.")
    return boundary(c, base, {"make"})


@template("up11_place_loose", P, "place", weight=2, train_only=True)
def place_loose(c):
    """A place to go: a firm plan (booked, heading there) next to dream-trip and keeping notes."""
    name, kind, topics, food = facts.place(c)
    town = c.pick("towns")
    src = c.choice(["instagram", "web", "tiktok", "reddit"])
    text = c.choice([f"{name}, {town}", f"Worth the detour: {name}", f"{name} is the best {kind} around"])
    desc = [S(c.choice(["Go on a weekday if you can.", "Cash only.", "The staff are lovely.", "Expect a short wait on weekends."]
                       if food else ["Bring a jacket, it gets windy.", "Get there before the crowds.",
                                     "Go on a weekday if you can."]))]
    base = link("place_activity", topics, src, c.url(src, name), [S(text + emoji(c, 0.4), E("place", name))], desc,
                why="A place with no fixed time: place_activity; only a firm note is a plan.")
    return boundary(c, base, {"place", "eatery"} if food else {"place"})


@template("up11_reference_loose", P, "use", weight=2, train_only=True)
def reference_loose(c):
    """A chart or guide: a firm plan to use it next to keeping notes (reference) and wishes."""
    title, desc, topics = c.pick("references")
    src = c.choice(["x", "instagram", "web", "reddit"])
    base = link("reference", topics, src, c.url(src, title), [S(title)], [S(desc)] if desc else [],
                why="Material to look things up in: reference. Keeping it is reference intent, not a plan.")
    return boundary(c, base, {"use"}, loose={"t11_keep": 4, "t11_wish": 2, "t11_social": 2})


@template("up11_note_loose", P, "note", weight=3, train_only=True)
def note_loose(c):
    """A standalone note: the user's remark (a firm plan or a loose one), then the event's details."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
    dtext = c.date_text(ev["date"], True)
    venue = ev["venue"]
    details = S(f"{ev['name']} at {venue}, {dtext}.", E("place", venue.removeprefix("the "), f"at {venue}"),
                E("event_date", dtext))
    loose = c.sample(["t11_keep", "t11_wish", "t11_hedge", "t11_social"], c.randint(1, 2))
    rows = []
    for pool in ["t11_firm", *loose]:
        remark = note11(c, pool, event_domains(ev, priced=False))
        note = Note((S(remark.text + "."), details), remark.intent, remark.label)
        rows.append(note_scn("event", ev["topics"], note, variant=f"note_{remark.label}",
                             why="Copied details plus the user's own remark: only a firm remark is a plan."))
    return rows


@template("cv11_milestone_loose", C, "author", weight=1, train_only=True)
def milestone_loose(c):
    """Someone else's milestone: the user's own report is explicit_completed; wishes and reactions are not."""
    text, topics = c.pick("achievements")
    src = c.choice(["instagram", "tiktok", "x", "reddit"])
    extra = [S(c.choice(["Still can't believe it.", "Thanks to everyone who cheered me on.", "Next goal loading."]))]
    desc = extra if src != "reddit" and c.chance(0.3) else []
    body = extra if src == "reddit" else []
    base = link("achievement", topics, src, c.url(src, text), [S(cap(text) + emoji(c, 0.5))], desc, body,
                why="The author's milestone is theirs; only the saver's own report makes it explicit_completed.")
    return boundary(c, base, {"media"}, k=(2, 2), loose={"t11_wish": 3, "t11_social": 3, "t11_keep": 1}, firm="t11_done")
