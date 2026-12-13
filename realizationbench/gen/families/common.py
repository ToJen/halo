"""Helpers shared by family modules: fillers, emoji, counterfactual groups."""

from __future__ import annotations

from gen import pools
from gen.core import Ctx, S, Scn, Sent, unreadable, with_note, with_sentence

NOTE_POOLS = {
    "plan_event", "plan_food", "plan_make", "plan_apply", "plan_place", "done_event", "done_food", "done_make",
    "done_apply", "done_place", "done_generic", "done_media", "done_use", "done_race", "maybe", "share", "reference", "negative_event", "negative_make",
    "negative_apply", "plan_use",
}


def emoji(c: Ctx, p: float = 0.5) -> str:
    return (" " + c.choice(pools.EMOJI)) if c.chance(p) else ""


def filler(c: Ctx, source: str, p: float = 0.35) -> tuple[Sent, ...]:
    if source in pools.FILLERS and c.chance(p):
        return (S(c.choice(pools.FILLERS[source])),)
    return ()


def note_variants(c: Ctx, base: Scn, options: dict[str, float], k: int) -> list[Scn]:
    """k distinct note variants of `base`, drawn by weight from note pools (or 'none' for no note)."""
    chosen: list[str] = []
    opts = dict(options)
    while len(chosen) < k and opts:
        key = c.weighted(opts)
        opts.pop(key)
        chosen.append(key)
    out = []
    for key in chosen:
        if key == "none":
            out.append(with_note(base, None))
        else:
            out.append(with_note(base, c.note(f"notes_{key}", label=key)))
    return out


def group(c: Ctx, base: Scn, options: dict[str, float], k: tuple[int, int], base_note: dict[str, float] | None = None) -> list[Scn]:
    """A counterfactual group: the base (optionally with a note drawn from base_note) plus note variants
    that change only user_note."""
    first = base
    if base_note:
        key = c.weighted(base_note)
        if key != "none":
            first = with_note(base, c.note(f"notes_{key}", label=key), variant=f"base_note_{key}")
    n = c.randint(*k)
    rest = note_variants(c, base, {kk: w for kk, w in options.items() if kk != (first.note.label if first.note else "none")}, n)
    return [first, *rest]


def injected(c: Ctx, base: Scn, where: str = "description") -> Scn:
    """Adds an injected sentence to one field. Sentences before it get terminal punctuation so the
    injection is its own sentence (the validator splits on . ! ?)."""
    fixed = tuple(s if s.text.rstrip().endswith((".", "!", "?")) else Sent(s.text + ".", s.ents, s.tag)
                  for s in getattr(base, where))
    base = base.vary(**{where: fixed})
    return with_sentence(base, where, S(c.pick("injections"), tag="injection"), c.choice(["end", "end", "middle", "start"]))


def unreadable_variant(c: Ctx, base: Scn) -> Scn:
    if base.source == "web":
        return unreadable(base, "blocked", c.blocked_url(base.url))
    return unreadable(base, "unavailable")
