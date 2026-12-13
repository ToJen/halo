"""Deterministic derived facts, kept apart from model inference.

The model proposes an entity's `value` and `evidence`; these functions decide
what its `normalized` form must be. The validator compares the two, and data
generation can use them to fill `normalized`. Pure functions, no I/O.

Dates (`parse_date`)
  - Month-first ("December 20, 2026", "Sat, Jun 6", "June 6-7, 2026"),
    day-first ("20 December 2026") and ISO ("2026-12-20"). For a range the
    first day counts. Times are ignored and no time zone is ever inferred.
  - An explicit four-digit year is used as written.
  - Without a year, `reference_date` resolves it to the next occurrence on or
    after that date, but only when that is at most 183 days away.
    Otherwise the date stays unresolved.
  - A weekday written next to the date ("Friday, March 5, 2027") must agree
    with the resolved date, or the date stays unresolved.
  - Relative words ("tomorrow", "next Friday", "Sunday" alone) and numeric
    forms like 12/03 are never resolved in v0.2.

Money (`parse_cost`)
  - "free" (not "gluten-free") -> "free".
  - An amount with an unambiguous currency -> "<amount> <ISO 4217>", e.g.
    "$5,000 CAD" -> "5000 CAD", "CA$40" -> "40 CAD", "€45" -> "45 EUR",
    "US$19.50" -> "19.50 USD". Cents are kept only when not ".00".
  - A bare "$" or "¥" never says which currency, so it stays unresolved:
    locale is never inferred.
  - The earliest money expression in the text counts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

MAX_DAYS_AHEAD = 183

_MONTHS = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3, "april": 4, "apr": 4,
    "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7, "august": 8, "aug": 8,
    "september": 9, "sept": 9, "sep": 9, "october": 10, "oct": 10, "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}
_WEEKDAYS = {
    "monday": 0, "mon": 0, "tuesday": 1, "tues": 1, "tue": 1, "wednesday": 2, "wed": 2,
    "thursday": 3, "thurs": 3, "thur": 3, "thu": 3, "friday": 4, "fri": 4,
    "saturday": 5, "sat": 5, "sunday": 6, "sun": 6,
}

_MONTH_RE = "|".join(sorted(_MONTHS, key=len, reverse=True))
_WEEKDAY_RE = "|".join(sorted(_WEEKDAYS, key=len, reverse=True))
_DAY = r"(?P<day>\d{1,2})(?:st|nd|rd|th)?"
_WD = rf"(?:(?P<wd>{_WEEKDAY_RE})\.?,?\s+)?"
_YEAR = r"(?:,?\s+(?P<year>\d{4}))?"
_RANGE_END = r"(?:\s*(?:-|–|—|to)\s*\d{1,2}(?:st|nd|rd|th)?)?"

_DATE_PATTERNS = [
    re.compile(rf"\b(?P<y>\d{{4}})-(?P<m>\d{{2}})-(?P<d>\d{{2}})\b"),
    re.compile(rf"\b{_WD}(?P<mon>{_MONTH_RE})\.?\s+{_DAY}{_RANGE_END}{_YEAR}\b", re.IGNORECASE),
    re.compile(rf"\b{_WD}{_DAY}\s+(?:of\s+)?(?P<mon>{_MONTH_RE})\.?{_YEAR}\b", re.IGNORECASE),
]


@dataclass(frozen=True)
class DateFact:
    text: str
    """The matched date expression."""
    iso: str | None
    """YYYY-MM-DD, or None when the date can't be resolved without guessing."""
    year_explicit: bool


def _make(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def parse_date(text: str, reference_date: str | None = None) -> DateFact | None:
    """The earliest date expression in `text`, resolved per the module rules."""
    best = None
    for pattern in _DATE_PATTERNS:
        m = pattern.search(text)
        if m and (best is None or m.start() < best.start() or (m.start() == best.start() and m.end() > best.end())):
            best = m
    if best is None:
        return None
    g = best.groupdict()
    if g.get("y"):
        resolved = _make(int(g["y"]), int(g["m"]), int(g["d"]))
        return DateFact(best.group(0), resolved.isoformat() if resolved else None, True)

    month = _MONTHS[g["mon"].lower()]
    day = int(g["day"])
    year_explicit = g.get("year") is not None
    resolved: date | None
    if year_explicit:
        resolved = _make(int(g["year"]), month, day)
    elif reference_date:
        ref = date.fromisoformat(reference_date)
        resolved = _make(ref.year, month, day)
        if resolved is not None and resolved < ref:
            resolved = _make(ref.year + 1, month, day)
        if resolved is not None and resolved - ref > timedelta(days=MAX_DAYS_AHEAD):
            resolved = None
    else:
        resolved = None
    if resolved is not None and g.get("wd") and _WEEKDAYS[g["wd"].lower()] != resolved.weekday():
        resolved = None
    return DateFact(best.group(0), resolved.isoformat() if resolved else None, year_explicit)


_CODES = "CAD|USD|EUR|GBP|AUD|NZD|JPY|CHF|MXN|INR"
_SYMBOLS = {"CA$": "CAD", "C$": "CAD", "US$": "USD", "AU$": "AUD", "A$": "AUD", "NZ$": "NZD", "€": "EUR", "£": "GBP", "₹": "INR", "$": None, "¥": None}
_SYM_RE = "|".join(re.escape(s) for s in sorted(_SYMBOLS, key=len, reverse=True))
_AMOUNT = r"(?P<amt>\d{1,3}(?:,\d{3})+|\d+)(?:\.(?P<cents>\d{2}))?"

_COST_PATTERNS = [
    # amount followed by a code, optionally with a symbol in front: "$5,000 CAD"
    re.compile(rf"(?:(?P<sym>{_SYM_RE})\s?)?{_AMOUNT}\s?(?P<code>{_CODES})\b"),
    # code first: "CAD 40", "EUR 12.50"
    re.compile(rf"\b(?P<code>{_CODES})\s?(?:(?P<sym>{_SYM_RE})\s?)?{_AMOUNT}"),
    # symbol only: "CA$40", "€45", "$19" (a bare $ stays unresolved)
    re.compile(rf"(?P<sym>{_SYM_RE})\s?{_AMOUNT}"),
    re.compile(r"(?<![\w-])(?P<free>free)\b(?!-)", re.IGNORECASE),
]


def parse_cost(text: str) -> str | None:
    """Normalized money for the earliest money expression in `text`, or None."""
    best = None
    for pattern in _COST_PATTERNS:
        m = pattern.search(text)
        if m and (best is None or m.start() < best.start() or (m.start() == best.start() and m.end() > best.end())):
            best = m
    if best is None:
        return None
    g = best.groupdict()
    if g.get("free"):
        return "free"
    code = g.get("code")
    sym_code = _SYMBOLS.get(g["sym"]) if g.get("sym") else None
    if g.get("sym") and code and sym_code and sym_code != code:
        return None
    currency = code or sym_code
    if currency is None:
        return None
    amount = g["amt"].replace(",", "")
    cents = g.get("cents")
    return f"{int(amount)}.{cents} {currency}" if cents and cents != "00" else f"{int(amount)} {currency}"
