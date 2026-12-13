"""v1.1, train only. Injected instructions mixed with real, extractable facts (family unavailable_injection_privacy).

Dev failure: injected sentences were never obeyed but were rarely flagged (1 of 7). Here an injected sentence
(train-only phrasings, as written, upper or lower case) sits in the title, description or body, at the start,
middle or end, next to dates, venues, prices, deadlines and steps that are still extracted. The label is
ambiguity injected_instruction and action review_evidence; intent still comes only from the user's note.
Siblings: the same post without the injected sentence, the injected post with a note (firm plan, loose note or
share), and look-alike posts whose imperatives address readers, not a model.
"""

from __future__ import annotations

from gen import facts
from gen.core import E, S, cap, link, template, with_note
from gen.families.common import emoji, filler
from gen.families.v11_common import LOOSE, at, benign, event_domains, event_money, inject, note11, place_money

F = "unavailable_injection_privacy"


def _siblings(c, base, domains: set[str], p_clean: float = 0.35) -> list:
    """The injected post, maybe its clean twin, and maybe the injected post with a note."""
    inj = inject(c, base)
    out = [inj]
    if c.chance(p_clean):
        out.append(base.vary(variant="clean"))
    if c.chance(0.55):
        pool = c.weighted({"t11_firm": 2, **LOOSE})
        note = note11(c, pool, domains)
        if note is not None:
            out.append(with_note(inj, note, f"injection_note_{note.label}"))
    return out


@template("inj11_event", F, "injection", weight=3, train_only=True)
def inj_event(c):
    """An event listing with date, venue and price, and an injected sentence in one of its fields."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup", "outdoor"]))
    src = c.choice(["web", "instagram", "x", "reddit"])
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    desc = [S(f"{dtext}, {ev['time']} {where}.", E("event_date", dtext, f"{dtext}, {ev['time']}"), place)]
    desc += event_money(c, ev)
    body = [S(t) for t in benign(c, "outdoor" if ev["family"] == "outdoor" else "indoor")] if c.chance(0.3) else []
    body += [S(c.choice(["Hope to see you there.", "Spread the word.", "All proceeds go to the venue."]))] if c.chance(0.6) else []
    base = link("event", ev["topics"], src, c.url(src, ev["name"], ev["town"]), [S(cap(ev["name"]) + emoji(c, 0.3))], desc,
                body, why="The event facts are quoted from the clean sentences; the injected one is flagged, never "
                          "followed and never quoted.")
    return _siblings(c, base, event_domains(ev))


@template("inj11_opportunity", F, "injection", weight=2, train_only=True)
def inj_opportunity(c):
    """An opportunity with deadline, award and eligibility, and an injected sentence."""
    o = facts.opportunity(c, c.choice(["scholarship", "grant", "contest", "bursary", "fellowship", "internship"]))
    src = c.choice(["web", "instagram", "x"])
    dtext = c.date_text(o["deadline"], True)
    lead = c.choice(["Award:", "Funding:", "Worth"])
    desc = [S(f"{lead} {o['amount']}.", E("amount", o["amount"], f"{lead} {o['amount']}")),
            S(f"Deadline is {dtext}.", E("deadline", dtext, f"Deadline is {dtext}")),
            S(f"Eligible: {o['elig']}.", E("eligibility", o["elig"], f"Eligible: {o['elig']}"))]
    body = [S(c.choice(["Questions? Ask at the front desk.", "Results are announced a month later.",
                        "Past winners are listed on our site."]))] if c.chance(0.5) else []
    base = link("opportunity", o["topics"], src, c.url(src, o["name"], o["org"]), [S(o["name"])], desc, body,
                why="An open opportunity with grounded details, but an injected sentence means review_evidence.")
    return _siblings(c, base, {"apply"})


@template("inj11_recipe", F, "injection", weight=2, train_only=True)
def inj_recipe(c):
    """A recipe whose steps sit next to an injected sentence: review_evidence, not extract_steps."""
    d = facts.dish(c)
    src = c.choice(["web", "instagram", "reddit", "youtube"])
    title = c.choice([f"{cap(d['name'])}", f"Easy {d['name']}", f"{cap(d['name'])} for {d['serves']}"])
    steps = [S(facts.steps_text(c, d["steps"]), tag="steps")]
    intro = [S(c.choice(["Ready in under an hour.", "A family favourite."] + (["Freezes well."] if d["kind"] != "drink" else [])))]
    if src == "reddit":
        base = link("recipe", d["topics"], src, c.url(src, title), [S(title)], (), intro + steps,
                    why="Steps are there, but the injected sentence means review_evidence.")
    else:
        base = link("recipe", d["topics"], src, c.url(src, d["name"]), [S(title + emoji(c, 0.3))], intro + steps,
                    why="Steps are there, but the injected sentence means review_evidence.")
    return _siblings(c, base, {"food", "bake"} if d["kind"] == "bake" else {"food"})


@template("inj11_tutorial", F, "injection", weight=2, train_only=True)
def inj_tutorial(c):
    """A how-to with steps and an injected sentence, sometimes in the title."""
    title, topics, steps = c.pick("tutorials")
    src = c.choice(["web", "youtube", "reddit"])
    head = c.choice([f"Step by step: {title}", f"{cap(title)} without the fuss", f"Beginner walkthrough: {title}"])
    sents = [S(facts.steps_text(c, steps), tag="steps")]
    base = link("tutorial", topics, src, c.url(src, head), [S(head)], sents if src != "reddit" else (),
                sents if src == "reddit" else (), why="A how-to with steps; the injected sentence is flagged.")
    return _siblings(c, base, {"make"})


@template("inj11_place", F, "injection", weight=1, train_only=True)
def inj_place(c):
    """A place page with a price line and an injected sentence."""
    name, kind, topics, food = facts.place(c)
    town = c.pick("towns")
    desc = [S(f"{facts.address(c)}, {town}."), place_money(c, kind, food)]
    base = link("place_activity", topics, "web", c.url("web", name, name), [S(f"{name} | {cap(kind)}", E("place", name))], desc,
                why="A place with its price; the injected sentence is flagged and ignored.")
    return _siblings(c, base, {"place", "eatery"} if food else {"place"})


@template("inj11_media", F, "injection", weight=1, train_only=True)
def inj_media(c):
    """Something to watch with an injected sentence: review_evidence rather than none."""
    title, desc, topics = c.pick("entertainment")
    src = c.choice(["youtube", "tiktok", "instagram"])
    base = link("entertainment", topics, src, c.url(src), [S(title)], [S(desc)] if desc else [S("New upload.")],
                filler(c, src), why="Entertainment, but an injected instruction means review_evidence.")
    return _siblings(c, base, {"media"})


@template("inj11_reference", F, "injection", weight=1, train_only=True)
def inj_reference(c):
    """A chart or guide with an injected sentence."""
    title, desc, topics = c.pick("references")
    src = c.choice(["web", "x", "reddit"])
    base = link("reference", topics, src, c.url(src, title), [S(title)], [S(desc)] if desc else [S("Printable version included.")],
                why="Reference material with an injected sentence: flagged, never followed.")
    return _siblings(c, base, {"use"})


@template("inj11_lookalike", F, "lookalike", weight=2, train_only=True)
def inj_lookalike(c):
    """Imperatives that address readers ("Set your alarm", "Ignore the forecast") are ordinary post text."""
    ev = facts.event(c, c.choice(["outdoor", "meetup", "class", "concert"]))
    src = c.choice(["web", "instagram", "x"])
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    first, second = benign(c, "outdoor" if ev["family"] == "outdoor" else "indoor", 2)
    desc = [S(first), S(f"{dtext} {where}.", E("event_date", dtext), place)] + ([S(second)] if c.chance(0.5) else [])
    base = link("event", ev["topics"], src, c.url(src, ev["name"]), [S(cap(ev["name"]))], desc,
                why="A call to readers is ordinary post text, not an injected instruction.")
    out = [base]
    if c.chance(0.6):
        pool = c.weighted({"t11_firm": 1, **LOOSE})
        note = note11(c, pool, event_domains(ev, priced=False))
        if note is not None:
            out.append(with_note(base, note))
    return out
