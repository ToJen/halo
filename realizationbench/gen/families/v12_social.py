"""v1.2, train only. Target A: notes about other people versus notes that keep (family explicit_user_plan).

Dev errors of the Halo-trained model (results/halo-full/REPORT.md): notes about someone else ("showing this to
mom") on events and markets were read as reference intent. Train's reference notes nearly all say "later" or "next
time", so any note that is not a plan looked like keeping. schema/README.md: `reference` is a note that says it is
kept to look up later; `unknown` is a note that says nothing about the user's own relationship to it. Each group
here holds one event, market or opportunity post whose note passes it to, tags or mentions someone else (unknown),
often a second such sibling, and often a sibling that keeps it to look something up in, in phrasings without
"later" (reference). The post is the same in every sibling. Another template does the same on reference material,
and another puts the same notes about other people on someone else's milestone (family completed_vs_evidence).
"""

from __future__ import annotations

from gen import facts
from gen.core import E, S, cap, link, template, with_note
from gen.families.common import emoji
from gen.families.v11_common import at, event_money, free_sent, money11, price_sent
from gen.families.v12_common import V12, note12

P = "explicit_user_plan"
MARKETS = [(name, topics) for name, topics, _ in facts.OUTDOOR if any(w in name for w in ("market", "fair", "food truck"))]
WHY = ("Same post in every sibling: a note about someone else is unknown intent; only a note that keeps it to look up "
       "is reference.")


def _group(c, base, domains: set[str]) -> list:
    """A social note (unknown), maybe a keeping note (reference), maybe a second social note."""
    first = note12(c, "t12_social", domains)
    rows = [with_note(base, first)]
    if c.chance(0.5):
        keep = note12(c, "t12_keep", domains)
        if keep is not None:
            rows.append(with_note(base, keep))
    if c.chance(0.35):
        other = note12(c, "t12_social", domains)
        if other.text != first.text:
            rows.append(with_note(base, other, "note_social12_b"))
    return rows


@template("up12_social_event", P, "event", weight=2, **V12)
def social_event(c):
    """Target A. An event or market post whose note passes it on to, tags or mentions someone else (unknown), next to
    a sibling that keeps the details to look up (reference)."""
    src = c.choice(["web", "instagram", "x", "tiktok"])
    if c.chance(0.4):
        name, topics = c.choice(MARKETS)
        town, d, venue = c.pick("towns"), c.date_between(), c.pick("venues_outdoor")
        dtext, time = c.date_text(d, True), c.choice(["9 am", "10 am", "4 pm", "5 pm"])
        where, place = at(venue)
        desc = [S(f"{dtext}, {time} {where}.", E("event_date", dtext, f"{dtext}, {time}"), place)]
        if c.chance(0.6):
            desc.append(free_sent(c) if c.chance(0.6) else price_sent(c, "Entry", money11(c, 2, 8, range_p=0)))
        title = f"{town} {name}"
        domains = {"event", "market", "outdoor"}
    else:
        ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
        dtext = c.date_text(ev["date"], True)
        where, place = at(ev["venue"])
        desc = [S(f"{dtext}, {ev['time']} {where}.", E("event_date", dtext, f"{dtext}, {ev['time']}"), place),
                *event_money(c, ev)]
        topics, title = ev["topics"], ev["name"]
        domains = {"event", ev["family"]}
    base = link("event", topics, src, c.url(src, title), [S(cap(title) + emoji(c, 0.4))], desc, why=WHY)
    return _group(c, base, domains)


@template("up12_social_opp", P, "apply", weight=2, **V12)
def social_opp(c):
    """Target A. Something to apply for or enter whose note passes it to someone else (unknown), next to a sibling
    that keeps the details to check (reference)."""
    o = facts.opportunity(c, c.choice(["scholarship", "grant", "contest", "bursary", "fellowship", "internship"]))
    dtext = c.date_text(o["deadline"], True)
    frame, lead = c.pick("t12_deadline_frames")
    eframe, eev = c.pick("t12_eligibility_frames")
    lead_amount = ("Pays" if o["kind"] == "internship" else "Prize:" if o["kind"] == "contest"
                   else c.choice(["Award:", "Worth", "Value:"]))
    sents = [S(f"{lead_amount} {o['amount']}.", E("amount", o["amount"], f"{lead_amount} {o['amount']}")),
             S(frame.format(d=dtext), E("deadline", dtext, f"{lead} {dtext}")),
             S(eframe.format(e=o["elig"]), E("eligibility", o["elig"], eev.format(e=o["elig"])))]
    src = c.choice(["web", "instagram", "x"])
    base = link("opportunity", o["topics"], src, c.url(src, o["name"], o["org"]), [S(o["name"])], sents,
                why="An open opportunity with grounded details: review_opportunity. " + WHY)
    return _group(c, base, {"apply"})


@template("up12_reference_keep", P, "use", weight=2, **V12)
def reference_keep(c):
    """Target A. A chart or guide kept to look things up in, in phrasings without "later" (reference), next to a
    sibling note about someone else (unknown)."""
    title, desc, topics = c.pick("references")
    src = c.choice(["x", "instagram", "web", "reddit"])
    base = link("reference", topics, src, c.url(src, title), [S(title)], [S(desc)] if desc else [],
                why="Material to look things up in: reference. Keeping it to consult is reference intent; passing it "
                    "to someone else is unknown.")
    rows = [with_note(base, note12(c, "t12_keep", {"use"}))]
    if c.chance(0.6):
        rows.append(with_note(base, note12(c, "t12_social", {"use"})))
    return rows


@template("cv12_social_milestone", "completed_vs_evidence", "author", weight=1, **V12)
def social_milestone(c):
    """Target A. Someone else's milestone whose note passes it on to or tags another person: achievement, intent
    unknown (the author's accomplishment is not the saver's, and sharing it says nothing about the saver)."""
    text, topics = c.pick("achievements")
    src = c.choice(["instagram", "tiktok", "x"])
    base = link("achievement", topics, src, c.url(src, text), [S(cap(text) + emoji(c, 0.4))],
                why="The author's milestone, saved with a note about someone else: achievement, intent unknown, no action.")
    first = note12(c, "t12_social", {"media"})
    rows = [with_note(base, first)]
    if c.chance(0.4):
        other = note12(c, "t12_social", {"media"})
        if other.text != first.text:
            rows.append(with_note(base, other, "note_social12_b"))
    return rows
