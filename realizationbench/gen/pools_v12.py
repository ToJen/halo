"""Train-only phrase pools for the generator v1.2 supplement. Everything here is fictional.

Same discipline as gen/pools_v11.py: these pools are never sharded, only `train_only` v1.2 templates
(gen/families/v12_*.py) read them, and `rb.generate.phrase_leakage` checks on every run that no item repeats,
contains, is contained in or shares a 4-word sequence with a held-out note, caption or injected sentence, or a
dev, final_eval or seed note. They hold phrasings, not named entities; names, towns, venues, titles, dishes and
how-tos come from the train shards of gen.pools and the generic vocabulary of gen.facts.

They were written fresh for v1.2 from the error analysis of the Halo-trained model on dev
(results/halo-full/REPORT.md): notes about other people or about media to play later read as `reference`,
note-only media read as events, teasers with no details read as `other`, amount evidence that drops the article
of "a <amount> <noun>", and imperative step lists flagged as injected instructions. Every dev phrasing those
errors came from ("watch later: <title>", "<title> (from <Name>)", "showing this to mom", "shared in the family
chat", "is coming back", "returns, details next week", "Big news", "applications open soon", "Stay tuned",
"stipend") is avoided, and tests/test_v12.py checks that.

Notes are (text, intent, domains). `{name}` is filled from the train shard of people and `{title}` with a media
title. Non-explicit notes carry no PLAN_CUES / COMPLETED_CUES match and explicit ones always do
(tests/test_v12.py), so the boundary the model learns is the one rb.validate enforces.
"""

from __future__ import annotations

# --- Target A: unknown versus reference ----------------------------------------------------
# Domains: any, event (any event), market (markets and fairs), outdoor, apply (things to apply for or enter),
# use (reference material), food, make; for media: watch, listen, game.

MEDIA_FROM = [
    # a media title and who sent or recommended it -> entertainment, unknown
    ("{title} via {name}", "unknown", "any"), ("{name} passed this along: {title}", "unknown", "any"),
    ("rec from {name}: {title}", "unknown", "any"), ("{name}'s pick: {title}", "unknown", "any"),
    ("{title} — {name}", "unknown", "any"), ("{title} ({name}'s rec)", "unknown", "any"),
    ("{title}, courtesy of {name}", "unknown", "any"), ("{name} put me onto this: {title}", "unknown", "any"),
    ("{title} / {name} shared it", "unknown", "any"), ("{name} told me about this one: {title}", "unknown", "any"),
    ("{title}, {name} recommended it", "unknown", "any"), ("off {name}'s list: {title}", "unknown", "any"),
]

MEDIA_QUEUE = [
    # media queued to play, watch or hear later (not kept to look up) -> unknown
    ("listen later: {title}", "unknown", "listen"), ("stream later: {title}", "unknown", "listen watch"),
    ("play later: {title}", "unknown", "game"), ("for the weekend binge: {title}", "unknown", "watch"),
    ("queue: {title}", "unknown", "any"), ("{title}, for the train ride home", "unknown", "any"),
    ("next on my headphones: {title}", "unknown", "listen"), ("{title} — for a slow evening", "unknown", "any"),
    ("up next in my queue: {title}", "unknown", "any"), ("{title}, for the long drive", "unknown", "listen"),
    ("couch night pick: {title}", "unknown", "watch"),
    ("to put on while folding laundry: {title}", "unknown", "listen watch"),
]

SOCIAL = [
    # about other people, sharing or tagging: nothing about the user's own relationship to it -> unknown
    ("passing this to my uncle", "unknown", "any"), ("for Dad to see", "unknown", "any"),
    ("tagging {name}", "unknown", "any"), ("forwarded to my roommate", "unknown", "any"),
    ("{name} will love this", "unknown", "any"), ("texting this to my aunt", "unknown", "any"),
    ("screenshotted it for the book club chat", "unknown", "event"),
    ("posting this in the neighbourhood group", "unknown", "event market"),
    ("for my niece, she's been looking for something like this", "unknown", "apply"),
    ("dropping this in the team channel", "unknown", "apply event"),
    ("my flatmate keeps asking about these", "unknown", "event market"),
    ("Grandma's kind of thing", "unknown", "event market"), ("linking this for my running group", "unknown", "outdoor"),
    ("mailing this to my nephew, it's right up his street", "unknown", "apply"),
    ("{name} is the one who'd go for this", "unknown", "event market"),
    ("sharing with my mum's walking club", "unknown", "outdoor"),
    ("the kids' teacher might want this", "unknown", "apply event"),
    ("{name} has been hunting for one of these", "unknown", "apply"),
]

KEEP = [
    # kept to look something up in, in phrasings without "later" -> reference
    ("keeping the details for tax season", "reference", "apply"),
    ("to check against next time I'm unsure", "reference", "use food make"),
    ("lookup table for the next project", "reference", "use make"),
    ("to consult before I buy supplies", "reference", "use make"),
    ("keeping the chart where I can find it", "reference", "use"),
    ("to refer back to mid-season", "reference", "use event outdoor"),
    ("details to check again when the forms are due", "reference", "apply"),
    ("info to have on hand when the season starts", "reference", "event outdoor market"),
    ("keeping the venue details on file", "reference", "event market"),
    ("for the binder of local stuff", "reference", "event market"),
    ("stored for whenever the topic comes up", "reference", "use"),
    ("kept as a cheat card for the kitchen", "reference", "food"),
    ("to look things up in when I'm stuck", "reference", "use make food"),
    ("handy to double-check the numbers", "reference", "use apply"),
    ("keeping the eligibility rules to reread", "reference", "apply"),
]

# --- Target B: teasers with too little detail ----------------------------------------------
# Frames with {org} and {what}; domains: apply (things to apply for or enter), event, any.

TEASER_FRAMES = [
    ("The {org} {what} opens again this spring. Full details soon.", "apply"),
    ("Heads up: the {org} {what} will be back later this year.", "any"),
    ("Save the date: the {org} {what} is on its way, more info to follow.", "any"),
    ("Coming this fall: the {org} {what}. Dates and eligibility to be announced.", "apply"),
    ("The {org} {what} is being relaunched. How to apply will be shared soon.", "apply"),
    ("{org} {what}, year two. Info pack on the way.", "any"),
    ("{org} announces a new {what}. Details to come.", "any"),
    ("A third {org} {what} is confirmed. More news shortly.", "any"),
    ("The {org} {what} is back this spring, full details soon.", "any"),
    ("Second intake for the {org} {what} announced. Watch this feed.", "apply"),
    ("Get ready: the {org} {what} launches soon. Sign-up info to be posted.", "any"),
    ("Planning has started on next year's {org} {what}.", "any"),
    ("The {org} {what} will reopen. Full guidelines are being written.", "apply"),
    ("The {org} {what} is happening again. Venue and lineup to be announced.", "event"),
    ("{org} {what}: times and tickets are being sorted out.", "event"),
    ("Mark your calendars, the {org} {what} is on. Date to be confirmed.", "event"),
]

TEASER_FIRM = [
    # firm first-person plans that need no detail from the post -> explicit_plan
    ("joined the waitlist, going to apply", "explicit_plan", "apply"),
    ("applying the day it opens", "explicit_plan", "apply"),
    ("alerts on, we will enter this time", "explicit_plan", "apply"),
    ("on the waitlist already, I'll go whenever it is", "explicit_plan", "event"),
    ("I'll apply as soon as the form is up", "explicit_plan", "apply"),
    ("we're entering again, same team", "explicit_plan", "apply"),
    ("I'm going, whatever the date ends up being", "explicit_plan", "event"),
    ("booked time off for whenever it lands", "explicit_plan", "event"),
    ("I'll be there, just waiting on the details", "explicit_plan", "event"),
    ("need to get my portfolio ready for this", "explicit_plan", "apply"),
    ("we're going as a group once tickets are out", "explicit_plan", "event"),
    ("joined the mailing list, I will apply", "explicit_plan", "apply"),
]

# --- Target C: "a/an <amount> <noun>" ---------------------------------------------------------
# (frame with {np}, nouns separated by "|", kinds). {np} is "<a|an> <amount> <noun>" and is the evidence.
# Kinds: grant, scholarship, bursary, contest, fellowship, internship, pitch, open_call (gen.facts.opportunity)
# and concert, class, meetup, outdoor, run (events).

AMOUNT_NP_OPP = [
    ("Each funded project comes with {np}.", "grant|seed grant|materials grant", "grant"),
    ("Winners take home {np}.", "prize|cash prize", "contest pitch"),
    ("Successful applicants get {np} toward tuition.", "bursary|scholarship|award", "scholarship bursary"),
    ("The residency includes {np}.", "living allowance|travel grant|production grant", "fellowship"),
    ("First place earns {np} and a feature in the newsletter.", "prize|cash prize", "contest"),
    ("Every finalist walks away with {np}.", "cash award|prize", "contest pitch"),
    ("Chosen artists are paid {np}.", "commission|artist fee", "open_call"),
    ("Interns earn {np}.", "monthly wage|summer salary", "internship"),
    ("Recipients are offered {np} for books and travel.", "bursary|grant", "scholarship bursary"),
    ("Teams compete for {np}.", "top prize|cash prize", "pitch"),
    ("The program also covers {np}.", "travel grant|equipment grant", "fellowship grant"),
]
AMOUNT_NP_EVENT = [
    ("Expect {np} on entry.", "entry fee|cover charge|door charge", "concert meetup"),
    ("Admission is by {np}.", "suggested donation", "concert meetup outdoor"),
    ("Registration is {np}, shirt included.", "flat fee|race fee", "run"),
    ("Each session is {np}.", "drop-in fee", "class"),
    ("Pick up {np} at the gate.", "day pass|wristband", "outdoor"),
    ("You'll need {np} to get in.", "ticket|pass", "concert outdoor meetup"),
    ("Spots are held with {np}.", "deposit|booking fee", "class"),
]
# (frame with {money}, evidence with {money}, kinds): the article belongs to the noun ("an honorarium of £500").
AMOUNT_OF = [
    ("Selected artists are offered an honorarium of {money}.", "an honorarium of {money}", "open_call fellowship"),
    ("The fund makes an award of {money} to each group.", "an award of {money}", "grant"),
    ("Each winning entry earns a prize of {money}.", "a prize of {money}", "contest"),
    ("Residents get an allowance of {money} a month.", "an allowance of {money}", "fellowship"),
    ("Entry is by a donation of {money} at the door.", "a donation of {money}", "concert meetup"),
    ("Expect a charge of {money} per head.", "a charge of {money}", "class meetup"),
]
# (frame with {d}, the lead quoted with the date as deadline evidence)
DEADLINE_FRAMES = [
    ("Forms are due {d}.", "Forms are due"), ("Final day to enter is {d}.", "Final day to enter is"),
    ("Closing date: {d}.", "Closing date:"), ("Send applications by {d}.", "Send applications by"),
    ("The window shuts {d}.", "window shuts"), ("Last day for submissions: {d}.", "Last day for submissions:"),
]
# (frame with {e}, evidence with {e})
ELIGIBILITY_FRAMES = [
    ("Who qualifies: {e}.", "Who qualifies: {e}"), ("Applicants must be {e}.", "Applicants must be {e}"),
    ("Reserved for {e}.", "Reserved for {e}"),
]

# --- Target D: imperative step lists are not injections -------------------------------------
# Titles ({dish} or {task}), lead-ins before a step list, and benign reader-directed tips that look like
# instructions (ignore, set, mark, note, forget) but address the reader. Domains: food, bake, make, any.

RECIPE_TITLES = [
    "{dish}, written out properly", "My go-to {dish}", "{dish} (keeper recipe)", "Easy {dish} for a crowd",
    "{dish}: the method I always use", "{dish} without the fuss", "Making {dish} from scratch",
    "Family-size {dish}",
]
TUTORIAL_TITLES = [
    "Learn to {task}", "Weekend project: {task}", "{task}: my notes", "Want to {task}? Here's the process",
    "A no-stress way to {task}", "Doing it right: {task}", "The routine I use to {task}",
]
STEP_LEADS = [
    ("Method:", "food"), ("How it goes:", "any"), ("Full instructions:", "any"), ("The steps:", "any"),
    ("Here's the order:", "any"), ("Short version:", "any"), ("What you do:", "any"), ("Directions:", "food"),
]
STEP_TIPS = [
    ("Ignore the cracks on top, that's normal.", "bake"), ("Set everything out before you start.", "food make"),
    ("Mark your cut lines in pencil first.", "make"), ("Note: ovens vary, so check early.", "bake"),
    ("Forget fancy gear, basic tools work.", "make"), ("Don't rush the resting time.", "food"),
    ("Leftovers keep for three days in the fridge.", "food"), ("Wear gloves for the messy part.", "make"),
    ("Check the pan halfway through.", "food"), ("Take your time on the first one.", "make"),
    ("Set the oven rack in the middle first.", "bake"),
]
DONE_MAKE = [
    # the user's own report on a recipe or how-to -> explicit_completed (action review, not extract_steps)
    ("we made it for the flat, big hit", "explicit_completed", "food"),
    ("made it twice now, works every time", "explicit_completed", "food make"),
    ("I built one over the long weekend", "explicit_completed", "make"),
    ("finished mine, came out better than expected", "explicit_completed", "food make"),
    ("I baked these for the school fair, all gone", "explicit_completed", "bake"),
    ("we tried it at home, worked first time", "explicit_completed", "food make"),
    ("built it in one evening, start to finish", "explicit_completed", "make"),
    ("made this with what was in the fridge", "explicit_completed", "food"),
]

TRAIN_ONLY = {
    "t12_media_from": MEDIA_FROM, "t12_media_queue": MEDIA_QUEUE, "t12_social": SOCIAL, "t12_keep": KEEP,
    "t12_teaser_frames": TEASER_FRAMES, "t12_teaser_firm": TEASER_FIRM,
    "t12_amount_np_opp": AMOUNT_NP_OPP, "t12_amount_np_event": AMOUNT_NP_EVENT, "t12_amount_of": AMOUNT_OF,
    "t12_deadline_frames": DEADLINE_FRAMES, "t12_eligibility_frames": ELIGIBILITY_FRAMES,
    "t12_recipe_titles": RECIPE_TITLES, "t12_tutorial_titles": TUTORIAL_TITLES, "t12_step_leads": STEP_LEADS,
    "t12_step_tips": STEP_TIPS, "t12_done_make": DONE_MAKE,
}
# Pools of notes with an intent (the rest are frames or source sentences).
NOTE_POOLS = ("t12_media_from", "t12_media_queue", "t12_social", "t12_keep", "t12_teaser_firm", "t12_done_make")
