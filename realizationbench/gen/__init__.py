"""Scenario templates and slot pools for the realizationbench dataset factory (see rb/generate.py).

The content_category family is not included in this version (see DATA_CARD.md); content-type variety comes
from the fact builders used by the other families. The v11_* and v12_* modules hold the generator v1.1 and v1.2
train-only supplements.
"""

from gen.families import (  # noqa: F401  (each module registers its templates)
    ambiguous,
    completed,
    contradiction,
    grounded,
    opportunity,
    plans,
    unavailable,
    v11_amounts,
    v11_boundary,
    v11_contradiction,
    v11_injection,
    v11_opp_event,
    v12_amounts,
    v12_media,
    v12_social,
    v12_steps,
    v12_teaser,
)
