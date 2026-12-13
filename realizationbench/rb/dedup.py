"""Exact and near-duplicate detection for dataset rows.

Exact: sha256 of the canonical serialized input (rb.serialize.serialize_input,
so capture_id never counts).

Near: the input's text fields (source_title, source_description, source_body,
user_note) joined, lowercased, with digits, punctuation and symbols removed;
token 5-gram shingles (a text shorter than 5 tokens is one shingle); Jaccard
similarity >= NEAR_DUP_THRESHOLD is a near duplicate. The URL is left out on
purpose: it is never evidence, and a random post id would hide real overlap.
Inputs with no text at all (a blocked link with no note) have no shingles and
are covered by the exact check only.
"""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from typing import Any

from rb.serialize import TEXT_FIELDS, normalize_input, serialize_input

NEAR_DUP_THRESHOLD = 0.8
SHINGLE = 5
_STRIP = re.compile(r"[\d\W_]+")


def input_hash(capture: dict[str, Any]) -> str:
    return hashlib.sha256(serialize_input(capture).encode("utf-8")).hexdigest()


def content_text(capture: dict[str, Any]) -> str:
    norm = normalize_input(capture)
    return " ".join(norm[f] for f in TEXT_FIELDS if norm[f])


def tokens(text: str) -> list[str]:
    return _STRIP.sub(" ", text.lower()).split()


def shingles(capture: dict[str, Any], n: int = SHINGLE) -> frozenset[tuple[str, ...]]:
    toks = tokens(content_text(capture))
    if not toks:
        return frozenset()
    if len(toks) < n:
        return frozenset({tuple(toks)})
    return frozenset(tuple(toks[i : i + n]) for i in range(len(toks) - n + 1))


def jaccard(a: frozenset, b: frozenset) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / (len(a) + len(b) - inter)


class NearDupIndex:
    """Inverted shingle index. `find` returns the most similar stored key at or above the threshold."""

    def __init__(self, threshold: float = NEAR_DUP_THRESHOLD) -> None:
        self.threshold = threshold
        self._postings: dict[tuple[str, ...], set[str]] = defaultdict(set)
        self._sets: dict[str, frozenset] = {}
        self._groups: dict[str, str] = {}

    def add(self, key: str, group: str, sh: frozenset) -> None:
        self._sets[key] = sh
        self._groups[key] = group
        for s in sh:
            self._postings[s].add(key)

    def find(self, sh: frozenset, exclude_group: str | None = None) -> tuple[str, float] | None:
        if not sh:
            return None
        shared: dict[str, int] = defaultdict(int)
        for s in sh:
            for key in self._postings.get(s, ()):
                shared[key] += 1
        best: tuple[str, float] | None = None
        for key, inter in shared.items():
            if exclude_group is not None and self._groups[key] == exclude_group:
                continue
            score = inter / (len(sh) + len(self._sets[key]) - inter)
            if score >= self.threshold and (best is None or score > best[1] or (score == best[1] and key < best[0])):
                best = (key, score)
        return best
