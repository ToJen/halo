"""Fact builders shared by templates: what a scenario is about, never how it is phrased.

Templates own their sentence frames; these functions only pick consistent
facts (a dish and its steps, an event's venue/date/price, an opportunity's
award/deadline/eligibility) from the split's pool shards and the generic
vocabulary.
"""

from __future__ import annotations

from datetime import date

from gen import pools
from gen.core import Ctx, cap, fmt_date, fmt_money, join_list

# --- food --------------------------------------------------------------------------


def dish(c: Ctx) -> dict:
    kind = c.weighted({"main": 6, "bake": 3, "drink": 1})
    if kind == "main":
        protein, p_topic = c.choice(pools.PROTEINS)
        veg = c.choice(pools.VEGETABLES)
        flavour, f_topic = c.choice(pools.FLAVOURS)
        form, form_topic, steps = c.choice(pools.FORMS)
        name = c.choice([f"{flavour} {protein} {form}", f"{protein} and {veg} {form}", f"{flavour} {veg} and {protein} {form}"])
        topics = [p_topic, form_topic] + ([f_topic] if c.chance(0.4) and f_topic not in (p_topic, form_topic) else [])
        steps = [s.format(p=protein, v=veg, f=flavour) for s in steps]
        ingredients = [protein, veg, flavour, c.choice(["garlic", "onion", "ginger", "spring onions", "lime", "rice"])]
    elif kind == "bake":
        name, topics, steps = c.choice(pools.BAKES)
        ingredients = []
    else:
        name, topics, steps = c.choice(pools.DRINKS)
        ingredients = []
    return {"kind": kind, "name": name, "topics": list(topics)[:3], "steps": list(steps), "ingredients": ingredients,
            "minutes": c.choice([15, 20, 25, 30, 35, 40, 45, 60]), "serves": c.choice([2, 4, 6])}


# --- steps formatting -----------------------------------------------------------------


def steps_text(c: Ctx, steps: list[str], style: str | None = None) -> str:
    style = style or c.choice(["numbered", "step", "prose", "first_then", "arrows", "bullets"])
    if style == "numbered":
        return " ".join(f"{i}. {cap(s)}" for i, s in enumerate(steps, 1)) + "."
    if style == "step":
        return " ".join(f"Step {i}: {s}." for i, s in enumerate(steps, 1))
    if style == "prose":
        return cap(", then ".join(steps[:-1]) + ", and finally " + steps[-1]) + "."
    if style == "first_then":
        mids = " ".join(f"Then {s}." for s in steps[1:-1])
        return f"First, {steps[0]}. {mids} Finally, {steps[-1]}.".replace("  ", " ")
    if style == "arrows":
        return " → ".join(steps) + "."
    return " ".join(f"• {cap(s)}" for s in steps) + "."


# --- people, orgs, places -----------------------------------------------------------------


def org(c: Ctx) -> str:
    return f"{c.pick('towns')} {c.choice(pools.ORG_SUFFIXES)}" if c.chance(0.5) else c.pick("orgs")


STREETS = ["Birch", "Larch", "Quarry", "Harbour", "Mill", "Orchard", "Station", "Market", "Kiln", "Ferry", "Rope",
           "Granary", "Cooper", "Tannery", "Foundry", "Mason", "Wharf", "Linden", "Hazelnut", "Beacon"]
STREET_TYPES = ["Street", "Road", "Avenue", "Lane", "Way", "Row"]


def address(c: Ctx) -> str:
    return f"{c.randint(2, 980)} {c.choice(STREETS)} {c.choice(STREET_TYPES)}"


def price(c: Ctx, lo: int, hi: int, styles: list[str] | None = None, step: int = 5, cents: bool = False) -> str:
    return c.money(lo, hi, styles=styles, step=step, cents=cents)


CAFE_KINDS = {"bakery", "coffee roaster", "tea house", "gelato shop", "brunch café", "soup and sandwich café",
              "listening bar"}
FOOD_KINDS = {
    "Thai restaurant", "bao and dumpling spot", "bakery", "seafood bar", "soup and sandwich café", "taqueria",
    "barbecue joint", "pho shop", "brunch café", "okonomiyaki bar", "vegetarian restaurant", "gelato shop", "dosa house",
    "late-night ramen bar", "coffee roaster", "tea house", "Persian restaurant", "wood-fired pizza place", "retro diner",
    "food market hall", "listening bar",
}


def place(c: Ctx, food: bool | None = None) -> tuple[str, str, list[str], bool]:
    """(name, kind, topics, is_food) from the split's places, optionally only food or only non-food places."""
    for _ in range(50):
        name, kind, topics = c.pick("places")
        is_food = kind in FOOD_KINDS
        if food is None or food == is_food:
            return name, kind, list(topics), is_food
    return name, kind, list(topics), is_food


# --- events -------------------------------------------------------------------------------

CRAFTS = [
    ("pottery wheel", ["pottery", "ceramics"]), ("block printing", ["block printing", "printmaking"]),
    ("bread baking", ["bread baking", "baking class"]), ("knife skills", ["knife skills", "cooking class"]),
    ("watercolor", ["watercolor", "painting"]), ("embroidery", ["embroidery", "crafts"]),
    ("candle making", ["candle making", "crafts"]), ("bike maintenance", ["bike maintenance", "cycling"]),
    ("visible mending", ["mending", "sewing"]), ("dumpling folding", ["dumplings", "cooking class"]),
    ("terrarium building", ["terrariums", "plants"]), ("beginner woodcarving", ["woodcarving", "woodworking"]),
    ("film photography", ["film photography", "photography"]), ("calligraphy", ["calligraphy", "lettering"]),
    ("sourdough", ["sourdough", "bread baking"]), ("macrame", ["macrame", "crafts"]),
]
MEETUPS = [
    ("Python beginners meetup", ["python", "coding meetup"]), ("language exchange night", ["language exchange", "language learning"]),
    ("board game night", ["board games", "game night"]), ("trivia night", ["trivia", "pub quiz"]),
    ("sketch crawl", ["sketching", "drawing"]), ("run club social run", ["run club", "running"]),
    ("knit night", ["knitting", "knit night"]), ("chess club open evening", ["chess", "chess club"]),
    ("indie game showcase", ["indie games", "game showcase"]), ("budgeting basics workshop", ["budgeting", "personal finance"]),
    ("open mic night", ["open mic", "live music"]), ("parents and toddlers playgroup", ["playgroup", "toddler activities"]),
    ("puppy social hour", ["puppies", "dog socialization"]), ("repair café", ["repair cafe", "fixing things"]),
    ("film club screening", ["film club", "movies"]), ("book swap", ["book swap", "books"]),
]
OUTDOOR = [
    ("5K fun run", ["5k race", "running"], (20, 50)), ("10K race", ["10k race", "running"], (30, 70)),
    ("half marathon", ["half marathon", "running"], (60, 120)), ("trail run", ["trail running", "running"], (30, 80)),
    ("night market", ["night market", "street food"], None), ("farmers market", ["farmers market", "local produce"], None),
    ("craft fair", ["craft fair", "handmade goods"], None), ("kite festival", ["kite festival", "family outing"], None),
    ("beach cleanup", ["beach cleanup", "volunteering"], None), ("tree planting day", ["tree planting", "volunteering"], None),
    ("sunrise yoga in the park", ["yoga", "outdoor fitness"], (5, 20)), ("guided bird walk", ["birdwatching", "nature walk"], (0, 15)),
    ("food truck festival", ["food trucks", "street food"], None), ("outdoor movie night", ["outdoor movie", "movies"], (0, 15)),
    ("stargazing evening", ["stargazing", "astronomy"], (0, 20)), ("group bike ride", ["group ride", "cycling"], None),
]


def event(c: Ctx, family: str | None = None) -> dict:
    """An event's facts. family: 'concert', 'class', 'meetup', 'outdoor', 'webinar' or None for any."""
    family = family or c.weighted({"concert": 2, "class": 3, "meetup": 3, "outdoor": 4, "webinar": 1})
    town = c.pick("towns")
    d = c.date_between()
    ev = {"family": family, "town": town, "date": d, "time": c.choice(["7 pm", "6:30 pm", "10 am", "9 am", "2 pm", "8 pm", "11 am"]),
          "price": None, "free": False, "elig": None, "venue": None, "online": False}
    if family == "concert":
        band = c.pick("bands")
        ev.update(name=f"{band} live", venue=c.pick("venues_indoor"), topics=["live music", c.choice(["concert", "indie music", "folk music", "jazz", "rock music"])],
                  price=price(c, 15, 60), band=band)
    elif family == "class":
        craft, topics = c.choice(CRAFTS)
        ev.update(name=c.choice([f"Intro to {craft} workshop", f"{cap(craft)} class for beginners", f"{cap(craft)} night"]),
                  venue=c.pick("venues_indoor"), topics=topics, price=price(c, 25, 110),
                  elig=c.pick("audience") if c.chance(0.35) else None, craft=craft)
    elif family == "meetup":
        name, topics = c.choice(MEETUPS)
        ev.update(name=cap(name), venue=c.pick("venues_indoor"), topics=topics)
        if c.chance(0.5):
            ev["free"] = True
        elif c.chance(0.6):
            ev["price"] = price(c, 5, 20)
    elif family == "outdoor":
        name, topics, rng = c.choice(OUTDOOR)
        ev.update(name=f"{town} {name}" if c.chance(0.6) else cap(name), venue=c.pick("venues_outdoor"), topics=topics)
        if rng is None or rng[0] == 0 and c.chance(0.5):
            ev["free"] = c.chance(0.7)
        else:
            ev["price"] = price(c, max(rng[0], 5), rng[1])
        if c.chance(0.35):
            ev["elig"] = c.pick("audience")
    else:  # webinar
        subject, topics = c.choice([("first-time home budgeting", ["budgeting", "webinar"]), ("container gardening", ["container gardening", "webinar"]),
                                    ("getting started with Python", ["python", "webinar"]), ("travel hacking basics", ["travel planning", "webinar"]),
                                    ("raising backyard chickens", ["backyard chickens", "webinar"]), ("writing a children's book", ["writing", "webinar"])])
        ev.update(name=f"Webinar: {subject}", venue=None, online=True, topics=topics, free=c.chance(0.6))
        if not ev["free"]:
            ev["price"] = price(c, 10, 40)
    return ev


def price_or_free(c: Ctx, ev: dict) -> str | None:
    if ev["free"]:
        return c.choice(pools.FREE_PHRASES)
    return ev["price"]


# --- opportunities ----------------------------------------------------------------------------

OPP_KINDS = {
    "scholarship": ["Future Leaders Scholarship", "Community Scholarship", "STEM Scholarship", "Arts Scholarship",
                    "Trades Scholarship", "Green Futures Scholarship", "First Steps Scholarship"],
    "grant": ["Community Microgrants", "Neighbourhood Project Grants", "Small Arts Grants", "Seed Grants", "Green Streets Grants"],
    "bursary": ["Learning Bursary", "Return to School Bursary", "Book and Supplies Bursary", "Travel Bursary"],
    "contest": ["photo contest", "short story contest", "baking contest", "poster design contest", "short film contest",
                "poetry contest", "recipe contest"],
    "fellowship": ["artist residency", "coding fellowship", "writing residency", "community research fellowship"],
    "internship": ["summer internship", "paid internship", "co-op placement"],
    "job": ["barista", "line cook", "bike mechanic", "bookseller", "camp counsellor", "swim instructor", "dog walker",
            "front desk associate", "delivery rider", "library page", "farm hand", "kitchen porter", "gardener",
            "museum guide", "sales associate"],
    "lottery": ["community garden plot lottery", "market stall lottery", "allotment waitlist draw"],
    "open_call": ["open call for zine submissions", "open call for mural artists", "call for workshop proposals",
                  "open call for local musicians"],
    "pitch": ["pitch competition", "hackathon", "student startup challenge"],
}
OPP_TOPICS = {
    "scholarship": ["scholarship"], "grant": ["community grant"], "bursary": ["bursary"], "contest": [],
    "fellowship": [], "internship": ["internship"], "job": [], "lottery": ["community garden"], "open_call": ["open call"],
    "pitch": [],
}
CONTEST_TOPICS = {"photo contest": "photography contest", "short story contest": "writing contest", "baking contest": "baking contest",
                  "poster design contest": "design contest", "short film contest": "film contest", "poetry contest": "poetry contest",
                  "recipe contest": "recipe contest", "artist residency": "artist residency", "coding fellowship": "coding fellowship",
                  "writing residency": "writing residency", "community research fellowship": "research fellowship",
                  "pitch competition": "pitch competition", "hackathon": "hackathon", "student startup challenge": "startup challenge"}
JOB_TOPICS = {"barista": "barista job", "line cook": "cooking job", "bike mechanic": "bike mechanic job", "bookseller": "bookshop job",
              "camp counsellor": "summer camp job", "swim instructor": "swim instructor job", "dog walker": "dog walking job",
              "front desk associate": "front desk job", "delivery rider": "delivery job", "library page": "library job",
              "farm hand": "farm job", "kitchen porter": "kitchen job", "gardener": "gardening job", "museum guide": "museum job",
              "sales associate": "retail job"}


def eligibility(c: Ctx, kind: str, label: str) -> str:
    """An eligibility phrase from the split's shard that fits the opportunity (a contest's label, else its kind)."""
    for want in (label, kind):
        fits = [text for text, tags in c.shard("eligibility") if want in tags]
        if fits:
            return c.choice(fits)
    return c.pick("eligibility")[0]


def opportunity(c: Ctx, kind: str | None = None) -> dict:
    kind = kind or c.weighted({"scholarship": 3, "grant": 2, "bursary": 1, "contest": 3, "fellowship": 1, "internship": 1,
                               "job": 3, "lottery": 1, "open_call": 1, "pitch": 1})
    employer = None
    if kind == "job":
        employer, roles = c.pick("employers")
        label = c.choice(roles)
    else:
        label = c.choice(OPP_KINDS[kind])
    o = {"kind": kind, "label": label, "org": org(c), "deadline": c.date_between("2026-04-01", "2027-09-30"),
         "elig": eligibility(c, kind, label), "amount": None, "town": c.pick("towns")}
    if kind in ("scholarship", "bursary"):
        o["amount"] = c.money(500, 10000, step=250 if kind == "scholarship" else 100)
        o["name"] = f"{o['org']} {label}"
        o["topics"] = OPP_TOPICS[kind] + [c.choice(["higher education", "student funding", "tuition", "college"])]
    elif kind == "grant":
        o["amount"] = c.money(500, 15000, step=250)
        o["name"] = f"{o['org']} {label}"
        o["topics"] = [c.choice(["community grant", "arts grant", "project grant"]), c.choice(["community projects", "local arts", "neighbourhood projects"])]
    elif kind in ("contest", "pitch"):
        o["amount"] = c.money(100, 5000, step=50)
        o["name"] = f"{o['org']} {label}"
        o["topics"] = [CONTEST_TOPICS[label]] + ([c.choice(["prize", "competition"])] if c.chance(0.5) else [])
    elif kind == "fellowship":
        o["amount"] = c.money(1000, 12000, step=500)
        o["name"] = f"{o['org']} {label}"
        o["topics"] = [CONTEST_TOPICS[label], "stipend"]
    elif kind == "internship":
        o["amount"] = c.money(1500, 9000, step=500)
        o["name"] = f"{o['org']} {label}"
        o["topics"] = ["internship", c.choice(["summer work", "work experience"])]
    elif kind == "job":
        o["employer"] = employer
        o["amount"] = c.choice([f"{c.money(16, 28, step=1, cents=True)}/hour", f"{c.money(16, 28, step=1)} per hour",
                                f"{c.money(16, 28, step=1)} an hour"])
        o["name"] = f"{label} at {o['employer']}"
        o["topics"] = [JOB_TOPICS[label], c.choice(["part-time work", "hiring", "local jobs"])]
    elif kind == "lottery":
        o["amount"] = c.money(20, 90, step=5)
        o["name"] = f"{o['town']} {label}"
        o["topics"] = ["community garden" if "garden" in label or "allotment" in label else "market stall", "lottery"]
        o["elig"] = f"residents of {o['town']}"
    else:  # open_call
        o["amount"] = c.choice(["free to submit", "Free to apply", None])
        o["name"] = f"{o['org']} {label}"
        o["topics"] = ["open call", c.choice(["zines", "public art", "workshops", "local music"])]
    return o


# --- misc ---------------------------------------------------------------------------------------


def date_phrase(c: Ctx, d: date, year: bool) -> str:
    return c.date_text(d, year=year)


def money_text(amount: float, style: str) -> str:
    return fmt_money(amount, style)


def listing(items: list[str]) -> str:
    return join_list(items)


def day(d: date, style: str) -> str:
    return fmt_date(d, style)
