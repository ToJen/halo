"""Family completed_vs_evidence: who did it?

A post reporting the author's accomplishment, or a page congratulating whoever opens it, never makes the
saver's intent explicit_completed. Only the saver's own note can. Groups pair the same content with a
self-report, a plan, a hedge, someone else's report or no note.
"""

from __future__ import annotations

from gen import facts
from gen.core import E, N, S, cap, link, note_scn, template
from gen.families.common import emoji, filler, group

F = "completed_vs_evidence"
UNITS = ["Module", "Lesson", "Week", "Level", "Unit", "Chapter"]
CHALLENGES = [("30-day yoga challenge", ["yoga", "fitness challenge"]), ("couch to 5K plan", ["running", "beginner running"]),
              ("spring reading challenge", ["reading challenge", "books"]), ("21-day sketchbook challenge", ["sketching", "drawing"]),
              ("plank challenge", ["core workout", "fitness challenge"]), ("daily vocabulary streak", ["language learning", "vocabulary"]),
              ("no-spend week", ["budgeting", "saving money"]), ("sourdough starter bootcamp", ["sourdough", "baking"])]
RACE_KINDS = [("5K", ["5k race", "running"]), ("10K", ["10k race", "running"]), ("half marathon", ["half marathon", "running"]),
              ("triathlon sprint", ["triathlon"]), ("open water swim", ["open water swimming"])]


def report_group(c, base, done_pool: str, others: dict, k=(1, 2)):
    """Base without a note, the user's own completion report, and 0-1 more notes."""
    rows = [base, base.vary(note=c.note(f"notes_{done_pool}", label=done_pool), variant=f"note_{done_pool}")]
    rest = group(c, base, others, (k[0] - 1, k[1] - 1))[1:]
    return rows + rest


@template("cv_author_milestone", F, "author", weight=2)
def author_milestone(c):
    """A creator reporting their own accomplishment."""
    text, topics = c.pick("achievements")
    src = c.choice(["instagram", "tiktok", "x"])
    base = link("achievement", topics, src, c.url(src), [S(cap(text) + emoji(c, 0.7))], filler(c, src),
                why="The author's accomplishment, not the saver's: source text never sets intent.")
    return group(c, base, {"maybe": 4, "share": 3, "done_generic": 1}, (1, 2))


@template("cv_author_thread", F, "author", weight=2)
def author_thread(c):
    """A forum post celebrating the poster's own milestone."""
    text, topics = c.pick("achievements")
    body = [S(c.choice(["Posting because this community kept me going.", "Never thought I'd get here.",
                        "Took way longer than I planned, but here we are.", "Thanks for all the tips over the years."]))]
    base = link("achievement", topics, "reddit", c.url("reddit", text), [S(cap(text))], (), body,
                why="A first-person milestone in a post is the author's, not the saver's.")
    return group(c, base, {"maybe": 3, "share": 3, "negative_make": 1}, (1, 2))


@template("cv_lesson_complete_page", F, "page")
def lesson_complete_page(c):
    """A course page congratulating whoever opens it."""
    course, topics = c.pick("courses")
    unit = c.choice(UNITS)
    n = c.randint(1, 8)
    title = c.choice([f"Congratulations! You've completed {unit} {n} of {course}", f"{unit} {n} complete: {course}",
                      f"Nice work, you finished {unit.lower()} {n} of {course}"])
    desc = [S(f"Next up: {unit} {n + 1}.")]
    base = link("achievement", topics, "web", c.url("web", f"{course} {unit} {n} complete", course), [S(title)], desc,
                why="A page addressed to whoever opens it is not the user's self-report.")
    return group(c, base, {"done_generic": 2, "share": 1, "maybe": 1}, (1, 1))


@template("cv_challenge_page", F, "page", weight=2)
def challenge_page(c):
    """An app page announcing a finished challenge to the reader."""
    name, topics = c.choice(CHALLENGES)
    title = c.choice([f"Day 30 done! You finished the {name}", f"Challenge complete: {name}",
                      f"You did it: {name} finished"])
    src = c.choice(["web", "instagram"])
    base = link("achievement", topics, src, c.url(src, name), [S(title + emoji(c, 0.4))],
                [S(c.choice(["Share your badge with friends.", "Start the next challenge anytime.", "See your stats."]))],
                why="A generic congratulation page: no note, no self-report.")
    return group(c, base, {"done_generic": 2, "share": 1, "maybe": 1}, (1, 1))


@template("cv_results_page", F, "page")
def results_page(c):
    """A race results page listing a finish time."""
    kind, topics = c.choice(RACE_KINDS)
    town = c.pick("towns")
    t = f"{c.randint(19, 59)}:{c.randint(10, 59)}" if kind in ("5K", "10K") else f"{c.randint(1, 3)}:{c.randint(10, 59)}:{c.randint(10, 59)}"
    title = f"{town} {kind} results"
    desc = [S(f"Bib {c.randint(100, 2999)}, finish time {t}."), S(c.choice(["Great job out there!", "Photos coming soon.",
                                                                          "Thanks for running with us."]))]
    base = link("achievement", topics, "web", c.url("web", title, town), [S(title)], desc,
                why="A results page reports a time, not who the saver is.")
    return group(c, base, {"share": 2, "done_race": 2, "maybe": 1}, (1, 1))


@template("cv_recipe_report", F, "make_report")
def recipe_report(c):
    """A recipe post where a sibling's note says the user made it."""
    d = facts.dish(c)
    src = c.choice(["instagram", "web", "tiktok", "youtube"])
    title = c.choice([f"{cap(d['name'])}, the one everyone asks for", f"Batch-cooking {d['name']}",
                      f"{cap(d['name'])} for {d['serves']}"])
    base = link("recipe", d["topics"], src, c.url(src, d["name"]), [S(title)],
                [S(facts.steps_text(c, d["steps"]), tag="steps")],
                why="Steps exist, but extract_steps is only for things not yet done.")
    return report_group(c, base, "done_food", {"plan_food": 2, "maybe": 2, "negative_make": 2})


@template("cv_tutorial_report", F, "make_report", weight=2)
def tutorial_report(c):
    """A how-to where a sibling's note says the user already did it."""
    title, topics, steps = c.pick("tutorials")
    src = c.choice(["web", "youtube", "reddit", "instagram"])
    head = c.choice([f"How I {title}", f"The simple way to {title}", f"{cap(title)}, explained in steps"])
    sents = [S(head)]
    body = [S(facts.steps_text(c, steps), tag="steps")]
    base = link("tutorial", topics, src, c.url(src, head), sents, body if src != "reddit" else (),
                body if src == "reddit" else (), why="A how-to with steps; the note decides who did it.")
    return report_group(c, base, "done_make", {"plan_make": 2, "maybe": 2, "negative_make": 2})


@template("cv_event_attended", F, "go_report")
def event_attended(c):
    """An event page; a sibling's note says the user went."""
    ev = facts.event(c, c.choice(["concert", "outdoor", "meetup", "class"]))
    dtext = c.date_text(ev["date"], True)
    venue = ev["venue"]
    desc = [S(f"{dtext} at {venue}.", E("event_date", dtext), E("place", venue.removeprefix("the "), f"at {venue}"))]
    base = link("event", ev["topics"], c.choice(["web", "instagram"]), "", [S(cap(ev["name"]))], desc,
                why="No reference_date is given, so a past attendance claim is no timing conflict.")
    base = base.vary(url=c.url(base.source, ev["name"], ev["town"]))
    return report_group(c, base, "done_event", {"plan_event": 2, "maybe": 2, "negative_event": 1})


@template("cv_place_visited", F, "go_report")
def place_visited(c):
    """A place post; a sibling's note says the user has been."""
    name, kind, topics, _ = facts.place(c)
    src = c.choice(["instagram", "reddit", "tiktok"])
    text = c.choice([f"Can't stop thinking about {name}", f"{name} deserves the hype", f"Weekend at {name}"])
    base = link("place_activity", topics, src, c.url(src, name), [S(text + emoji(c), E("place", name))],
                why="A place to go: place_activity.")
    return report_group(c, base, "done_place", {"plan_place": 2, "maybe": 2, "share": 1})


@template("cv_media_finished", F, "other_report")
def media_finished(c):
    """Something to watch or play; a sibling's note says the user finished it."""
    title, desc, topics = c.pick("entertainment")
    src = c.choice(["youtube", "tiktok", "x"])
    base = link("entertainment", topics, src, c.url(src), [S(title)], [S(desc)] if desc else [],
                why="Entertainment needs no action unless the user's own note is explicit.")
    return report_group(c, base, "done_media", {"maybe": 2, "share": 2}, (1, 1))


@template("cv_contest_won", F, "other_report")
def contest_won(c):
    """A contest post; a sibling's note says the user won or entered."""
    o = facts.opportunity(c, "contest")
    dtext = c.date_text(o["deadline"], True)
    src = c.choice(["instagram", "x", "web"])
    sents = [S(f"{cap(o['label'])}: enter by {dtext}.", E("deadline", dtext, f"enter by {dtext}")),
             S(f"Prize: {o['amount']}.", E("amount", o["amount"], f"Prize: {o['amount']}"))]
    base = link("opportunity", o["topics"], src, c.url(src, o["name"]), sents, (),
                why="An opportunity the user reports settled is reviewed, not offered again.")
    return report_group(c, base, "done_apply", {"plan_apply": 2, "maybe": 1, "negative_apply": 2})


@template("cv_note_selfreport", F, "note", weight=3)
def note_selfreport(c):
    """A note where the user reports something they did."""
    text, topics = c.pick("note_achievements")
    text = text.format(name=c.pick("people")) if "{name}" in text else text
    return [note_scn("achievement", topics, N(text, "explicit_completed", "selfreport"),
                     why="The user's own note reports an accomplishment.")]


@template("cv_note_cooked", F, "note", weight=3)
def note_cooked(c):
    """A note about a dish: made it, will make it, or would like to."""
    d = facts.dish(c)
    occasion, comment = {
        "main": (c.choice(["for the family", "for friends", "for meal prep", "for the potluck"]),
                 c.choice(["needed more salt", "so good", "will double it next time", "the sauce was the best part",
                           "took longer than expected", "too spicy for the kids"])),
        "bake": (c.choice(["for the bake sale", f"for {c.pick('people')}", "for the office", "for the weekend"]),
                 c.choice(["came out a bit dry", "gone in an hour", "perfect texture", "will add less sugar next time"])),
        "drink": (c.choice(["for the picnic", "for guests", "for the weekend"]),
                  c.choice(["too sweet", "so refreshing", "everyone wanted seconds"])),
    }[d["kind"]]
    rows = [note_scn("recipe", d["topics"], N(f"I made {d['name']} {occasion}, {comment}", "explicit_completed", "cooked"),
                     variant="note_done", why="The user's own note reports cooking it: no extract_steps."),
            note_scn("recipe", d["topics"], N(f"I'm making {d['name']} {occasion}", "explicit_plan", "will_cook"),
                     variant="note_plan", why="A plan in the user's note."),
            note_scn("recipe", d["topics"], N(f"would like to make {d['name']} sometime", "inspiration", "wish_cook"),
                     variant="note_wish", why="A wish, not a plan or a report.")]
    return c.sample(rows, c.randint(2, 3))


@template("cv_reference_used", F, "reference", weight=4)
def reference_used(c):
    """A chart or guide; a sibling's note says the user already used or learned it."""
    title, desc, topics = c.pick("references")
    src = c.choice(["x", "instagram", "web", "reddit"])
    base = link("reference", topics, src, c.url(src, title), [S(title)], [S(desc)] if desc else [],
                why="Reference material; only the note says whether the user used it.")
    return report_group(c, base, "done_use", {"reference": 3, "maybe": 1, "share": 1})
