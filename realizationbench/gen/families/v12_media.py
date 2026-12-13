"""v1.2, train only. Target A: media named in a note or queued to play later (family ambiguous_no_action).

Dev errors of the Halo-trained model (results/halo-full/REPORT.md): a note that only names a video or song and who
sent it was read as an event or a reference, and a note queueing a title to watch later was read as reference
intent. schema/README.md: `reference` is a note that keeps something to look up later; a note that says nothing
about the user's own relationship to it is `unknown`. Here a note names a title with who sent or recommended it, in
attribution forms no held-out split uses (entertainment, unknown, none), or queues a title to play, stream or hear
later, as a note or on the linked post (unknown; the content type is the one the title or post supports).
"""

from __future__ import annotations

import re

from gen.core import N, S, link, note_scn, template
from gen.families.v12_common import LABEL12, V12, fits, note12

F = "ambiguous_no_action"
LISTEN = ("music", "podcast", "sounds", "playlist", "beats", "jazz", "choir", "orchestra", "cappella", "drum cover",
          "folk", "live session", "synthwave", "k-indie")
WHY_MEDIA = "Something to watch or hear: entertainment, no action. "


def media_domains(topics: list[str]) -> set[str]:
    """How a title is consumed: listen (music, podcasts, sounds), watch (videos, films, shows) or game."""
    joined = " ".join(topics)
    kinds = {"listen"} if any(w in joined for w in LISTEN) else {"watch"}
    return kinds | ({"game"} if "cozy games" in topics else set())


@template("an12_media_from", F, "media_note", weight=3, **V12)
def media_from(c):
    """Target A. A note that names a video, song or show and who sent it: entertainment, intent unknown, no action."""
    title, _, topics = c.pick("entertainment")
    note = note12(c, "t12_media_from", {"any"}, title=title)
    return [note_scn("entertainment", topics, note,
                     why=WHY_MEDIA + "Who sent it says nothing about the user's own relationship to it.")]


@template("an12_media_queue", F, "media_note", weight=3, **V12)
def media_queue(c):
    """Target A. A title queued to play, stream or hear later, as a note or on the linked post: intent unknown, not
    reference (nothing is kept to look up)."""
    title, desc, topics = c.pick("entertainment")
    text, intent, _ = c.choice(fits(c, "t12_media_queue", media_domains(topics)))
    why = WHY_MEDIA + "Queueing it to play later is not keeping it to look up: intent unknown."
    if c.chance(0.5):
        return [note_scn("entertainment", topics, N(text.format(title=title), intent, LABEL12["t12_media_queue"]), why=why)]
    # on the post itself the note only queues it: the title part of the frame is dropped
    short = re.sub(r"^[\s,:/—-]+|[\s,:/—-]+$", "", text.replace("{title}", ""))
    src = c.choice(["youtube", "tiktok", "instagram"])
    base = link("entertainment", topics, src, c.url(src), [S(title)], [S(desc)] if desc else [],
                note=N(short, intent, LABEL12["t12_media_queue"]), variant="note_queue12", why=why)
    return [base]
