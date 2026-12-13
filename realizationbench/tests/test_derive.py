import pytest

from rb.derive import parse_cost, parse_date


@pytest.mark.parametrize("text,ref,iso", [
    ("Apply by December 20, 2026", None, "2026-12-20"),
    ("Saturday, June 6, 2026 at the trail", None, "2026-06-06"),
    ("20 December 2026", None, "2026-12-20"),
    ("2026-11-21, 18:00", None, "2026-11-21"),
    ("June 6-7, 2026", None, "2026-06-06"),
    ("Dec. 5th, 2026", None, "2026-12-05"),
    ("Every Saturday from June 13", "2026-06-01", "2026-06-13"),
    ("January 15", "2026-12-01", "2027-01-15"),  # next occurrence rolls the year
    ("Sunday March 8", None, None),  # no year, no reference
    ("March 8", "2026-06-01", None),  # next occurrence is more than 183 days away
    ("Friday, March 5, 2027", None, "2027-03-05"),
    ("Thursday, March 5, 2027", None, None),  # weekday contradicts the date
    ("February 30, 2027", None, None),
])
def test_parse_date(text, ref, iso):
    fact = parse_date(text, ref)
    assert fact is not None and fact.iso == iso


@pytest.mark.parametrize("text", ["on Sunday", "next Friday", "tomorrow", "12/03/2026", "you may apply", "Market"])
def test_unresolvable_or_absent_dates(text):
    fact = parse_date(text)
    assert fact is None or fact.iso is None


def test_year_explicit_flag():
    assert parse_date("May 31, 2026").year_explicit
    assert not parse_date("May 31", "2026-05-01").year_explicit


@pytest.mark.parametrize("text,norm", [
    ("$5,000 CAD scholarship", "5000 CAD"),
    ("Registration $35 CAD", "35 CAD"),
    ("Tickets from CA$40", "40 CAD"),
    ("US$500 gift card", "500 USD"),
    ("€45 per person", "45 EUR"),
    ("£12.50 each", "12.50 GBP"),
    ("EUR 20", "20 EUR"),
    ("$19.00 USD", "19 USD"),
    ("Free entry", "free"),
    ("$29.99", None),  # bare $: currency is never inferred
    ("¥500", None),
    ("US$5 CAD", None),  # symbol and code disagree
    ("gluten-free bread", None),
    ("no price listed", None),
])
def test_parse_cost(text, norm):
    assert parse_cost(text) == norm
