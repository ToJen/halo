"""Family explicit_user_plan: paired counterfactuals where only the user's note changes.

Every group has one row whose note states the user's own plan, next to rows with no note, a hedge, a share,
a reference note or someone else's plan, so the model learns that only the user's own words make a plan.
"""

from __future__ import annotations

from datetime import timedelta

from gen import facts, pools
from gen.core import E, N, S, cap, link, note_scn, template
from gen.families.common import emoji, filler, group

F = "explicit_user_plan"
NEGATIVE = {"plan_event": "negative_event", "plan_place": "negative_event", "plan_food": "negative_make",
            "plan_make": "negative_make", "plan_use": "negative_make", "plan_apply": "negative_apply"}


def cf(c, base, plan_pool: str, others: dict | None = None, k=(1, 2)):
    """The base row carries a plan note from `plan_pool`; 1-2 siblings swap in other notes (or none),
    including someone else's plan in a matching context."""
    opts = others or {"none": 3, "maybe": 3, "share": 2, "reference": 1, NEGATIVE[plan_pool]: 1}
    return group(c, base, opts, k, base_note={plan_pool: 1})


def at(venue: str):
    return f"at {venue}", E("place", venue.removeprefix("the "), f"at {venue}")


def money(c, ev, lead):
    if ev["free"]:
        ph = cap(c.choice(pools.FREE_PHRASES))
        return [S(f"{ph}.", E("amount", "Free" if "Free" in ph else "free", ph))]
    if ev["price"]:
        return [S(f"{lead} {ev['price']}.", E("amount", ev["price"], f"{lead} {ev['price']}"))]
    return []


@template("up_event_caption", F, "event")
def event_caption(c):
    """An event announced in a photo or video caption."""
    ev = facts.event(c, c.choice(["concert", "meetup", "outdoor", "class"]))
    src = c.choice(["instagram", "tiktok", "x"])
    yearless = c.chance(0.3)
    dtext = c.date_text(ev["date"], not yearless)
    ref = c.ref_before(ev["date"], 3, 120) if yearless else None
    where, place = at(ev["venue"])
    title = [S(f"{cap(ev['name'])} is on {dtext} {where}{emoji(c)}", E("event_date", dtext, f"on {dtext}"), place)]
    base = link("event", ev["topics"], src, c.url(src), title, money(c, ev, "Tickets"), reference_date=ref,
                why="Same post in every sibling; only the note differs.")
    return cf(c, base, "plan_event")


@template("up_event_page", F, "event")
def event_page(c):
    """An event page with the date and place in the description."""
    ev = facts.event(c, c.choice(["concert", "class", "meetup"]))
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    desc = [S(f"Join us {dtext} {where}.", E("event_date", dtext), place), *money(c, ev, "Admission"), *filler(c, "web")]
    base = link("event", ev["topics"], "web", c.url("web", ev["name"], ev["town"]), [S(cap(ev["name"]))], desc,
                why="Same page in every sibling; only the note differs.")
    return cf(c, base, "plan_event")


@template("up_race_signup", F, "event")
def race_signup(c):
    """A race page with an entry fee and a registration deadline."""
    town = c.pick("towns")
    dist, topics = c.choice([("5K", ["5k race", "running"]), ("10K", ["10k race", "running"]),
                             ("half marathon", ["half marathon", "running"]), ("trail 15K", ["trail running", "running"])])
    d = c.date_between()
    dl = d - timedelta(days=c.randint(5, 40))
    dtext, dltext = c.date_text(d, True), c.date_text(dl, True)
    venue = c.pick("venues_outdoor")
    where, place = at(venue)
    fee = c.money(25, 95, step=5)
    desc = [S(f"Race day is {dtext}, starting {where}.", E("event_date", dtext, f"Race day is {dtext}"), place),
            S(f"Entry {fee}, registration closes {dltext}.", E("amount", fee, f"Entry {fee}"),
              E("deadline", dltext, f"registration closes {dltext}"))]
    base = link("event", topics, "web", c.url("web", f"{town} {dist}", town), [S(f"{town} {dist}")], desc,
                why="Registration close is the deadline, race day the event date.")
    return cf(c, base, "plan_event")


@template("up_class_spots", F, "event")
def class_spots(c):
    """A workshop with limited spots."""
    ev = facts.event(c, "class")
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    src = c.choice(["instagram", "web"])
    desc = [S(f"{dtext}, {ev['time']}, {where}.", E("event_date", dtext, f"{dtext}, {ev['time']}"), place),
            *money(c, ev, "Cost:"), S(c.choice(["Only 10 spots.", "Materials included.", "No experience needed."]))]
    base = link("event", ev["topics"], src, c.url(src, ev["name"]), [S(cap(ev["name"]))], desc,
                why="A class; the note alone decides intent.")
    return cf(c, base, "plan_event")


@template("up_recipe_method", F, "recipe")
def recipe_method(c):
    """A dish saved for cooking later, with ingredients and method in the post."""
    d = facts.dish(c)
    src = c.choice(["instagram", "web", "youtube", "tiktok"])
    title = c.choice([f"Dinner idea: {d['name']}", f"{cap(d['name'])} (serves {d['serves']})",
                      f"Our {d['name']}, step by step"])
    lead = f"You'll need {facts.listing(d['ingredients'])}. " if d["ingredients"] and c.chance(0.6) else ""
    desc = [S(lead + facts.steps_text(c, d["steps"]), tag="steps")]
    base = link("recipe", d["topics"], src, c.url(src, d["name"]), [S(title)], desc,
                why="A dish with its method: extract_steps unless the user reports it done.")
    return cf(c, base, "plan_food")


@template("up_bake_thread", F, "recipe", weight=2)
def bake_thread(c):
    """A forum thread sharing a bake with the method in the body."""
    d = facts.dish(c)
    title = c.choice([f"My go-to {d['name']}, method inside", f"Finally nailed {d['name']}, sharing the method",
                      f"Requested: how I make {d['name']}"])
    body = [S(c.choice(["Took a few tries to get right.", "Family favourite.", "Nothing fancy, just reliable."])),
            S(facts.steps_text(c, d["steps"], c.choice(["first_then", "prose", "numbered"])), tag="steps"),
            *filler(c, "reddit")]
    base = link("recipe", d["topics"], "reddit", c.url("reddit", title), [S(title)], (), body,
                why="The author's success is theirs, not the saver's; the note decides intent.")
    return cf(c, base, "plan_food")


@template("up_tutorial_steps", F, "tutorial", weight=2)
def tutorial_steps(c):
    """A how-to with listed steps."""
    title, topics, steps = c.pick("tutorials")
    src = c.choice(["web", "instagram", "youtube"])
    head = c.choice([f"How to {title}", f"Beginner guide: {title}", f"{cap(title)} in four steps"])
    base = link("tutorial", topics, src, c.url(src, title), [S(head)], [S(facts.steps_text(c, steps), tag="steps")],
                why="A how-to with steps: extract_steps unless reported done.")
    return cf(c, base, "plan_make")


@template("up_tutorial_video", F, "tutorial", weight=2)
def tutorial_video(c):
    """A how-to video whose text only names the task, with no steps."""
    title, topics, _ = c.pick("tutorials")
    head = c.choice([f"How to {title} (no special tools)", f"I tried to {title} so you don't have to",
                     f"{cap(title)}: a beginner walkthrough"])
    base = link("tutorial", topics, "youtube", c.url("youtube"), [S(head)],
                [S(c.choice(["Full walkthrough in the video.", "Tools listed in the pinned comment.", "Filmed in one take."]))],
                why="A how-to without steps in the text: review.")
    return cf(c, base, "plan_make")


@template("up_place_visit", F, "place")
def place_visit(c):
    """A place post; the plan note sometimes names a day."""
    name, kind, topics, food = facts.place(c)
    town = c.pick("towns")
    src = c.choice(["instagram", "reddit", "web", "tiktok"])
    text = c.choice([f"{name} in {town} is a must", f"Hidden gem: {name}, {town}", f"{name}, the best {kind} in {town}"])
    desc = [S(c.choice(["Go early on weekends.", "Cash only.", "The view at sunset is unreal.", "Worth the trip."]))]
    base = link("place_activity", topics, src, c.url(src, name), [S(text + emoji(c), E("place", name))], desc,
                why="A place to go with no fixed time: place_activity.")
    return cf(c, base, "plan_place")


@template("up_reference_chart", F, "reference", weight=3)
def reference_chart(c):
    """A chart or cheat sheet saved to use."""
    title, desc, topics = c.pick("references")
    src = c.choice(["x", "instagram", "web", "reddit"])
    base = link("reference", topics, src, c.url(src, title), [S(title)], [S(desc)] if desc else [],
                why="Material to look things up in: reference.")
    return cf(c, base, "plan_use", {"reference": 3, "maybe": 2, "none": 2, "share": 2})


@template("up_reference_explainer", F, "reference", weight=3)
def reference_explainer(c):
    """An explainer article."""
    title, desc, topics = c.pick("references")
    lead = c.choice(["Explained:", "A quick guide:", "Everything you need to know:", "The basics:"])
    body = [S(c.choice(["We get asked this a lot, so here it is in one place.", "Bookmark-friendly version below.",
                        "Updated with reader questions."]))]
    base = link("reference", topics, "web", c.url("web", title), [S(f"{lead} {title}")], [S(desc)] if desc else [], body,
                why="An explainer to consult, with no steps to follow: reference.")
    return cf(c, base, "plan_use", {"reference": 3, "maybe": 2, "none": 2, "share": 1})


TASKS = [
    ("register for the {town} 10K", "event", ["10k race", "running"], None),
    ("book the campsite at {outdoor}", "place_activity", ["camping"], "outdoor"),
    ("buy tickets for {band}", "event", ["concert", "live music"], None),
    ("sign up for swim lessons at {indoor}", "event", ["swim lessons", "swimming"], "indoor"),
    ("order seeds for the balcony", "other", ["seeds", "gardening"], None),
    ("return the ladder to {name}", "other", ["errands"], None),
    ("renew my library card", "other", ["errands", "library card"], None),
    ("send in the photo contest entry", "opportunity", ["photography contest"], None),
    ("finish the scholarship essay", "opportunity", ["scholarship"], None),
    ("book a table at {food}", "place_activity", ["restaurant"], "food"),
    ("drop off the bike for a tune-up", "other", ["bike maintenance"], None),
    ("get the passport photos done", "other", ["errands", "travel documents"], None),
]


@template("up_note_todo", F, "note", weight=2)
def note_todo(c):
    """A to-do note with a deadline in the user's own words."""
    task, ctype, topics, slot = c.choice(TASKS)
    fill = {"town": c.pick("towns"), "band": c.pick("bands"), "name": c.pick("people")}
    place_name = None
    if slot == "outdoor":
        place_name = fill["outdoor"] = c.pick("venues_outdoor").removeprefix("the ")
    elif slot == "indoor":
        place_name = fill["indoor"] = c.pick("venues_indoor").removeprefix("the ")
    elif slot == "food":
        nm, _, ptopics, _ = facts.place(c, food=True)
        place_name = fill["food"] = nm
        topics = ptopics
    task_text = task.format(**{k: v for k, v in fill.items()})
    d = c.date_between()
    mode = c.weighted({"year": 4, "ref": 3, "rel": 3})
    ref = None
    if mode == "year":
        dtext = c.date_text(d, True)
    elif mode == "ref":
        dtext, ref = c.date_text(d, False), c.ref_before(d, 2, 60)
    else:
        dtext = c.choice(["Friday", "Monday", "the weekend", "Sunday", "Thursday"])
    prep = c.choice(["before", "by"])
    lead = c.choice(["need to", "remember to", "to-do:", "have to"])
    text = f"{lead} {task_text} {prep} {dtext}"
    ents = [E("deadline", dtext, f"{prep} {dtext}")] if dtext != "the weekend" else []
    if place_name:
        ents.append(E("place", place_name, f"at {place_name}"))
    note = N(text, "explicit_plan", "todo", *ents)
    return [note_scn(ctype, topics, note, reference_date=ref,
                     why="A to-do in the user's own words is a plan; the date they give is the deadline.")]


@template("up_note_booking", F, "note", weight=2)
def note_booking(c):
    """A note recording something the user booked, with a full date."""
    d = c.date_between()
    yearless = c.chance(0.3)
    dtext = c.date_text(d, not yearless)
    ref = c.ref_before(d, 2, 90) if yearless else None
    if c.chance(0.5):
        name, _, topics, _ = facts.place(c, food=True)
        text = c.choice([f"booked {name} for {dtext}", f"reserved a table at {name}, {dtext}"])
        note = N(text, "explicit_plan", "booking", E("place", name), E("event_date", dtext))
        return [note_scn("place_activity", topics, note, reference_date=ref,
                         why="A booking the user made: explicit_plan, with its date.")]
    band, venue = c.pick("bands"), c.pick("venues_indoor")
    text = f"bought tickets for {band} at {venue}, {dtext}"
    note = N(text, "explicit_plan", "booking", E("place", venue.removeprefix("the "), f"at {venue}"), E("event_date", dtext))
    return [note_scn("event", ["live music", "concert"], note, reference_date=ref, why="Tickets the user bought: explicit_plan.")]


@template("up_someone_else", F, "contrast")
def someone_else(c):
    """Someone else's plan in the note is not the user's plan."""
    ev = facts.event(c, c.choice(["outdoor", "meetup", "concert"]))
    dtext = c.date_text(ev["date"], True)
    where, place = at(ev["venue"])
    src = c.choice(["web", "instagram", "x"])
    base = link("event", ev["topics"], src, c.url(src, ev["name"], ev["town"]), [S(cap(ev["name"]))],
                [S(f"{dtext} {where}.", E("event_date", dtext), place), *money(c, ev, "Tickets")],
                why="Only the user's own words can state their plan.")
    return group(c, base, {"plan_event": 1}, (1, 1), base_note={"negative_event": 1})


@template("up_yearless_plan", F, "event")
def yearless_plan(c):
    """A plan for an event whose yearless date is settled by reference_date."""
    ev = facts.event(c, c.choice(["concert", "meetup", "outdoor", "class"]))
    dtext = c.date_text(ev["date"], False)
    ref = c.ref_before(ev["date"], 3, 120)
    where, place = at(ev["venue"])
    src = c.choice(["instagram", "web", "x"])
    base = link("event", ev["topics"], src, c.url(src, ev["name"]), [S(cap(ev["name"]))],
                [S(f"{dtext}, {ev['time']} {where}.", E("event_date", dtext, f"{dtext}, {ev['time']}"), place),
                 *money(c, ev, "Tickets")], reference_date=ref,
                why="reference_date settles the yearless date; the plan is for a future day.")
    return cf(c, base, "plan_event", {"none": 2, "maybe": 3, "share": 2})


@template("up_note_cooking", F, "recipe_note", weight=3)
def note_cooking(c):
    """A recipe the user typed with its method: as a plan, as plain notes, or as a maybe."""
    d = facts.dish(c)
    steps = S(facts.steps_text(c, d["steps"], c.choice(["prose", "numbered", "first_then"])), tag="steps")
    when = c.choice(["Sunday", "Saturday", "tomorrow", "Friday"])
    plan_lead = c.choice([f"I'm making {d['name']} on {when}:", f"going to cook {d['name']} on {when}:",
                          f"I'll make {d['name']} on {when}:"])
    from gen.core import Note
    plan = Note((S(plan_lead, E("event_date", when, f"on {when}")), steps), "explicit_plan", "cook_plan")
    plain = Note((S(f"{cap(d['name'])}:"), steps), "unknown", "cook_notes")
    maybe = Note((S(f"maybe {d['name']} sometime?"), steps), "inspiration", "cook_maybe")
    rows = [note_scn("recipe", d["topics"], plan, variant="note_plan",
                     why="The user's own note plans to cook it; the day they name is quoted, not resolved."),
            note_scn("recipe", d["topics"], plain, variant="note_plain", why="A recipe in the user's words, no plan stated."),
            note_scn("recipe", d["topics"], maybe, variant="note_maybe", why="A hedge is interest, not a plan.")]
    return c.sample(rows, c.randint(2, 3))


@template("up_note_practice", F, "tutorial_note", weight=3)
def note_practice(c):
    """A how-to the user wrote down: planned, plain, or wished for."""
    title, topics, steps = c.pick("tutorials")
    from gen.core import Note
    body = S(facts.steps_text(c, steps, c.choice(["prose", "step", "numbered"])), tag="steps")
    plan = Note((S(c.choice([f"I'm trying to {title} this weekend:", f"planning to {title}:", f"need to {title}, steps:"])), body),
                "explicit_plan", "practice_plan")
    plain = Note((S(f"how to {title}:"), body), "unknown", "practice_notes")
    wish = Note((S(f"want to learn to {title} someday"),), "inspiration", "practice_wish")
    rows = [note_scn("tutorial", topics, plan, variant="note_plan", why="A plan in the user's own note, with steps."),
            note_scn("tutorial", topics, plain, variant="note_plain", why="Steps the user wrote down, no plan stated."),
            note_scn("tutorial", topics, wish, variant="note_wish", why="A wish without steps: review.")]
    return c.sample(rows, c.randint(2, 3))
