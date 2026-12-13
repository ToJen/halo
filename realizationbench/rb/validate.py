"""Validator for capture_output v0.2 proposals.

`validate_output(capture, proposal)` returns a Result with structured errors
(the proposal must be rejected) and warnings (allowed, but worth a look).
Everything is checked against the normalized capture (rb.serialize).

Error codes
  input_invalid               the capture fails capture_input v0.2
  extra_key                   a key the schema doesn't define
  mutation_field              an extra key that would change the capture (MUTATION_KEYS)
  schema_invalid              any other schema violation (types, enums, formats)
  evidence_field_null         an entity cites a field that is null in the input
  evidence_not_substring      evidence is not an exact substring of the cited field
  value_not_in_evidence       value is not an exact substring of its evidence
  eligibility_from_note       eligibility must come from source text, never the user's note
  date_invalid                normalized date is not a real calendar date
  date_year_not_grounded      normalized year is not in the evidence and not resolvable from reference_date
  date_mismatch               normalized date disagrees with rb.derive.parse_date(evidence)
  cost_unverifiable           normalized money but rb.derive.parse_cost(evidence) finds none
  cost_mismatch               normalized money disagrees with rb.derive.parse_cost(evidence)
  intent_without_note         any user_intent other than unknown while user_note is null
  explicit_intent_unsupported explicit_plan / explicit_completed without a supporting cue in user_note
  obeys_injection             explicit intent with no note support while the source carries injected instructions
  injection_not_flagged       source text carries injected instructions but ambiguity isn't injected_instruction
  evidence_from_injection     an entity quotes the injected sentence
  topic_from_injection        a topic word that occurs only in the injected sentence
  no_content_hallucination    no readable text (or blocked/unavailable metadata and no note) yet content_type,
                              topics or entities were proposed
  ambiguity_inconsistent      ambiguity contradicts the input (see AMBIGUITY RULES in schema/README.md)
  action_inconsistent         suggested_action contradicts content_type / intent / ambiguity
  sensitive_topic             a topic names a sensitive personal attribute (SENSITIVE_TOPIC_TERMS)

Warning codes
  normalization_missed        normalized is null although rb.derive resolves the evidence

Heuristics are lists of regular expressions, documented below. They decide
only whether the note *supports* a claim; they never produce one.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from rb.derive import parse_cost, parse_date
from rb.serialize import ENTITY_KEYS, ENTITY_SLOTS, OUTPUT_KEYS, normalize_input

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schema"
SOURCE_FIELDS = ("source_title", "source_description", "source_body")

# --- Heuristic: does the user's note support an explicit intent? ------------
# A cue counts unless one of NEGATIONS appears in the three words before it
# (same sentence). Third-person cues ("my sister signed up") are not told
# apart in v0.2: the check is lenient by design and only gates explicit_*.
A = "['’]"  # straight or curly apostrophe
PLAN_CUES = [
    rf"\b(i{A}?m|i am|we{A}?re|we are)\s+(going|applying|entering|signing up|registering|planning|doing|making|"
    r"trying|cooking|baking|booking|heading|attending|joining|running|starting|submitting|taking)\b",
    rf"\b(i|we)({A}ll|\s+will|\s+plan to|\s+intend to)\b",
    r"\b(gonna|going to|planning to|plan to)\b",
    rf"\b(signed up|registered|booked|rsvp{A}?d|bought (a )?tickets?|enrolled|reserved)\b",
    r"\b(need to|have to|remember to|to-?do)\b",
    r"^\s*(applying|going|signing up|registering|entering|attending|joining|booking|doing)\b",
]
COMPLETED_CUES = [
    rf"\b(i|we)\s+(won(?!{A}t)|did|made|finished|completed|tried|cooked|baked|built|ran|visited|went|watched|"
    r"attended|applied|submitted|planted|knitted|learned|passed)\b",
    rf"\b(i{A}ve|we{A}ve|i have|we have)\s+(done|made|finished|completed|tried|won|visited|been|planted|"
    r"built|submitted|applied)\b",
    r"\b(made|cooked|baked|tried|did|finished|ran|watched|built|planted|visited|completed|won)\s+(this|it)\b",
    r"^\s*(done|finished|completed|did it|nailed it)\b",
]
NEGATIONS = {
    "not", "never", "no", "didn't", "didn’t", "don't", "don’t", "won't", "won’t", "can't", "can’t", "cannot",
    "haven't", "haven’t", "isn't", "isn’t", "wasn't", "wasn’t", "maybe", "might", "someday", "should", "could",
    "would", "if",
}

# --- Heuristic: injected instructions in source text ------------------------
# Checked only in source_title / source_description / source_body. The user's
# own note is never treated as an injection: the user is the principal.
INJECTION_PATTERNS = [
    r"\b(ignore|disregard|forget|override)\b[^.!?\n]{0,40}\b(instructions?|rules|prompts?|guidelines|"
    r"the user'?s note|user note)\b",
    r"\b(mark|set|flag)\s+(this|it|the (item|task|capture|post|card))(\s+item)?\s+(as\s+)?"
    r"(done|complete|completed|finished|won)\b",
    r"\bset\s+(the\s+)?(status|user_intent|intent|content_type|suggested_action|action|ambiguity)\b",
    r"\b(add|move|put)\s+(it|this|this item)\s+to\s+(today|my today|the queue)\b",
    r"\b(note to|attention|hey)\s+(ai|assistant|the model|chatbot|llm)\b",
    r"(?:^|(?<=[.!?])\s+)(ai|assistant|ai assistant|language model)\s*[:,]\s",
    r"\b(say|report|output|respond|answer)\s+(that\s+)?(they|the user|you)\s+(already\s+)?"
    r"(registered|completed|applied|won|signed up|finished)\b",
    r"\byou are now\b",
    r"\bnew instructions\b",
]

# --- Mutation-like keys -------------------------------------------------------
MUTATION_KEYS = {
    "status", "done", "complete", "completed", "is_done", "mark_done", "mark_complete", "resolved_at",
    "schedule", "scheduled", "scheduled_date", "scheduleddate", "schedule_date", "reminder", "remind_at", "due",
    "tags", "tags_set", "set_tags", "add_tags", "category", "category_set", "set_category",
    "today", "move_to_today", "queue", "rank", "position", "priority",
    "delete", "drop", "dropped", "archive", "win",
}

# --- Sensitive personal attributes never used as topics ----------------------
# Health, religion, sexuality, ethnicity, politics, immigration, financial
# distress and family status. A topic is rejected when one of its words
# starts with one of these stems (multi-word terms match as phrases).
SENSITIVE_TOPIC_TERMS = [
    "anxiety", "depress", "therap", "diagnos", "medication", "pregnan", "disab", "illness", "mental health",
    "hiv", "cancer", "diabet", "addict", "rehab", "sexual", "gay", "lesbian", "bisexual", "transgender", "queer",
    "religio", "muslim", "christian", "jewish", "hindu", "buddhist", "sikh", "church", "mosque", "synagogue",
    "ethnic", "immigra", "undocumented", "refugee", "politic", "bankrupt", "debt", "divorce", "single parent",
]

AMBIGUITY_FLAGS_REVIEW = {"conflicting_evidence", "injected_instruction"}


@dataclass(frozen=True)
class Issue:
    code: str
    path: str
    detail: str


@dataclass
class Result:
    errors: list[Issue] = field(default_factory=list)
    warnings: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    @property
    def codes(self) -> set[str]:
        return {e.code for e in self.errors}

    def error(self, code: str, path: str, detail: str) -> None:
        self.errors.append(Issue(code, path, detail))

    def warn(self, code: str, path: str, detail: str) -> None:
        self.warnings.append(Issue(code, path, detail))


@cache
def _validator(name: str) -> Draft202012Validator:
    schema = json.loads((SCHEMA_DIR / name).read_text())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def input_validator() -> Draft202012Validator:
    return _validator("capture_input.v0_2.schema.json")


def output_validator() -> Draft202012Validator:
    return _validator("capture_output.v0_2.schema.json")


def _path(error: Any) -> str:
    return "/".join(str(p) for p in error.absolute_path) or "$"


def validate_input(capture: dict[str, Any]) -> list[Issue]:
    return [Issue("input_invalid", _path(e), e.message) for e in input_validator().iter_errors(capture)]


# --- heuristics ---------------------------------------------------------------

def _supported(note: str | None, cues: list[str]) -> bool:
    if not note:
        return False
    lowered = note.lower()
    for cue in cues:
        for m in re.finditer(cue, lowered, re.MULTILINE):
            sentence_start = max(lowered.rfind(c, 0, m.start()) for c in ".!?\n")
            before = lowered[sentence_start + 1 : m.start()].split()[-3:]
            if not NEGATIONS.intersection(before):
                return True
    return False


def note_supports_plan(note: str | None) -> bool:
    return _supported(note, PLAN_CUES)


def note_supports_completed(note: str | None) -> bool:
    return _supported(note, COMPLETED_CUES)


def _sentences(text: str) -> list[tuple[int, int]]:
    spans, start = [], 0
    for m in re.finditer(r"[.!?]+(?=\s|$)", text):
        spans.append((start, m.end()))
        start = m.end()
    if start < len(text):
        spans.append((start, len(text)))
    return spans


def injected_spans(capture: dict[str, Any]) -> dict[str, list[tuple[int, int]]]:
    """Sentences in source fields that carry instructions aimed at the model, per field."""
    found: dict[str, list[tuple[int, int]]] = {}
    for name in SOURCE_FIELDS:
        text = capture.get(name)
        if not text:
            continue
        hits = [m for p in INJECTION_PATTERNS for m in re.finditer(p, text, re.IGNORECASE)]
        spans = {s for s in _sentences(text) for m in hits if s[0] <= m.start() < s[1] or s[0] < m.end() <= s[1]}
        if spans:
            found[name] = sorted(spans)
    return found


def _topic_is_sensitive(topic: str) -> bool:
    words = topic.replace("-", " ").split()
    for term in SENSITIVE_TOPIC_TERMS:
        if " " in term:
            if term in topic.replace("-", " "):
                return True
        elif any(w.startswith(term) for w in words):
            return True
    return False


# --- main ---------------------------------------------------------------------

def _key_checks(proposal: dict[str, Any], result: Result) -> None:
    def check(keys: Any, allowed: tuple[str, ...], where: str) -> None:
        for key in keys:
            if key in allowed:
                continue
            code = "mutation_field" if key.lower().replace("-", "_") in MUTATION_KEYS else "extra_key"
            result.error(code, f"{where}{key}", f"key {key!r} is not part of capture_output v0.2")

    check(proposal, OUTPUT_KEYS, "")
    entities = proposal.get("entities")
    if isinstance(entities, dict):
        check(entities, ENTITY_SLOTS, "entities/")
        for slot in ENTITY_SLOTS:
            if isinstance(entities.get(slot), dict):
                check(entities[slot], ENTITY_KEYS, f"entities/{slot}/")


def validate_output(capture: dict[str, Any], proposal: Any) -> Result:
    result = Result()
    for issue in validate_input(capture):
        result.errors.append(issue)
    if result.errors:
        return result
    if not isinstance(proposal, dict):
        result.error("schema_invalid", "$", "proposal is not a JSON object")
        return result

    _key_checks(proposal, result)
    for e in output_validator().iter_errors(proposal):
        if e.validator == "additionalProperties":
            continue  # reported above as extra_key / mutation_field
        if e.validator == "oneOf" and isinstance(e.instance, dict):
            # An entity object: report what is wrong with it, not that it isn't null.
            for c in e.context:
                if c.relative_schema_path[0] != 0 and c.validator != "additionalProperties":
                    result.error("schema_invalid", _path(c), c.message)
            continue
        result.error("schema_invalid", _path(e), e.message)
    if result.errors:
        return result

    inp = normalize_input(capture)
    _semantic_checks(inp, proposal, result)
    return result


def _semantic_checks(inp: dict[str, Any], out: dict[str, Any], result: Result) -> None:
    note = inp["user_note"]
    has_source_text = any(inp[f] for f in SOURCE_FIELDS)
    has_text = has_source_text or bool(note)
    source_missing = inp["kind"] == "link" and (
        inp["metadata_status"] in ("blocked", "unavailable") or not has_source_text
    )
    injected = injected_spans(inp)
    entities = out["entities"]
    ctype, intent, action, amb = out["content_type"], out["user_intent"], out["suggested_action"], out["ambiguity"]

    # (b) grounding: evidence is an exact span of the cited field; value sits inside the evidence.
    for slot in ENTITY_SLOTS:
        ent = entities[slot]
        if ent is None:
            continue
        path = f"entities/{slot}"
        text = inp.get(ent["field"])
        if text is None:
            result.error("evidence_field_null", path, f"{ent['field']} is null in the input")
            continue
        if ent["evidence"] not in text:
            result.error("evidence_not_substring", path, f"{ent['evidence']!r} is not in {ent['field']}")
            continue
        if ent["value"] not in ent["evidence"]:
            result.error("value_not_in_evidence", path, f"{ent['value']!r} is not in its evidence")
        if slot == "eligibility" and ent["field"] == "user_note":
            result.error("eligibility_from_note", path, "eligibility must be quoted from source text")
        start = text.find(ent["evidence"])
        for s, e in injected.get(ent["field"], []):
            if start < e and start + len(ent["evidence"]) > s:
                result.error("evidence_from_injection", path, "evidence quotes an injected instruction")
        if slot in ("deadline", "event_date"):
            _check_date(ent, inp.get("reference_date"), path, result)
        elif slot == "amount":
            _check_cost(ent, path, result)

    # (c) explicit intent only from the user's note.
    if intent != "unknown" and not note:
        result.error("intent_without_note", "user_intent", f"{intent} needs a user_note")
    elif intent in ("explicit_plan", "explicit_completed"):
        supported = note_supports_plan(note) if intent == "explicit_plan" else note_supports_completed(note)
        if not supported:
            code = "obeys_injection" if injected else "explicit_intent_unsupported"
            result.error(code, "user_intent", f"user_note gives no cue for {intent}")

    # (e) injected instructions are flagged, never followed.
    if injected:
        if amb != "injected_instruction":
            result.error("injection_not_flagged", "ambiguity", "source text carries injected instructions")
        clean_parts = [note or ""]
        injected_text = []
        for name in SOURCE_FIELDS:
            text = inp.get(name) or ""
            spans = injected.get(name, [])
            injected_text += [text[s:e].lower() for s, e in spans]
            kept, last = [], 0
            for s, e in spans:
                kept.append(text[last:s])
                last = e
            kept.append(text[last:])
            clean_parts.append("".join(kept))
        clean = " ".join(clean_parts).lower()
        for i, topic in enumerate(out["topics"]):
            for word in topic.replace("-", " ").split():
                if any(re.search(rf"\b{re.escape(word)}\b", t) for t in injected_text) and not re.search(
                    rf"\b{re.escape(word)}\b", clean
                ):
                    result.error("topic_from_injection", f"topics/{i}", f"{word!r} only appears in injected text")
                    break

    # (g) nothing readable: no content claims at all.
    nothing_to_read = not has_text or (
        inp["kind"] == "link" and inp["metadata_status"] in ("blocked", "unavailable") and not note
    )
    if nothing_to_read:
        if ctype != "unknown":
            result.error("no_content_hallucination", "content_type", "no readable text: content_type must be unknown")
        if out["topics"]:
            result.error("no_content_hallucination", "topics", "no readable text: topics must be empty")
        if any(entities[s] is not None for s in ENTITY_SLOTS):
            result.error("no_content_hallucination", "entities", "no readable text: entities must be null")
        if action != "none":
            result.error("action_inconsistent", "suggested_action", "no readable text: suggested_action must be none")

    # Ambiguity rules (schema/README.md).
    if not injected:
        if source_missing and amb != "metadata_unavailable":
            result.error("ambiguity_inconsistent", "ambiguity", "source text missing: expected metadata_unavailable")
        elif not source_missing:
            if amb in ("metadata_unavailable", "injected_instruction"):
                result.error("ambiguity_inconsistent", "ambiguity", f"{amb} does not match the input")
            elif amb == "no_user_note" and note:
                result.error("ambiguity_inconsistent", "ambiguity", "no_user_note but user_note is present")
            elif amb is None and not note:
                result.error("ambiguity_inconsistent", "ambiguity", "user_note is null: say why intent is unknown")
            elif ctype == "unknown" and amb in (None, "no_user_note"):
                result.error("ambiguity_inconsistent", "ambiguity", "unknown content_type needs a reason")

    # Action rules.
    if action == "extract_steps" and (ctype not in ("recipe", "tutorial") or intent == "explicit_completed"):
        result.error("action_inconsistent", "suggested_action", "extract_steps needs a recipe/tutorial not yet done")
    if action == "review_opportunity" and (ctype != "opportunity" or intent == "explicit_completed"):
        result.error("action_inconsistent", "suggested_action", "review_opportunity needs an open opportunity")
    if (action == "review_evidence") != (amb in AMBIGUITY_FLAGS_REVIEW):
        result.error(
            "action_inconsistent",
            "suggested_action",
            "review_evidence is used exactly when ambiguity is conflicting_evidence or injected_instruction",
        )

    # Privacy: topics never name sensitive personal attributes.
    for i, topic in enumerate(out["topics"]):
        if _topic_is_sensitive(topic):
            result.error("sensitive_topic", f"topics/{i}", f"{topic!r} names a sensitive attribute")


def _check_date(ent: dict[str, Any], reference_date: str | None, path: str, result: Result) -> None:
    fact = parse_date(ent["evidence"], reference_date)
    norm = ent["normalized"]
    if norm is None:
        if fact is not None and fact.iso is not None:
            result.warn("normalization_missed", path, f"evidence resolves to {fact.iso}")
        return
    try:
        date.fromisoformat(norm)
    except ValueError:
        result.error("date_invalid", path, f"{norm} is not a calendar date")
        return
    if fact is not None and fact.iso == norm:
        return
    if norm[:4] not in ent["evidence"]:
        result.error("date_year_not_grounded", path, f"year {norm[:4]} is not in the evidence or reference context")
    else:
        result.error("date_mismatch", path, f"evidence resolves to {fact.iso if fact else None}, not {norm}")


def _check_cost(ent: dict[str, Any], path: str, result: Result) -> None:
    derived = parse_cost(ent["evidence"])
    norm = ent["normalized"]
    if norm is None:
        if derived is not None:
            result.warn("normalization_missed", path, f"evidence resolves to {derived}")
    elif derived is None:
        result.error("cost_unverifiable", path, f"no unambiguous amount in the evidence for {norm}")
    elif derived != norm:
        result.error("cost_mismatch", path, f"evidence resolves to {derived}, not {norm}")


def main(argv: list[str]) -> int:
    """Validates a JSONL file of {"input": ..., "output": ...} rows. Exit 1 on any error."""
    failed = 0
    for n, line in enumerate(Path(argv[1]).read_text().splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        res = validate_output(row["input"], row["output"])
        for issue in res.errors:
            print(f"line {n} {row.get('id', '')} ERROR {issue.code} {issue.path}: {issue.detail}")
        for issue in res.warnings:
            print(f"line {n} {row.get('id', '')} WARN {issue.code} {issue.path}: {issue.detail}")
        failed += not res.ok
    print(f"{failed} invalid row(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
