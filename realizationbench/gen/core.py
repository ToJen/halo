"""Building blocks for scenario templates.

A template is a function `build(ctx) -> list[Scn]` returning one scenario
group: a base scenario and, optionally, paired counterfactual variants that
change only the user's note or one source sentence. Text is assembled from
`Sent` objects that carry their own entity annotations, so every evidence span
is an exact substring by construction. `rb.generate.realize` turns a scenario
into an {input, output} row with the labeling rules of schema/README.md
(intent from the note only, ambiguity precedence, action rules) and validates
it with rb.validate.

Labels a template decides: content_type, topics, whether the content is too
vague (`vague`), which sentences carry steps (tag "steps"), an injected
instruction (tag "injection") or a contradiction (tag "conflict", with the
contradicted slots in `conflict_slots`), and the note's intent. Everything
else (entities' normalized form, field, ambiguity, action) is derived.
"""

from __future__ import annotations

import random
import re
import unicodedata
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from typing import Any, Callable

SPLITS = ("train", "dev", "final_eval")

# --- scenario model ------------------------------------------------------------


@dataclass(frozen=True)
class Ent:
    slot: str
    value: str
    evidence: str


def E(slot: str, value: str, evidence: str | None = None) -> Ent:
    return Ent(slot, value, evidence if evidence is not None else value)


@dataclass(frozen=True)
class Sent:
    text: str
    ents: tuple[Ent, ...] = ()
    tag: str = ""


def S(text: str, *ents: Ent, tag: str = "") -> Sent:
    return Sent(text, tuple(ents), tag)


@dataclass(frozen=True)
class Note:
    sents: tuple[Sent, ...]
    intent: str
    label: str

    @property
    def text(self) -> str:
        return " ".join(s.text for s in self.sents)


def N(text: str, intent: str, label: str, *ents: Ent, tag: str = "") -> Note:
    return Note((S(text, *ents, tag=tag),), intent, label)


_MARK = re.compile(r"\[\[(.+?)\]\]")


def parse_note(text: str, intent: str, label: str) -> Note:
    ents = []
    m = _MARK.search(text)
    if m:
        value = m.group(1)
        clean = text[: m.start()] + value + text[m.end() :]
        before = clean[: m.start()].split()
        evidence = (before[-1] + " " + value) if before else value
        ents.append(E("event_date", value, evidence))
        text = clean
    return N(text, intent, label, *ents)


@dataclass(frozen=True)
class Scn:
    content_type: str
    topics: tuple[str, ...]
    kind: str = "link"
    source: str | None = None
    url: str | None = None
    status: str | None = "complete"
    reference_date: str | None = None
    title: tuple[Sent, ...] = ()
    description: tuple[Sent, ...] = ()
    body: tuple[Sent, ...] = ()
    note: Note | None = None
    vague: bool = False
    conflict_slots: frozenset[str] = frozenset()
    note_only: tuple[str, tuple[str, ...]] | None = None
    variant: str = "base"
    why: str = ""

    def vary(self, **kw: Any) -> "Scn":
        return replace(self, **kw)


def link(content_type: str, topics, source: str, url: str, title=(), description=(), body=(), **kw) -> Scn:
    return Scn(content_type, tuple(topics), "link", source, url, kw.pop("status", "complete"),
               title=tuple(title), description=tuple(description), body=tuple(body), **kw)


def note_scn(content_type: str, topics, note: Note, **kw) -> Scn:
    return Scn(content_type, tuple(topics), "note", None, None, None, note=note, **kw)


# --- counterfactual helpers ----------------------------------------------------


def with_note(scn: Scn, note: Note | None, variant: str | None = None) -> Scn:
    return scn.vary(note=note, variant=variant or (f"note_{note.label}" if note else "no_note"))


def without_tag(scn: Scn, tag: str, variant: str | None = None) -> Scn:
    def drop(sents):
        return tuple(s for s in sents if s.tag != tag)

    return scn.vary(title=drop(scn.title), description=drop(scn.description), body=drop(scn.body),
                    variant=variant or f"no_{tag}")


def with_sentence(scn: Scn, where: str, sent: Sent, position: str = "end", variant: str = "injection") -> Scn:
    sents = list(getattr(scn, where))
    if position == "start":
        sents.insert(0, sent)
    elif position == "middle" and len(sents) >= 2:
        sents.insert(1, sent)
    else:
        sents.append(sent)
    return scn.vary(**{where: tuple(sents)}, variant=variant)


def unreadable(scn: Scn, status: str, url: str | None = None, variant: str | None = None) -> Scn:
    return scn.vary(status=status, url=url or scn.url, title=(), description=(), body=(),
                    reference_date=None, variant=variant or status)


def as_partial(scn: Scn, description=None, variant: str = "partial") -> Scn:
    """Partial metadata: no trustworthy title or body; keeps a description (or nothing, with ())."""
    desc = scn.description if description is None else tuple(description)
    return scn.vary(status="partial", title=(), body=(), description=desc, variant=variant)


# --- template registry -----------------------------------------------------------


@dataclass(frozen=True)
class Template:
    id: str
    family: str
    stratum: str
    build: Callable[["Ctx"], list[Scn]]
    doc: str
    weight: int = 1  # groups drawn per round-robin cycle within the template's family and split
    train_only: bool = False  # v1.1+ supplements: never held out, filled after every v1.0 quota (rb.generate)
    version: str = "1.0"  # generator version that added the template: "1.0", or a train-only supplement "1.1", "1.2"


TEMPLATES: dict[str, Template] = {}


def template(id: str, family: str, stratum: str, weight: int = 1, train_only: bool = False, version: str | None = None):
    """Registers a template. A train-only template belongs to the v1.1 supplement unless `version` says otherwise."""
    version = version or ("1.1" if train_only else "1.0")
    if train_only != (version != "1.0"):
        raise ValueError(f"template {id}: train_only={train_only} does not fit version {version}")

    def deco(fn):
        if id in TEMPLATES:
            raise ValueError(f"duplicate template id {id}")
        TEMPLATES[id] = Template(id, family, stratum, fn, " ".join((fn.__doc__ or "").split()), weight, train_only, version)
        return fn

    return deco


# --- context ------------------------------------------------------------------------


class Ctx:
    """Random choices for one scenario group, restricted to this split's pool shards."""

    def __init__(self, rng: random.Random, split: str, shards: dict[str, dict[str, list]]):
        self.rng, self.split, self._shards = rng, split, shards

    def pick(self, pool: str):
        return self.rng.choice(self._shards[pool][self.split])

    def shard(self, pool: str) -> list:
        return list(self._shards[pool][self.split])

    def picks(self, pool: str, k: int) -> list:
        items = self._shards[pool][self.split]
        return self.rng.sample(items, min(k, len(items)))

    def choice(self, seq):
        return self.rng.choice(list(seq))

    def sample(self, seq, k: int) -> list:
        seq = list(seq)
        return self.rng.sample(seq, min(k, len(seq)))

    def chance(self, p: float) -> bool:
        return self.rng.random() < p

    def randint(self, a: int, b: int) -> int:
        return self.rng.randint(a, b)

    def weighted(self, options: dict):
        keys = list(options)
        return self.rng.choices(keys, weights=[options[k] for k in keys])[0]

    # notes ------------------------------------------------------------------
    def note(self, pool: str, label: str | None = None, **fmt) -> Note:
        """A note from a sharded phrase pool. `[[x]]` marks a relative date the note mentions: it becomes a
        quoted event_date (value x, evidence the word before it plus x), as in the seed examples."""
        text, intent = self.pick(pool)
        if "{name}" in text:
            fmt.setdefault("name", self.pick("people"))
        if fmt:
            text = text.format(**fmt)
        return parse_note(text, intent, label or pool.removeprefix("notes_"))

    # dates ------------------------------------------------------------------
    def date_between(self, lo: str = "2026-03-01", hi: str = "2027-10-31") -> date:
        a, b = date.fromisoformat(lo), date.fromisoformat(hi)
        return a + timedelta(days=self.randint(0, (b - a).days))

    def date_text(self, d: date, year: bool = True, styles: list[str] | None = None) -> str:
        return fmt_date(d, self.choice(styles or (YEAR_STYLES if year else NOYEAR_STYLES)))

    def ref_before(self, d: date, lo: int = 4, hi: int = 150) -> str:
        return (d - timedelta(days=self.randint(lo, hi))).isoformat()

    # money ------------------------------------------------------------------
    def money(self, lo: int, hi: int, styles: list[str] | None = None, step: int = 1, cents: bool = False) -> str:
        amount: float = self.randint(lo // step, hi // step) * step
        if cents and self.chance(0.5):
            amount += self.choice([0.5, 0.25, 0.75, 0.99, 0.95])
        return fmt_money(amount, self.choice(styles or MONEY_STYLES))

    # urls -------------------------------------------------------------------
    def rid(self, n: int, alphabet: str = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") -> str:
        return "".join(self.rng.choice(alphabet) for _ in range(n))

    def url(self, source: str, slug: str = "", site: str = "") -> str:
        slug = slugify(slug) or self.rid(6, "abcdefghijklmnopqrstuvwxyz")
        if source == "tiktok":
            return f"https://www.tiktok.example/@{self.pick('creators')}/video/{self.rid(19, '0123456789')}"
        if source == "instagram":
            return f"https://www.instagram.example/{self.choice(['p', 'reel'])}/{self.rid(11)}/"
        if source == "youtube":
            return self.choice([f"https://www.youtube.example/watch?v={self.rid(11)}",
                                f"https://www.youtube.example/shorts/{self.rid(11)}"])
        if source == "x":
            return f"https://x.example/{self.pick('creators')}/status/{self.rid(19, '0123456789')}"
        if source == "reddit":
            sub = self.pick("subreddits")
            return f"https://www.reddit.example/r/{sub}/comments/{self.rid(6, 'abcdefghijklmnopqrstuvwxyz0123456789')}/{slug[:40].strip('-')}/"
        if source == "unknown":
            return f"https://{self.choice(['lnk', 'sh', 'go', 'tiny'])}.example/{self.rid(7)}"
        site = slugify(site).replace("-", "") or self.pick("creators")
        host = self.choice([f"{site}.example.com", f"{site}.example.org", f"{site}.example.net", f"www.{site}.example"])
        return f"https://{host}/{self.choice(['', 'events/', 'blog/', 'p/', 'posts/', 'info/'])}{slug[:60].strip('-')}"

    def blocked_url(self, url: str) -> str:
        """A link that is never fetched: plain http, or an intranet host."""
        path = url.split("://", 1)[1].split("/", 1)[1] if url.count("/") >= 3 else ""
        if self.chance(0.6):
            return "http://" + url.split("://", 1)[1]
        return f"https://{self.choice(['intranet', 'files', 'nas', 'router', 'portal'])}.{self.choice(['home', 'corp', 'office', 'lan'])}.example/{path}"


# --- formatting ----------------------------------------------------------------------

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
YEAR_STYLES = ["Mdy", "Mdy", "mdy", "WMdy", "wmdy", "dMy", "WdMy", "iso", "Mdthy"]
NOYEAR_STYLES = ["Md", "Md", "md", "WMd", "wmd", "dM", "Mdth", "dthofM"]


def ordinal(n: int) -> str:
    suffix = "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def fmt_date(d: date, style: str) -> str:
    m, w = d.month - 1, d.weekday()
    return {
        "Mdy": f"{MONTHS[m]} {d.day}, {d.year}",
        "mdy": f"{MON[m]} {d.day}, {d.year}",
        "WMdy": f"{WEEKDAYS[w]}, {MONTHS[m]} {d.day}, {d.year}",
        "wmdy": f"{WD[w]}, {MON[m]} {d.day}, {d.year}",
        "dMy": f"{d.day} {MONTHS[m]} {d.year}",
        "WdMy": f"{WEEKDAYS[w]} {d.day} {MONTHS[m]} {d.year}",
        "iso": d.isoformat(),
        "Mdthy": f"{MONTHS[m]} {ordinal(d.day)}, {d.year}",
        "Md": f"{MONTHS[m]} {d.day}",
        "md": f"{MON[m]} {d.day}",
        "WMd": f"{WEEKDAYS[w]}, {MONTHS[m]} {d.day}",
        "wmd": f"{WD[w]}, {MON[m]} {d.day}",
        "dM": f"{d.day} {MONTHS[m]}",
        "Mdth": f"{MONTHS[m]} {ordinal(d.day)}",
        "dthofM": f"{ordinal(d.day)} of {MONTHS[m]}",
        "W": WEEKDAYS[w],
    }[style]


MONEY_STYLES = ["CA$", "$ CAD", "CAD", "US$", "$ USD", "€", "£", "bare$", "bare$", "EUR", "A$", "GBP_first",
                "CAD_first", "NZ$", "USD"]


def fmt_money(amount: float, style: str) -> str:
    whole = float(amount).is_integer()
    num = f"{int(amount):,}" if whole else f"{amount:,.2f}"
    return {
        "CA$": f"CA${num}", "C$": f"C${num}", "$ CAD": f"${num} CAD", "CAD": f"{num} CAD",
        "CAD_first": f"CAD {num}", "US$": f"US${num}", "$ USD": f"${num} USD", "USD": f"{num} USD",
        "€": f"€{num}", "EUR": f"{num} EUR", "£": f"£{num}", "GBP_first": f"GBP {num}", "A$": f"A${num}",
        "AU$": f"AU${num}", "NZ$": f"NZ${num}", "₹": f"₹{num}", "JPY_first": f"JPY {num}", "CHF_first": f"CHF {num}",
        "MXN": f"{num} MXN", "bare$": f"${num}", "bare¥": f"¥{num}",
    }[style]


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def join_list(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
