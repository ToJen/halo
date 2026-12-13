"""v1.1, train only. Opportunity versus event, as hard pairs (family opportunity_extraction).

Dev failure: competitions with a registration deadline and a prize were labelled event (opportunity recall 17
of 25). schema/README.md: an `opportunity` is something to apply for or enter (contest, hackathon, grant,
scholarship, job, stall application), an `event` is something that happens at a specific time (concert,
meetup, festival, screening, sale). Each group pairs the two on one subject: the contest with its entry
deadline and prize (opportunity, review_opportunity) and the show, screening or sale with its date and ticket
price (event, review). The contest side sometimes has a date and venue too, and the event side sometimes a
booking deadline, so neither a date nor a deadline decides the type: entering for a prize or pay does.
"""

from __future__ import annotations

from datetime import timedelta

from gen import facts
from gen.core import E, S, cap, link, template, with_note
from gen.families.common import emoji
from gen.families.v11_common import LOOSE, at, free_sent, money11, note11, price_sent

F = "opportunity_extraction"


def _prize(c) -> str:
    return money11(c, 200, 5000, step=50, range_p=0)


def _ticket(c) -> str:
    return money11(c, 8, 35)


def _elig(c, kind: str, label: str) -> tuple[str, E]:
    who = facts.eligibility(c, kind, label)
    return f"Eligible: {who}.", E("eligibility", who, f"Eligible: {who}")


def _event_side(c, title: str, topics: list[str], lead_sents: list, d, venue: str, money: S | None, src: str,
                book_by: bool = True) -> object:
    where, place = at(venue)
    dtext = c.date_text(d, True)
    sents = [*lead_sents, S(f"{dtext} {where}.", E("event_date", dtext), place)]
    if book_by and c.chance(0.5):
        dl = c.date_text(d - timedelta(days=c.randint(3, 20)), True)
        sents.append(S(f"Book seats by {dl}.", E("deadline", dl, f"Book seats by {dl}")))
    if money is not None:
        sents.append(money)
    return link("event", topics, src, c.url(src, title), [S(title + emoji(c, 0.3))], sents,
                why="Something that happens at a set time, with a ticket price: event, even next to a contest.")


def _pair(c, opp, ev) -> list:
    out = [opp, ev]
    if c.chance(0.4):
        if c.chance(0.5):
            note = note11(c, c.weighted({"t11_firm": 2, **LOOSE}), {"apply"})
            out.append(with_note(opp, note))
        else:
            note = note11(c, c.weighted({"t11_firm": 2, **LOOSE}), {"event"})
            out.append(with_note(ev, note))
    return out


CONTESTS = {"hackathon": 2, "bake": 1, "film": 1, "music": 1, "photo": 1, "writing": 1, "talent": 2, "cookoff": 2}


def _held_on(c, lead: str, d, venue: str) -> S:
    """The contest's own date and venue ('Demo day on <date> at <venue>.'): still an opportunity."""
    dtext = c.date_text(d, True)
    where, place = at(venue)
    return S(f"{lead} {dtext} {where}.", E("event_date", dtext, f"{lead} {dtext}"), place)


@template("op11_contest_vs_show", F, "contest_pair", weight=3, train_only=True)
def contest_vs_show(c):
    """A contest to enter (deadline, prize) next to a show, screening or sale on the same subject (date, tickets)."""
    theme = c.weighted(CONTESTS)
    org, town = facts.org(c), c.pick("towns")
    dl = c.date_between("2026-04-01", "2027-08-31")
    show = dl + timedelta(days=c.randint(7, 45))
    src = c.choice(["web", "instagram", "x"])
    prize, ticket = _prize(c), _ticket(c)
    indoor = c.pick("venues_indoor")
    dlt = c.date_text(dl, True)
    why = "Something to enter for a prize: opportunity, with its deadline and prize quoted."
    if theme == "hackathon":
        title = f"{org} Civic Hackathon"
        elig_s, elig_e = _elig(c, "pitch", "hackathon")
        sents = [S(f"Teams of up to four build tools for {town}."), S(f"Entries due {dlt}.", E("deadline", dlt, f"Entries due {dlt}")),
                 *([_held_on(c, "Demo day on", show - timedelta(days=c.randint(1, 5)), c.pick("venues_indoor"))] if c.chance(0.5) else []),
                 S(f"The winning team takes home {prize}.", E("amount", prize, f"takes home {prize}")), S(elig_s, elig_e)]
        opp = link("opportunity", ["hackathon", "competition"], src, c.url(src, title), [S(title)], sents, why=why)
        ev = _event_side(c, f"{org} Demo Night", ["demo night", "tech meetup"],
                         [S("Watch this year's hackathon teams present their projects.")], show, indoor,
                         price_sent(c, "Tickets", ticket), src)
    elif theme == "bake":
        title = f"{town} Bake-Off"
        sents = [S(f"Entry forms due {dlt}.", E("deadline", dlt, f"Entry forms due {dlt}")),
                 S(f"Best in show wins {prize}.", E("amount", prize, f"Best in show wins {prize}"))]
        opp = link("opportunity", ["baking contest", "competition"], src, c.url(src, title), [S(title)], sents, why=why)
        ev = _event_side(c, f"{town} Bake Sale", ["bake sale", "baked goods"], [], show, indoor,
                         price_sent(c, "Treats from", money11(c, 2, 6, range_p=0)), src, book_by=False)
    elif theme == "film":
        title = f"{org} Short Film Prize"
        sents = [S("Call for entries: films under ten minutes."),
                 S(f"Submissions close {dlt}.", E("deadline", dlt, f"Submissions close {dlt}")),
                 S(f"The best short receives {prize}.", E("amount", prize, f"best short receives {prize}"))]
        opp = link("opportunity", ["film contest", "short film"], src, c.url(src, title), [S(title)], sents, why=why)
        ev = _event_side(c, f"{org} Film Night", ["film screening", "movies"], [S("Three short films and a Q&A.")], show,
                         indoor, price_sent(c, "Seats", ticket, " each"), src)
    elif theme == "music":
        band = c.pick("bands")
        title = f"{town} Battle of the Bands"
        sents = [S(f"Demo deadline: {dlt}.", E("deadline", dlt, f"Demo deadline: {dlt}")),
                 S(f"Grand prize: {prize} and a day in the studio.", E("amount", prize, f"Grand prize: {prize}"))]
        opp = link("opportunity", ["band contest", "music competition"], src, c.url(src, title), [S(title)], sents, why=why)
        ev = _event_side(c, f"{band} live", ["live music", "concert"], [], show, indoor, price_sent(c, "Tickets", ticket), src)
    elif theme == "photo":
        title = f"{org} photo contest"
        elig_s, elig_e = _elig(c, "contest", "photo contest")
        sents = [S(f"Upload deadline: {dlt}.", E("deadline", dlt, f"Upload deadline: {dlt}")),
                 S(f"First place gets {prize}.", E("amount", prize, f"First place gets {prize}")), S(elig_s, elig_e)]
        opp = link("opportunity", ["photography contest", "competition"], src, c.url(src, title), [S(cap(title))], sents, why=why)
        money = free_sent(c) if c.chance(0.4) else price_sent(c, "Cost:", money11(c, 5, 25), " per person")
        ev = _event_side(c, f"{org} photo walk", ["photo walk", "photography"], [], show, c.pick("venues_outdoor"), money,
                         src, book_by=False)
    elif theme == "writing":
        title = f"{org} Short Story Prize"
        elig_s, elig_e = _elig(c, "contest", "short story contest")
        sents = [S("Stories up to three thousand words."), S(f"Entries close {dlt}.", E("deadline", dlt, f"Entries close {dlt}")),
                 S(f"The winner receives {prize}.", E("amount", prize, f"winner receives {prize}")), S(elig_s, elig_e)]
        opp = link("opportunity", ["writing contest", "short story"], src, c.url(src, title), [S(title)], sents, why=why)
        ev = _event_side(c, "Author reading and book signing", ["book reading", "books"], [S("Signed copies on sale.")],
                         show, indoor, price_sent(c, "Tickets", ticket), src)
    elif theme == "talent":
        title = f"{org} Talent Show auditions"
        sents = [S(f"Audition sign-ups end {dlt}.", E("deadline", dlt, f"Audition sign-ups end {dlt}")),
                 *([_held_on(c, "Auditions on", dl + timedelta(days=c.randint(3, 10)), indoor)] if c.chance(0.5) else []),
                 S(f"Acts compete for {prize}.", E("amount", prize, f"compete for {prize}"))]
        opp = link("opportunity", ["talent show", "auditions"], src, c.url(src, title), [S(title)], sents, why=why)
        ev = _event_side(c, f"{org} Talent Show", ["talent show", "live show"], [S("Twelve acts, one night.")], show, indoor,
                         price_sent(c, "Tickets", ticket), src)
    else:  # cook-off: the contest itself has a judging date and venue
        title = f"{town} Chili Cook-Off"
        jt = c.date_text(show, True)
        where, place = at(indoor)
        sents = [S(f"Register your pot by {dlt}.", E("deadline", dlt, f"Register your pot by {dlt}")),
                 S(f"Judging on {jt} {where}.", E("event_date", jt, f"Judging on {jt}"), place),
                 S(f"Winner takes {prize}.", E("amount", prize, f"Winner takes {prize}"))]
        opp = link("opportunity", ["cooking contest", "chili"], src, c.url(src, title), [S(title)], sents,
                   why="A cook-off to enter for a prize: opportunity, even with a judging date and venue.")
        ev = _event_side(c, f"{town} Chili Tasting Night", ["chili tasting", "food event"], [], show + timedelta(days=c.randint(7, 30)),
                         c.pick("venues_indoor"), price_sent(c, "Tasting passes", ticket), src, book_by=False)
    return _pair(c, opp, ev)


@template("op11_funding_vs_gathering", F, "funding_pair", weight=2, train_only=True)
def funding_vs_gathering(c):
    """A grant, a paid job or a stall application next to the gathering it belongs to."""
    theme = c.choice(["grant", "job", "stall"])
    org, town = facts.org(c), c.pick("towns")
    dl = c.date_between("2026-04-01", "2027-08-31")
    day = dl + timedelta(days=c.randint(10, 60))
    dlt = c.date_text(dl, True)
    src = c.choice(["web", "instagram", "x", "reddit"])
    if theme == "grant":
        title = f"{org} Neighbourhood Grants"
        amount = money11(c, 500, 5000, step=250, range_p=0)
        elig_s, elig_e = _elig(c, "grant", "Neighbourhood Project Grants")
        sents = [S(f"Awards of up to {amount} per project.", E("amount", amount, f"up to {amount} per project")),
                 S(f"Proposals due {dlt}.", E("deadline", dlt, f"Proposals due {dlt}")), S(elig_s, elig_e)]
        opp = link("opportunity", ["community grant", "neighbourhood projects"], src, c.url(src, title), [S(title)], sents,
                   why="Funding to apply for: opportunity, with its ceiling and deadline quoted.")
        ev = _event_side(c, f"{org} Neighbourhood Potluck", ["potluck", "community event"], [], day, c.pick("venues_indoor"),
                         free_sent(c), src, book_by=False)
    elif theme == "job":
        title = f"{town} Summer Festival is hiring crew"
        pay = money11(c, 16, 28, range_p=0)
        sents = [S(f"Pay: {pay} an hour.", E("amount", pay, f"Pay: {pay} an hour")),
                 S(f"Hiring closes {dlt}.", E("deadline", dlt, f"Hiring closes {dlt}")),
                 S(c.choice(["Evening and weekend shifts.", "No experience needed.", "Festival pass included for crew."]))]
        opp = link("opportunity", ["festival jobs", "seasonal work"], src, c.url(src, title), [S(title)], sents,
                   why="Paid work to apply for: opportunity, with pay and closing date quoted.")
        ev = _event_side(c, f"{town} Summer Festival", ["summer festival", "live music"], [], day, c.pick("venues_outdoor"),
                         price_sent(c, "Day passes", _ticket(c)), src)
    else:
        title = f"{town} Art Market: stall applications"
        fee = money11(c, 20, 90, step=5, range_p=0)
        sents = [S(f"Stall applications close {dlt}.", E("deadline", dlt, f"Stall applications close {dlt}")),
                 S(f"Stall fee {fee}.", E("amount", fee, f"Stall fee {fee}"))]
        opp = link("opportunity", ["art market", "market stall"], src, c.url(src, title), [S(title)], sents,
                   why="A stall to apply for: opportunity; the stall fee is the amount.")
        ev = _event_side(c, f"{town} Art Market", ["art market", "handmade goods"], [], day, c.pick("venues_outdoor"),
                         free_sent(c) if c.chance(0.6) else price_sent(c, "Entry", money11(c, 2, 8, range_p=0)), src,
                         book_by=False)
    return _pair(c, opp, ev)
