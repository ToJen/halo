"""v1.2, train only. Target B: teasers with too little detail (family ambiguous_no_action).

Dev errors of the Halo-trained model (results/halo-full/REPORT.md): announcements that an internship, contest or
fellowship is on its way, with no date, place, amount or eligibility, were read as content type `other`, action
`none` and ambiguity `no_user_note`. v1.0 train had 15 event teasers and no opportunity teaser. Per
schema/README.md the title still says what kind of thing it is (opportunity for internships, contests,
fellowships, grants, residencies; event for fairs, socials, markets, runs); with nothing to ground, ambiguity is
`insufficient_detail`, which outranks `no_user_note`, so also with no note; the action is plain `review`
(`review_opportunity` needs a grounded detail); intent comes from the note as usual, so a firm plan ("signed up
for the waitlist") is explicit_plan. Each group: the teaser with no note or a loose note, often a sibling with a
firm plan, sometimes another loose sibling. Teaser wordings differ from every held-out one.
"""

from __future__ import annotations

from gen import facts
from gen.core import S, link, template, with_note
from gen.families.common import emoji
from gen.families.v12_common import V12, fits, note12

F = "ambiguous_no_action"
OPP_KINDS = [
    ("internship", ["internship"]), ("paid internship", ["internship"]), ("fellowship", ["fellowship"]),
    ("research fellowship", ["research fellowship"]), ("artist residency", ["artist residency"]),
    ("writing residency", ["writing residency"]), ("scholarship", ["scholarship"]), ("bursary", ["bursary"]),
    ("microgrant program", ["community grant"]), ("photo contest", ["photography contest"]),
    ("poetry contest", ["poetry contest"]), ("short film contest", ["film contest"]), ("hackathon", ["hackathon"]),
    ("mentorship program", ["mentorship"]), ("apprenticeship", ["apprenticeship"]),
    ("open call for muralists", ["open call", "public art"]), ("pitch competition", ["pitch competition"]),
    ("design contest", ["design contest"]),
]
EVENT_KINDS = [
    ("winter social", ["social event"]), ("spring fair", ["spring fair", "community event"]),
    ("night market", ["night market", "street food"]), ("open mic series", ["open mic", "live music"]),
    ("charity fun run", ["fun run", "running"]), ("book fair", ["book fair", "books"]),
    ("film festival", ["film festival", "movies"]), ("craft fair", ["craft fair", "handmade goods"]),
    ("summer concert series", ["concert series", "live music"]), ("garden tour", ["garden tour", "gardening"]),
]
LOOSE = {"t11_keep": 2, "t11_wish": 2, "t11_hedge": 2, "t11_social": 1, "t12_social": 2, "t12_keep": 1}


def _teaser(c, ctype: str, kinds: list, domain: str) -> list:
    what, topics = c.choice(kinds)
    org = facts.org(c)
    frame, _ = c.choice(fits(c, "t12_teaser_frames", {domain}))
    src = c.choice(["instagram", "tiktok", "x", "web"])
    base = link(ctype, topics, src, c.url(src, f"{org} {what}"), [S(frame.format(org=org, what=what) + emoji(c, 0.3))],
                why=f"The title says what kind of thing is coming ({ctype}), but nothing can be grounded yet: "
                    "insufficient_detail, which outranks no_user_note, and a plain review.")
    domains, used = {domain}, set()
    rows = []
    if c.chance(0.5):
        rows.append(with_note(base, None, "no_note"))
    else:
        pool = c.weighted(LOOSE)
        used.add(pool)
        rows.append(with_note(base, note12(c, pool, domains)))
    if c.chance(0.6):
        rows.append(with_note(base, note12(c, "t12_teaser_firm", domains)))
    if c.chance(0.3):
        pool = c.weighted({p: w for p, w in LOOSE.items() if p not in used})
        rows.append(with_note(base, note12(c, pool, domains)))
    return rows


@template("an12_teaser_opp", F, "teaser", weight=3, **V12)
def teaser_opp(c):
    """Target B. An internship, fellowship, residency, grant, contest or program announced with no details:
    opportunity, insufficient_detail, review; no note, a loose note or a firm plan."""
    return _teaser(c, "opportunity", OPP_KINDS, "apply")


@template("an12_teaser_event", F, "teaser", weight=1, **V12)
def teaser_event(c):
    """Target B. A fair, social, market, run or series announced with no date, place or price: event,
    insufficient_detail, review; no note, a loose note or a firm plan."""
    return _teaser(c, "event", EVENT_KINDS, "event")
