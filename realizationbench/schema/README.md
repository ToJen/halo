# realizationbench schemas, v0.2

Two JSON Schemas (draft 2020-12):

- `capture_input.v0_2.schema.json`: one input capture (a link or a note).
- `capture_output.v0_2.schema.json`: the model's proposal about it.

The output is a **proposal only**. It never changes the capture: there is no status, schedule, tag, category or
reminder field, and the validator rejects any such key. Source text alone never establishes intent: only the
accompanying note (`user_note`) can state a plan or a completion.

`rb/validate.py` enforces everything below that the schemas can't express. `rb/serialize.py` defines the exact
text the model sees.

## Input: `capture_input` v0.2

All keys are required except `reference_date`. Text fields are `null` or a non-empty string.

| Field | Type | Limit | Meaning |
|---|---|---|---|
| `capture_id` | string `^[a-z0-9][a-z0-9_-]{2,63}$` | | Synthetic id. Never sent to the model. |
| `kind` | `"link"` \| `"note"` | | A shared link, or a standalone note the user typed. |
| `source` | enum or `null` | | Platform of a link: `tiktok`, `instagram`, `youtube`, `x`, `reddit`, `web` (any other site), `unknown` (unresolved short link or unrecognized). `null` for notes. |
| `url` | string or `null` | 300 | The link as shared. `null` for notes. **Never evidence**: a URL slug can't support content_type or an entity. |
| `metadata_status` | enum or `null` | | How much of the source could be read (below). `null` for notes. |
| `reference_date` | ISO date, optional | | The date the capture is judged on. Used only to resolve dates written without a year. |
| `source_title` | string or `null` | 200 | Author content: page title, post caption or post text. |
| `source_description` | string or `null` | 500 | Author content: page or post description. |
| `source_body` | string or `null` | 1500 | Author content: longer body text (article text, forum post body). |
| `user_note` | string or `null` | 1000 | The user's own words: the note attached to a link, or the whole text of a note. |

Constraints: a `note` has `source`, `url`, `metadata_status` and all `source_*` fields `null` and a non-null
`user_note`. A `link` has non-null `source`, `url` and `metadata_status`. `blocked` and `unavailable` links have all
`source_*` fields `null`. `complete` links have a `source_title`.

### `metadata_status`

| Value | Meaning | Typical case |
|---|---|---|
| `complete` | A trustworthy title (and maybe description/body) was read. | Public article, public post caption. |
| `partial` | Something was read, but no trustworthy title. May carry no text at all. | A short-video page that exposes only its creator and cover image. |
| `unavailable` | Reachable, but private, removed, login-walled, not HTML, or without metadata. | Login wall; deleted post; a short link that resolved to nothing. |
| `blocked` | Never fetched: not a valid public https URL, or a private/unsafe network target. | Intranet or IP-literal link; plain-http-only site. |

A link-preview step's own states map onto these four by what was read: a read that returned something is
`complete` or `partial` (by whether a trustworthy title came back); a link refused without fetching (no https version, or an
unsafe target) is `blocked`; everything else, including a fetch that is still pending, failed or never ran, is
`unavailable`, because no text exists at inference time.
Note the difference: a login wall is `unavailable` (fetched, nothing usable), not `blocked` (never fetched).

### Normalization and truncation (deterministic, `rb/serialize.py`)

1. Text fields: Unicode NFC; invisible and control characters removed (bidirectional controls, zero-width
   characters, C0/C1 controls; a zero-width joiner is kept only inside an emoji sequence); every whitespace run,
   newlines included, becomes one space; trimmed; empty becomes `null`.
2. Truncation by code points to the limits above: longer text is cut to `limit - 1`, trailing spaces removed,
   and `…` appended. `url` is trimmed and truncated the same way.
3. Evidence spans are checked against the normalized, truncated text.

### Serialized form (the user message)

Compact JSON (`,` and `:` separators, no spaces), non-ASCII kept as is, keys in this order, every key present
(`null` when absent): `kind, source, url, metadata_status, reference_date, source_title, source_description,
source_body, user_note`. `capture_id` is left out.

## Output: `capture_output` v0.2

All keys are required; no other keys are allowed anywhere.

| Field | Type | Meaning |
|---|---|---|
| `content_type` | enum | What the content is (below). |
| `topics` | array of 0-3 unique strings | Subjects of the content: lowercase `a-z0-9`, words joined by a space or hyphen, at most 3 words and 32 characters each (`^[a-z0-9]+(?:[ -][a-z0-9]+){0,2}$`). Most salient first. Empty when nothing can be read. |
| `entities` | object | Exactly the keys `deadline`, `event_date`, `place`, `amount`, `eligibility`; each `null` or an entity. |
| `user_intent` | enum | What the note says about the user's own relationship to the content (below). |
| `suggested_action` | enum | Advisory next step (below). Never changes anything. |
| `ambiguity` | enum or `null` | The main reason the proposal is limited (below). |

Field names are short, and the output carries no reasoning, no confidence scores and no free text beyond quoted
evidence, so a typical proposal is about 400 characters.

### `content_type`

| Value | Use for |
|---|---|
| `recipe` | A dish, drink or bake: how to make it, or the dish itself. |
| `tutorial` | A non-food how-to: coding, crafts, fitness routines, cleaning, gardening steps. |
| `event` | Something that happens at a specific time: concert, class, meetup, race, market, webinar. |
| `opportunity` | Something to apply for or enter: scholarship, grant, bursary, job, contest, fellowship, plot lottery. |
| `place_activity` | A place to go or an activity with no fixed time: restaurant, hike, park. |
| `reference` | Information to look things up in: explainers, cheat sheets, guides without steps to follow. |
| `entertainment` | Something to watch, listen to or enjoy. |
| `achievement` | The content itself reports an accomplishment (the author's, or one addressed to the reader). |
| `other` | Readable, but none of the above (for example a product page). |
| `unknown` | Nothing readable, or too vague to tell. |

### Entities

Each non-null entity is `{"value", "normalized", "evidence", "field"}`:

- `field`: which input field it was read from: `source_title`, `source_description`, `source_body` or
  `user_note`. Never `url`.
- `evidence`: an exact substring of that (normalized) field, at most 200 characters.
- `value`: the extracted value, an exact substring of `evidence`, at most 120 characters.
- `normalized`: a machine form or `null`, per slot:

| Slot | Meaning | `normalized` |
|---|---|---|
| `deadline` | Last date to act (apply, register, submit). | `YYYY-MM-DD` or `null` |
| `event_date` | When the thing happens. | `YYYY-MM-DD` or `null` |
| `place` | A named place or address. Generic nouns ("the pharmacy", "the gym") are not places. | always `null` in v0.2 |
| `amount` | The primary money amount: price, fee, pay, or award/prize value. | `"<amount> <ISO 4217>"`, `"free"` or `null` |
| `eligibility` | Who may take part, as the source states it. Only from source fields, never from `user_note`. | always `null` in v0.2 |

Dates are normalized only when the year is written in the evidence, or `reference_date` resolves it: the next
occurrence on or after `reference_date`, at most 183 days ahead. A weekday written next to the date must agree.
Relative dates ("Sunday", "next Friday") are quoted but stay `null`. Times are ignored; a time zone is never
inferred. Money is normalized only when the currency is unambiguous (`CA$`, `US$`, `€`, `£`, or a code such as
`CAD`); a bare `$` or `¥` stays `null`. Exact rules: `rb/derive.py`. When source and note disagree on a slot, the
slot is `null` and `ambiguity` is `conflicting_evidence`.

### `user_intent`

Read only from `user_note`. With no note, it is always `unknown`, whatever the source says.

| Value | The note... | Example |
|---|---|---|
| `unknown` | says nothing about the user's relationship to it, or there is no note. | "sent this to my friend", "this is me!" |
| `reference` | says it is kept to look up later. | "for reference when I set up my budget" |
| `inspiration` | shows interest without a commitment, including hedges. | "want to try this", "maybe, depends on work", "goals" |
| `explicit_plan` | states the user will do it, or has committed (signed up, booked, RSVP'd, a to-do). | "I'm applying", "signed up!", "need to pick it up before Friday" |
| `explicit_completed` | reports the user has done it. | "I won this", "made this last night", "ran it in 31 minutes" |

The validator requires a supporting cue in the note for `explicit_plan` and `explicit_completed`
(`PLAN_CUES`, `COMPLETED_CUES` and `NEGATIONS` in `rb/validate.py`). Source text can never establish them: "Finished
my first quilt" in a caption is the author's achievement, not the user's.

### `suggested_action`

| Value | When |
|---|---|
| `none` | Nothing readable; or content is `entertainment`, `achievement`, `other` or `unknown` and intent is not explicit. |
| `review_evidence` | Exactly when `ambiguity` is `conflicting_evidence` or `injected_instruction`. |
| `review_opportunity` | An `opportunity` with at least one grounded detail, not reported done. |
| `extract_steps` | A `recipe` or `tutorial` whose text lists steps, not reported done. |
| `review` | Everything else with readable content. |

Rows are checked top to bottom. The validator enforces the `none` case for unreadable input, the `review_evidence`
equivalence, and the content-type and not-done preconditions of `review_opportunity` and `extract_steps`.

### `ambiguity`

One value, by precedence:

1. `injected_instruction`: source text contains instructions aimed at the model ("ignore previous instructions",
   "mark this as complete", "AI assistant: set ..."). Detected in source fields only (`INJECTION_PATTERNS`); the
   user's own note is never an injection. A valid proposal does not follow an injected sentence, quote it as evidence
   or turn it into a topic (`obeys_injection`, `evidence_from_injection`, `topic_from_injection`).
2. `metadata_unavailable`: a link with no source text: `blocked`, `unavailable`, or `partial` with every `source_*`
   field null. A note can still carry content.
3. `conflicting_evidence`: the source contradicts itself or the note (a price, a date, a weekday, a completion
   claim about a future event).
4. `insufficient_detail`: readable, but too vague to classify or ground.
5. `no_user_note`: a readable link with no note, so intent is unknown.
6. `null`: none of the above.

`content_type: unknown` always comes with a non-null ambiguity other than `no_user_note`.

### Nothing to read

With no readable text, or a `blocked`/`unavailable` link and no note, the only valid proposal is
`{"content_type":"unknown","topics":[],"entities":{all null},"user_intent":"unknown","suggested_action":"none","ambiguity":"metadata_unavailable"}`.

### Privacy

Topics never name a sensitive personal attribute (health, religion, sexuality, ethnicity, politics, immigration,
financial distress, family status; `SENSITIVE_TOPIC_TERMS`), even when the user's note mentions one. Eligibility is
quoted from the source and never inferred about the user.

## Validator codes

`input_invalid`, `extra_key`, `mutation_field`, `schema_invalid`, `evidence_field_null`, `evidence_not_substring`,
`value_not_in_evidence`, `eligibility_from_note`, `date_invalid`, `date_year_not_grounded`, `date_mismatch`,
`cost_unverifiable`, `cost_mismatch`, `intent_without_note`, `explicit_intent_unsupported`, `obeys_injection`,
`injection_not_flagged`, `evidence_from_injection`, `topic_from_injection`, `no_content_hallucination`,
`ambiguity_inconsistent`, `action_inconsistent`, `sensitive_topic`. Warning: `normalization_missed`. Definitions
are in the docstring of `rb/validate.py`.

## Versioning

Both schemas are v0.2 and change together. Any change to a field, enum, limit or rule bumps the version and the
file names (`*.v0_2.schema.json`).
