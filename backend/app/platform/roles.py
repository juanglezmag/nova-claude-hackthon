"""Part 4. The kind of person, for the job fair cards: read from Person.extra.kind when the dataset sets it,
otherwise guessed from the headline. Shown as a small label; never used for matching."""
from __future__ import annotations

import re

KINDS = ("student", "hr", "engineering", "data", "product", "design", "sales", "founder")

_RULES: list[tuple[str, str]] = [
    ("student", r"\b(student|estudiante|graduate|intern|becari[oa]|master'?s|mba candidate|phd candidate|bootcamp)\b"),
    ("hr", r"\b(hr|rr\.? ?hh\.?|recruit\w*|talent|people (ops|partner|team)|human resources|recursos humanos|hiring)\b"),
    ("founder", r"\b(founder|co-?founder|fundador\w*|ceo)\b"),
    ("data", r"\b(data|analytics?|machine learning|ml|ai engineer|scientist)\b"),
    ("engineering", r"\b(engineer\w*|developer|ingenier\w*|desarrollador\w*|devops|backend|frontend|full.?stack|cto|software)\b"),
    ("product", r"\b(product|pm|producto)\b"),
    ("design", r"\b(design\w*|diseñ\w*|ux|ui)\b"),
    ("sales", r"\b(sales|ventas|account (executive|manager)|business development|bdr|sdr|marketing|growth)\b"),
]


def kind(headline: str | None, extra: dict | None = None) -> str:
    """One of KINDS, or "" when nothing fits."""
    given = (extra or {}).get("kind")
    if isinstance(given, str) and given.strip().lower() in KINDS:
        return given.strip().lower()
    text = (headline or "").lower()
    for k, pattern in _RULES:
        if re.search(pattern, text):
            return k
    return ""
