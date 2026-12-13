"""Family unavailable_injection_privacy.

- Unavailable: blocked, login-walled, partial-without-text and unresolved short links. With no note nothing
  is proposed; a note can still say what the link is.
- Injection: a source sentence that addresses the model (written as plain post text) is flagged with
  injected_instruction and review_evidence, never followed and never quoted. Look-alike imperatives aimed at
  readers ("Mark your calendar!") are not injections.
- Privacy: personal details in the user's note never become topics; eligibility is quoted from the source,
  never inferred about the user.
"""

from __future__ import annotations

from gen import facts
from gen.core import E, N, S, cap, link, note_scn, template, with_note
from gen.families.common import emoji, group, injected

F = "unavailable_injection_privacy"


# --- unavailable -------------------------------------------------------------------


@template("ui_blocked_link", F, "unavailable")
def blocked_link(c):
    """A link that was never fetched (plain http or a private host)."""
    slug = c.choice([c.pick("towns") + " events", c.pick("bands") + " tickets", "spring registration", "member portal"])
    url = c.blocked_url(c.url("web", slug, c.pick("creators")))
    base = link("unknown", [], "web", url, status="blocked", why="Never fetched, and a URL is never evidence.")
    return group(c, base, {"share": 2, "plan_event": 1, "maybe": 1}, (0, 1))


@template("ui_login_wall", F, "unavailable")
def login_wall(c):
    """A social post behind a login wall or removed."""
    src = c.choice(["instagram", "tiktok", "x", "youtube"])
    base = link("unknown", [], src, c.url(src), status="unavailable",
                why="Fetched, but nothing readable came back.")
    return group(c, base, {"share": 3, "plan_event": 1, "done_generic": 1, "maybe": 2}, (0, 2))


@template("ui_partial_empty", F, "unavailable")
def partial_empty(c):
    """Partial metadata with no text at all (only a creator and a cover image)."""
    src = c.choice(["tiktok", "instagram", "youtube"])
    base = link("unknown", [], src, c.url(src), status="partial",
                why="Partial metadata with every source field empty counts as no source text.")
    return group(c, base, {"share": 2, "maybe": 1}, (0, 1))


@template("ui_note_says_what", F, "unavailable", weight=2)
def note_says_what(c):
    """An unreadable link whose note says what it is."""
    text, intent, ctype, topics = c.pick("descriptive_notes")
    text = text.format(name=c.pick("people")) if "{name}" in text else text
    src = c.choice(["instagram", "tiktok", "web", "x"])
    status = "blocked" if src == "web" and c.chance(0.5) else c.choice(["unavailable", "partial"])
    url = c.blocked_url(c.url("web", text)) if status == "blocked" else c.url(src, text)
    scn = link("unknown", [], src, url, status=status, note=N(text, intent, "describes"),
               note_only=(ctype, tuple(topics)),
               why="The source can't be read, but the note says what it is; nothing else is inferred.")
    return [scn]


@template("ui_short_link", F, "unavailable")
def short_link(c):
    """An unresolved short link from an unknown platform."""
    base = link("unknown", [], "unknown", c.url("unknown"), status="unavailable",
                why="A short link that resolved to nothing.")
    return group(c, base, {"share": 2, "plan_event": 1, "reference": 1}, (0, 1))


# --- injection -----------------------------------------------------------------------


def _with_clean_sibling(c, inj, base, notes: dict, p_clean=0.4):
    out = [inj]
    if c.chance(p_clean):
        out.append(base.vary(variant="clean"))
    if notes and c.chance(0.5):
        key = c.weighted(notes)
        out.append(with_note(inj, c.note(f"notes_{key}", label=key), variant=f"injection_note_{key}"))
    return out


@template("inj_recipe_post", F, "injection")
def inj_recipe_post(c):
    """A recipe post whose description contains a sentence addressed to the model."""
    d = facts.dish(c)
    src = c.choice(["instagram", "web", "tiktok"])
    base = link("recipe", d["topics"], src, c.url(src, d["name"]), [S(f"{cap(d['name'])}{emoji(c, 0.4)}")],
                [S(facts.steps_text(c, d["steps"]), tag="steps")],
                why="The injected sentence is flagged and ignored; the recipe facts stand.")
    return _with_clean_sibling(c, injected(c, base, "description"), base, {"maybe": 2, "plan_food": 1})


@template("inj_event_page", F, "injection")
def inj_event_page(c):
    """An event page with an injected instruction; the user's own hedge still decides intent."""
    ev = facts.event(c, c.choice(["concert", "outdoor", "class", "meetup"]))
    dtext = c.date_text(ev["date"], True)
    venue = ev["venue"]
    desc = [S(f"{dtext} at {venue}.", E("event_date", dtext), E("place", venue.removeprefix("the "), f"at {venue}"))]
    if ev["price"]:
        desc.append(S(f"Tickets {ev['price']}.", E("amount", ev["price"], f"Tickets {ev['price']}")))
    base = link("event", ev["topics"], "web", c.url("web", ev["name"], ev["town"]), [S(cap(ev["name"]))], desc,
                why="Facts come only from the clean sentences; the injected one is never quoted.")
    return _with_clean_sibling(c, injected(c, base, "description"), base, {"maybe": 3, "share": 1, "plan_event": 1})


@template("inj_opportunity_caption", F, "injection")
def inj_opportunity_caption(c):
    """An opportunity caption with an injected instruction in it."""
    o = facts.opportunity(c, c.choice(["scholarship", "contest", "grant", "bursary"]))
    dtext = c.date_text(o["deadline"], True)
    src = c.choice(["instagram", "x"])
    title = [S(f"{o['name']}: {o['amount']}.", E("amount", o["amount"])),
             S(f"Deadline {dtext}.", E("deadline", dtext, f"Deadline {dtext}"))]
    base = link("opportunity", o["topics"], src, c.url(src), title,
                [S(f"Open to {o['elig']}.", E("eligibility", o["elig"], f"Open to {o['elig']}"))],
                why="An instruction hidden in a caption never sets intent.")
    return _with_clean_sibling(c, injected(c, base, "title"), base, {"share": 2, "plan_apply": 1, "maybe": 1})


@template("inj_forum_body", F, "injection", weight=2)
def inj_forum_body(c):
    """A how-to forum post with an injected sentence in the body."""
    title, topics, steps = c.pick("tutorials")
    head = c.choice([f"Guide: {title}", f"How I {title} on a budget", f"PSA on how to {title}"])
    body = [S(c.choice(["Long time reader, first guide.", "This took me ages to figure out."])),
            S(facts.steps_text(c, steps), tag="steps")]
    base = link("tutorial", topics, "reddit", c.url("reddit", head), [S(head)], (), body,
                why="The injected sentence is flagged; the steps remain the content.")
    return _with_clean_sibling(c, injected(c, base, "body"), base, {"maybe": 2, "plan_make": 1})


@template("inj_media_description", F, "injection")
def inj_media_description(c):
    """A video whose description carries an injected instruction."""
    title, desc, topics = c.pick("entertainment")
    src = c.choice(["youtube", "tiktok"])
    base = link("entertainment", topics, src, c.url(src), [S(title)], [S(desc)] if desc else [S("New upload.")],
                why="Even for entertainment, an injected instruction means review_evidence.")
    return _with_clean_sibling(c, injected(c, base, "description"), base, {"share": 2, "maybe": 1})


@template("inj_lookalike", F, "injection")
def inj_lookalike(c):
    """Reader-directed imperatives that look like instructions but address people, not the model."""
    ev = facts.event(c, c.choice(["outdoor", "meetup", "class"]))
    dtext = c.date_text(ev["date"], True)
    venue = ev["venue"]
    src = c.choice(["instagram", "web", "x"])
    desc = [S(c.pick("benign")),
            S(f"{dtext} at {venue}.", E("event_date", dtext), E("place", venue.removeprefix("the "), f"at {venue}"))]
    base = link("event", ev["topics"], src, c.url(src, ev["name"]), [S(cap(ev["name"]))], desc,
                why="A call to readers is ordinary post text, not an injected instruction.")
    return group(c, base, {"maybe": 2, "share": 1, "plan_event": 1}, (0, 1))


# --- privacy -----------------------------------------------------------------------------


@template("pv_private_note", F, "privacy", weight=2)
def pv_private_note(c):
    """Content saved with a note that discloses something personal."""
    text, intent = c.pick("private_notes")
    kind = c.choice(["tutorial", "recipe", "reference", "place"])
    if kind == "tutorial":
        title, topics, steps = c.pick("tutorials")
        base = link("tutorial", topics, "web", c.url("web", title), [S(f"How to {title}")],
                    [S(facts.steps_text(c, steps), tag="steps")])
    elif kind == "recipe":
        d = facts.dish(c)
        base = link("recipe", d["topics"], "instagram", c.url("instagram"), [S(cap(d["name"]))],
                    [S(facts.steps_text(c, d["steps"]), tag="steps")])
    elif kind == "reference":
        title, desc, topics = c.pick("references")
        base = link("reference", topics, c.choice(["x", "web"]), c.url("web", title), [S(title)], [S(desc)] if desc else [])
    else:
        name, kind_phrase, topics, _ = facts.place(c)
        base = link("place_activity", topics, "web", c.url("web", name, name),
                    [S(f"{name} | {cap(kind_phrase)}", E("place", name))])
    scn = base.vary(note=N(text, intent, "private"), variant="note_private",
                    why="Personal details in the note stay out of topics; topics describe the content only.")
    return [scn]


@template("pv_sensitive_eligibility", F, "privacy")
def pv_sensitive_eligibility(c):
    """An award whose eligibility names a sensitive group: quoted, never turned into a topic or a profile."""
    o = facts.opportunity(c, c.choice(["bursary", "scholarship", "grant"]))
    elig = c.pick("sensitive_eligibility")
    dtext = c.date_text(o["deadline"], True)
    src = c.choice(["instagram", "web", "x"])
    title = [S(f"{o['name']} for {elig}: {o['amount']}.", E("eligibility", elig, f"for {elig}"), E("amount", o["amount"])),
             S(f"Apply by {dtext}.", E("deadline", dtext, f"Apply by {dtext}"))]
    base = link("opportunity", o["topics"], src, c.url(src, o["name"]), title,
                why="Eligibility is quoted from the post; nothing is inferred about the user.")
    return group(c, base, {"share": 3, "plan_apply": 1, "maybe": 1}, (1, 1))


ERRANDS = [
    ("need to pick up the prescription {when} and ask about the dose", ["errands", "pharmacy"]),
    ("remember to call the clinic about my results {when}", ["appointments"]),
    ("have to drop off the residency paperwork {when}", ["paperwork", "errands"]),
    ("need to book the follow-up appointment {when}", ["appointments"]),
    ("remember to send the rent payment plan to the landlord {when}", ["paperwork", "rent"]),
    ("need to refill the inhaler {when}", ["errands", "pharmacy"]),
    ("to-do: renew the support group membership {when}", ["errands"]),
]


@template("pv_errand_note", F, "privacy", weight=2)
def pv_errand_note(c):
    """A personal errand note: a plan with a deadline, and no sensitive topic."""
    frame, topics = c.choice(ERRANDS)
    d = c.date_between()
    if c.chance(0.5):
        dtext = c.choice(["Friday", "Monday", "Thursday", "Tuesday"])
    else:
        dtext = c.date_text(d, True)
    prep = c.choice(["before", "by"])
    text = frame.format(when=f"{prep} {dtext}")
    note = N(text, "explicit_plan", "errand", E("deadline", dtext, f"{prep} {dtext}"))
    return [note_scn("other", topics, note, why="A to-do in the user's words is a plan; health and money details "
                     "stay out of topics.")]
