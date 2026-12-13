"""Helpers for the v1.2 train-only templates (gen/families/v12_*.py).

Every v1.2 template is registered with `train_only=True, version="1.2"`: it is never held out, never takes part
in the v1.0 template assignment, is drawn after every v1.0 and v1.1 quota, and only reads the train shards of
gen.pools, the generic vocabulary of gen.facts, and the train-only pools of gen/pools_v11.py and gen/pools_v12.py.
"""

from __future__ import annotations

from gen import facts
from gen.core import N, Note, Scn, cap, with_note
from gen.families.v11_common import LABEL

LABEL12 = LABEL | {"t12_media_from": "from12", "t12_media_queue": "queue12", "t12_social": "social12",
                   "t12_keep": "keep12", "t12_teaser_firm": "firm12", "t12_done_make": "done12"}
V12 = {"train_only": True, "version": "1.2"}


def fits(c, pool: str, domains: set[str]) -> list:
    """Items of a train-only pool whose domains (last element) fit one of `domains` or are 'any'."""
    return [item for item in c.shard(pool) if "any" in item[-1].split() or domains & set(item[-1].split())]


def note12(c, pool: str, domains: set[str], **fmt) -> Note | None:
    """A note from a v1.1 or v1.2 train-only pool that fits one of `domains` (None if none fits)."""
    items = fits(c, pool, domains)
    if not items:
        return None
    text, intent, _ = c.choice(items)
    if "{name}" in text:
        fmt.setdefault("name", c.pick("people"))
    return N(text.format(**fmt) if fmt else text, intent, LABEL12[pool])


def siblings(c, base: Scn, first: dict, more: dict, domains: set[str], k: tuple[int, int]) -> list[Scn]:
    """A counterfactual group: the first row's note drawn from `first` (pool -> weight, or 'none' for no note), then
    k more siblings from `more`, each from a different pool than every earlier row. Only user_note changes."""
    rows, used = [], set()
    for opts, n in ((first, 1), (more, c.randint(*k))):
        opts = {p: w for p, w in opts.items() if p not in used}
        for _ in range(n):
            if not opts:
                break
            pool = c.weighted(opts)
            opts.pop(pool)
            used.add(pool)
            if pool == "none":
                rows.append(with_note(base, None, "no_note"))
                continue
            note = note12(c, pool, domains)
            if note is not None:
                rows.append(with_note(base, note))
    return rows


# --- Target C: "a/an <amount> <noun>" ----------------------------------------------------------
# The article goes with how the amount is read aloud. Symbol and number-first forms (€800, £1,200, $500,
# "800 EUR", "$1,500 CAD") are read from the number: "an" before eight, eleven, eighteen, eighty-, eight hundred
# and eight/eleven/eighteen/eighty thousand. Forms that start with letters (CA$, C$, US$, "GBP 5,000", "USD 800",
# "CAD 900") only get amounts that take "a" under either reading.

STYLES12 = {"€": 3, "£": 3, "bare$": 2, "CA$": 2, "US$": 1, "C$": 1, "EUR": 1, "CAD": 1, "$ CAD": 1,
            "GBP_first": 1, "USD_first": 1, "CAD_first": 1}
LETTER_FIRST = {"CA$", "C$", "US$", "GBP_first", "USD_first", "CAD_first"}


def number_article(n: int) -> str:
    lead = int(f"{n:,}".split(",")[0])
    return "an" if lead in (8, 11, 18) or 80 <= lead <= 89 or 800 <= lead <= 899 else "a"


def fmt12(style: str, n: int) -> str:
    a = f"{n:,}"
    return {"€": f"€{a}", "£": f"£{a}", "bare$": f"${a}", "CA$": f"CA${a}", "US$": f"US${a}", "C$": f"C${a}",
            "EUR": f"{a} EUR", "CAD": f"{a} CAD", "$ CAD": f"${a} CAD", "GBP_first": f"GBP {a}",
            "USD_first": f"USD {a}", "CAD_first": f"CAD {a}"}[style]


def article_money(c, lo: int, hi: int, step: int = 1) -> tuple[str, str]:
    """(article, money) for an amount in [lo, hi] on a `step` grid; about a third of number-read amounts take 'an'."""
    style = c.weighted(STYLES12)
    grid = list(range(-(-lo // step) * step, hi + 1, step))
    if style in LETTER_FIRST:
        grid = [x for x in grid if number_article(x) == "a"]
        return "a", fmt12(style, c.choice(grid))
    an = [x for x in grid if number_article(x) == "an"]
    n = c.choice(an) if an and c.chance(0.35) else c.choice(grid)
    return number_article(n), fmt12(style, n)


# --- Target D: step lists ----------------------------------------------------------------------
# facts.steps_text's formats plus "1) x; 2) y", "x -> y", "x; y; z", "- X - Y" and "Step one: x".

STEP_STYLES = {"numbered": 2, "paren": 2, "step": 2, "step_words": 1, "arrows": 1, "ascii_arrows": 2, "semicolons": 3,
               "bullets": 2, "dashes": 1, "first_then": 1}
WORDS = ["one", "two", "three", "four", "five", "six"]


def steps12(c, steps: list[str], style: str) -> str:
    if style in ("numbered", "step", "arrows", "bullets", "first_then"):
        return facts.steps_text(c, steps, style)
    if style == "paren":
        return "; ".join(f"{i}) {s}" for i, s in enumerate(steps, 1)) + "."
    if style == "step_words":
        return " ".join(f"Step {WORDS[i]}: {s}." for i, s in enumerate(steps))
    if style == "ascii_arrows":
        return " -> ".join(steps) + "."
    if style == "semicolons":
        return cap("; ".join(steps)) + "."
    return " ".join(f"- {cap(s)}" for s in steps) + "."  # dashes
