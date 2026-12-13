"""Family ambiguous_no_action: readable but vague, or content with nothing to act on.

Teaches restraint: no guessed content type, no invented entities, and `none` for entertainment, other and
unknown content unless the user's own note is explicit.
"""

from __future__ import annotations

from gen import facts
from gen.core import N, S, cap, link, note_scn, template
from gen.families.common import emoji, filler, group

F = "ambiguous_no_action"
SOCIAL = ["tiktok", "instagram", "x"]
SHOPPING = ["oat milk", "coffee filters", "AA batteries", "dish soap", "rice", "lemons", "bin bags", "dog treats",
            "printer paper", "sponges", "frozen peas", "tortillas", "cat litter", "light bulbs", "olive oil", "eggs",
            "laundry pods", "tea bags", "peanut butter", "bread flour", "masking tape", "sticky notes", "apples", "yogurt"]
REACTIONS = ["Watched it twice already.", "The ending got me.", "Can't stop humming it.", "No spoilers please.",
             "This deserves more views.", "Saw it with zero expectations.", "My whole feed is this now."]
QUESTION_BODIES = ["Saw this on my feed and now I'm confused.", "Genuinely asking, no idea what this is.",
                   "Posting here because nobody in my group chat knows either.", "Found it while scrolling, need answers."]


def vague_note(c) -> "N":
    text = c.pick("vague_notes")
    return N(text.format(name=c.pick("people")) if "{name}" in text else text, "unknown", "vague")


def _maybe_note(c, base, opts=None):
    """Base row, sometimes with a vague or sharing note, plus at most one note variant."""
    first = base.vary(note=vague_note(c), variant="note_vague") if c.chance(0.15) else base
    return group(c, first, opts or {"share": 3, "maybe": 2, "none": 1}, (0, 1))


@template("an_vague_caption", F, "vague")
def vague_caption(c):
    """A social caption with no subject at all."""
    src = c.choice(SOCIAL)
    text = cap(c.pick("vague_captions")) + emoji(c, 0.6)
    base = link("unknown", [], src, c.url(src), [S(text)], vague=True,
                why="The caption says nothing about what the post is: unknown, no topics, no action.")
    return _maybe_note(c, base)


@template("an_vague_video_title", F, "vague")
def vague_video_title(c):
    """A video title that only teases."""
    text = cap(c.pick("vague_captions")) + c.choice(["", " (part 2)", " (part 3)", " | full video", " #shorts"])
    base = link("unknown", [], "youtube", c.url("youtube"), [S(text)], vague=True,
                why="A teaser title with no subject: unknown.")
    return _maybe_note(c, base)


@template("an_vague_note", F, "vague_note", weight=4)
def vague_note_row(c):
    """A standalone note with no subject."""
    return [note_scn("unknown", [], vague_note(c), vague=True,
                     why="A note with no subject. It is the user's own text, so ambiguity is insufficient_detail.")]


@template("an_meme_post", F, "meme")
def meme_post(c):
    """A meme with a clear subject: entertainment, nothing to do."""
    text, topics = c.pick("memes")
    src = c.choice(SOCIAL + ["reddit"])
    base = link("entertainment", topics, src, c.url(src, text), [S(cap(text) + emoji(c, 0.7))],
                why="A meme is something to enjoy: entertainment, action none.")
    return _maybe_note(c, base)


@template("an_media_share", F, "media")
def media_share(c):
    """A video, song or show, saved with a hedging or sharing note, or none."""
    title, desc, topics = c.pick("entertainment")
    src = c.choice(["youtube", "tiktok", "instagram"])
    base = link("entertainment", topics, src, c.url(src), [S(title)], [S(desc)] if desc else [],
                why="Something to watch or listen to: entertainment, action none.")
    return group(c, base, {"share": 3, "maybe": 3, "reference": 1}, (1, 2), base_note={"none": 6, "share": 2, "maybe": 2})


@template("an_media_discussion", F, "media")
def media_discussion(c):
    """A forum or short post reacting to a film, album or game."""
    title, _, topics = c.pick("entertainment")
    src = c.choice(["reddit", "x"])
    body = [S(r) for r in c.sample(REACTIONS, 2)]
    base = link("entertainment", topics, src, c.url(src, title), [S(title)], (), body if src == "reddit" else (),
                why="A reaction post about something to watch: entertainment.")
    return group(c, base, {"share": 2, "maybe": 2}, (0, 1))


@template("an_product_waitlist", F, "other")
def product_waitlist(c):
    """A product page with no price shown."""
    product, topics, _ = c.pick("products")
    brand = c.pick("brands")
    desc = [S(c.choice(["Sold out. Join the waitlist to hear when it's back.", "Coming soon.",
                        "Currently unavailable in your region.", "New colours arriving later this season."]))]
    base = link("other", topics, "web", c.url("web", product, brand), [S(f"{cap(product)} | {brand}")], desc,
                why="A product page: other, and nothing to act on.")
    return group(c, base, {"maybe": 3, "share": 2}, (0, 1))


@template("an_local_news", F, "other")
def local_news(c):
    """A local news headline."""
    text, topics = c.pick("news")
    town = c.pick("towns")
    headline = text.format(town=town)
    src = c.choice(["web", "x"])
    base = link("other", topics, src, c.url(src, headline, town), [S(headline)],
                [S(c.choice(["Read the full story.", "Updated this morning.", "More details to follow."]))] if c.chance(0.6) else [],
                why="A news item: readable but no category fits, so other with no action.")
    return group(c, base, {"share": 3, "maybe": 1}, (0, 1))


@template("an_quote_card", F, "other")
def quote_card(c):
    """A quote graphic caption."""
    quote = c.pick("quotes")
    src = c.choice(["instagram", "x", "tiktok"])
    base = link("other", ["quotes", "motivation"], src, c.url(src), [S(quote + emoji(c, 0.4))],
                why="A quote to read, not a thing to do: other, action none.")
    return group(c, base, {"maybe": 2, "share": 2, "reference": 1}, (0, 1))


@template("an_opportunity_teaser", F, "teaser")
def opportunity_teaser(c):
    """An opportunity announced with no details yet."""
    org = facts.org(c)
    kind, topics = c.choice([("scholarship", ["scholarship"]), ("grant program", ["community grant"]),
                             ("fellowship", ["fellowship"]), ("contest", ["contest"]), ("internship", ["internship"])])
    src = c.choice(SOCIAL + ["web"])
    text = c.choice([f"{org} {kind} applications open soon. Stay tuned!", f"Big news: the {org} {kind} is coming back.",
                     f"Our {kind} returns, details next week!"])
    base = link("opportunity", topics, src, c.url(src, f"{org} {kind}"), [S(text + emoji(c, 0.3))],
                why="An opportunity with nothing to ground yet: insufficient_detail, plain review.")
    return group(c, base, {"maybe": 2, "share": 2, "plan_apply": 1}, (0, 1))


@template("an_event_teaser", F, "teaser")
def event_teaser(c):
    """An event teaser with no date, place or price."""
    org = facts.org(c)
    src = c.choice(SOCIAL)
    text = c.choice([f"Save the date! The {org} spring social is coming, details soon.",
                     f"Something fun is coming from {org}. Watch this space.",
                     f"The {org} summer party is back, more info soon."])
    base = link("event", ["party" if "party" in text else "social event"], src, c.url(src), [S(text + emoji(c, 0.4))],
                why="An event with no date, place or price: insufficient_detail.")
    return group(c, base, {"maybe": 2, "share": 2}, (0, 1))


@template("an_partial_metadata_text", F, "partial")
def partial_metadata_text(c):
    """Partial metadata: only a generic platform string was read."""
    src = c.choice(["tiktok", "instagram", "youtube"])
    base = link("unknown", [], src, c.url(src), (), [S(c.pick("partial_descriptions"))], status="partial", vague=True,
                why="Only a generic platform string was read: too vague to classify.")
    return group(c, base, {"share": 2, "none": 1}, (0, 1))


@template("an_shopping_note", F, "list_note", weight=2)
def shopping_note(c):
    """A bare shopping list typed as a note."""
    items = c.sample(SHOPPING, c.randint(3, 6))
    text = c.choice([", ".join(items), "buy: " + ", ".join(items), "• " + " • ".join(items)])
    return [note_scn("other", ["groceries" if c.chance(0.6) else "errands"], N(text, "unknown", "list"),
                     why="A list with no stated plan: other, intent unknown, no action.")]


@template("an_question_post", F, "question")
def question_post(c):
    """A forum post asking what something is, with no subject."""
    title = c.pick("questions")
    base = link("unknown", [], "reddit", c.url("reddit", title), [S(title)], (), [S(c.choice(QUESTION_BODIES))], vague=True,
                why="A question with no subject: unknown.")
    return group(c, base, {"share": 1, "none": 1}, (0, 1))


@template("an_note_media", F, "media_note", weight=3)
def note_media(c):
    """A note naming something to watch or hear."""
    title, _, topics = c.pick("entertainment")
    who = c.pick("people")
    text = c.choice([f"the video {who} mentioned: {title}", f"watch later: {title}", f"{title} (from {who})"])
    return [note_scn("entertainment", topics, N(text, "unknown", "media"),
                     why="Something to watch, named in a note: entertainment, no action.")]


@template("an_note_quote", F, "list_note", weight=2)
def note_quote(c):
    """A quote the user typed into a note."""
    quote = c.pick("quotes")
    text = c.choice([f"quote I liked: {quote}", f'"{quote}"', f"{quote} (saw it on a poster)"])
    return [note_scn("other", ["quotes"], N(text, "unknown", "quote"), why="A quote kept as a note: other, no action.")]


@template("an_note_meme", F, "media_note", weight=2)
def note_meme(c):
    """A meme described in a note."""
    text, topics = c.pick("memes")
    note = N(c.choice([f"lol {text}", f"{text} 😂", f"the meme about {text}"]), "unknown", "meme")
    return [note_scn("entertainment", topics, note, why="A joke to enjoy: entertainment.")]
