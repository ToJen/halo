---
title: RealizationBench
emoji: 🔍
colorFrom: blue
colorTo: indigo
sdk: static
app_file: index.html
pinned: false
license: apache-2.0
short_description: Evidence. Not assumptions. Grounded structured inference
---

# RealizationBench

A post-training study in grounded structured inference, built for the White Circle Halo Competition (track `ft-hf`). This
page holds the writeup and a live demo. Paste a link's text or a note. The fine-tuned model returns the content type, the intent
stated in the note, a suggested action, and the deadline, date, place, amount and eligibility, each with an exact quote from the
input. The repository's validator checks every answer, and you can ask the untuned base model the same question side by side.

The model runs on a Modal GPU that sleeps when idle, so the first request takes about a minute.
