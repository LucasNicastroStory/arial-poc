"""Name comparison for BR-103(a), (e) and (f)."""

from __future__ import annotations

import re

IGNORED_SUFFIXES = frozenset({"inc", "llc", "co", "corp", "company"})
_PUNCT = re.compile(r"[^\w\s]")


def normalize_name(name: str) -> str:
    """Lowercase, drop punctuation, drop the suffixes Inc, LLC, Co, Corp and Company."""
    words = _PUNCT.sub(" ", name.lower()).split()
    return " ".join(w for w in words if w not in IGNORED_SUFFIXES)


def same_name(a: str, b: str) -> bool:
    return normalize_name(a) == normalize_name(b)


def parse_guarantors(value: str | None) -> list[str]:
    """'Okafor Family Holdings LLC' -> [..]; 'None' or empty -> []; several are separated by ';'."""
    if value is None or value.strip().lower() in {"", "none", "n/a"}:
        return []
    return [part.strip() for part in value.split(";") if part.strip()]
