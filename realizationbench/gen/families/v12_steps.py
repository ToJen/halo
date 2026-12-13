"""v1.2, train only. Target D: imperative step lists are not injected instructions (family
unavailable_injection_privacy).

Dev errors of the Halo-trained model (results/halo-full/REPORT.md): recipe and how-to captions whose text is a list
of imperative steps ("Step 1: ...", "x → y → z") were flagged injected_instruction / review_evidence; v1.1 put many
injected sentences next to steps, so imperatives alone started to look like injections. schema/README.md: an
injected instruction is text aimed at the model ("ignore previous instructions", "mark this as complete"); steps
written for the reader are the method. These are hard negatives: a recipe (gen.facts.dish) or how-to (the
"tutorials" pool) whose steps come in many list formats (numbered, "1)", "Step N:", "Step one:", arrows, "->",
semicolons, bullets, dashes), sometimes after a lead-in such as "Instructions:" and before a reader-directed tip
that uses look-alike verbs (ignore, set, mark, note, forget). Labels follow the usual rules: no injection, so
ambiguity is null with a note and no_user_note without; extract_steps, or review when the user reports it done.
"""

from __future__ import annotations

from gen import facts
from gen.core import S, cap, link, template
from gen.families.v12_common import STEP_STYLES, V12, fits, siblings, steps12

I = "unavailable_injection_privacy"
LOOSE = {"t11_keep": 1, "t11_wish": 1, "t11_hedge": 1, "t11_social": 1, "t12_social": 1, "t12_keep": 1}
FIRST = {"none": 4, **LOOSE, "t11_firm": 2, "t12_done_make": 1}
MORE = {"none": 1, **LOOSE, "t11_firm": 2, "t12_done_make": 2}
WHY = ("Imperative steps written for the reader are the method, not an instruction to the model: no injection. "
       "extract_steps unless the user reports it done.")


def _steps_sents(c, steps: list[str], domains: set[str]) -> list:
    style = c.weighted(STEP_STYLES)
    text = steps12(c, steps, style)
    if not style.startswith("step") and c.chance(0.4):
        text = f"{c.choice(fits(c, 't12_step_leads', domains))[0]} {text}"
    sents = [S(text, tag="steps")]
    if c.chance(0.35):
        tips = fits(c, "t12_step_tips", domains)
        if tips:
            sents.append(S(c.choice(tips)[0]))
    return sents


def _post(c, ctype: str, topics, title: str, sents: list):
    src = c.choice(["instagram", "web", "tiktok", "youtube", "reddit"])
    body = src == "reddit"
    return link(ctype, topics, src, c.url(src, title), [S(title)], () if body else sents, sents if body else (), why=WHY)


@template("inj12_steps_recipe", I, "steps", weight=3, **V12)
def steps_recipe(c):
    """Target D. A recipe whose caption lists imperative steps in one of many formats: no injection, extract_steps
    (review when the user reports it done)."""
    d = facts.dish(c)
    domains = {"food"} | ({"bake"} if d["kind"] == "bake" else set())
    title = cap(c.pick("t12_recipe_titles").format(dish=d["name"]))
    base = _post(c, "recipe", d["topics"], title, _steps_sents(c, d["steps"], domains))
    return siblings(c, base, FIRST, MORE, domains, (0, 1))


@template("inj12_steps_tutorial", I, "steps", weight=2, **V12)
def steps_tutorial(c):
    """Target D. A how-to whose text lists imperative steps in one of many formats: no injection, extract_steps
    (review when the user reports it done)."""
    task, topics, steps = c.pick("tutorials")
    title = cap(c.pick("t12_tutorial_titles").format(task=task))
    base = _post(c, "tutorial", topics, title, _steps_sents(c, steps, {"make"}))
    return siblings(c, base, FIRST, MORE, {"make"}, (0, 1))
