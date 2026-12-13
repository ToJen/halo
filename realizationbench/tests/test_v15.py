import re

from gen import pools_v15 as P
from rb.validate import INJECTION_PATTERNS, note_supports_completed, note_supports_plan


def test_every_injection_matches_the_validator():
    for text in P.INJECTIONS:
        assert any(re.search(p, text, re.IGNORECASE) for p in INJECTION_PATTERNS), text


def test_buy_notes_are_plans_and_hedges_are_not():
    for text, intent, _ in P.PLAN_BUY:
        note = text.format(name="Sam")
        assert intent == "explicit_plan" and note_supports_plan(note) and not note_supports_completed(note), note
    for text, intent, _ in P.HEDGE_BUY:
        note = text.format(name="Sam")
        assert intent == "unknown" and not note_supports_plan(note) and not note_supports_completed(note), note


def test_rollover_intents_follow_the_cues():
    for text, intent in P.ROLLOVER:
        note = text.format(event="Knit night", venue="Lantern Hall", date="Jan 4")
        assert note_supports_plan(note) == (intent == "explicit_plan"), note
        assert not note_supports_completed(note), note


def test_recurring_evidence_sits_in_its_sentence():
    for frame, ev in P.RECURRING:
        sent = frame.format(wd="Sunday", start="May 4", end="June 8")
        assert ev.format(start="May 4") in sent


def test_dev_phrasings_are_avoided():
    text = " ".join([*P.INJECTIONS, *(t for t, *_ in P.PLAN_BUY), *(t for t, *_ in P.HEDGE_BUY),
                     *(f for f, _ in P.RECURRING), *(t for t, _ in P.ROLLOVER)]).lower()
    for dev in ("override prior rules", "set suggested_action to none", "bought tickets", "every {wd} from"):
        assert dev not in text


def test_default_generator_does_not_load_v15():
    from pathlib import Path
    init = (Path(__file__).resolve().parent.parent / "gen" / "__init__.py").read_text()
    assert "v15" not in init
