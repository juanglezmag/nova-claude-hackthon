"""Contact-detail scrubbing for public text (C6).

Free text that reaches the front (names, headlines, CVs, "why") must not carry emails, phone
numbers or links: they would let a reader contact someone outside the app. `scrub_contact` removes
them with simple regexes. It only deletes; it never adds or reveals anything, so a masked Nova name
("E*** O.") passes through untouched.
"""
from __future__ import annotations

import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.|(?:[\w-]+\.)?linkedin\.com)[^\s,;<>()\"']*", re.IGNORECASE)
# +34 612 345 678, +1 (415) 555-0100, 0034 612345678
_PHONE_INTL = re.compile(r"(?<!\w)(?:\+|00)\d[\d\s().-]{7,}\d")
# Spanish mobile/landline: 612 345 678, 612-345-678, 612345678, 612 34 56 78
_PHONE_ES = re.compile(r"(?<![\d.])[6-9]\d{2}(?:[\s.-]?\d{3}[\s.-]?\d{3}|[\s.-]\d{2}[\s.-]\d{2}[\s.-]\d{2})(?!\d)")


def scrub_contact(text: str | None) -> str:
    """`text` without emails, phone numbers and URLs (http(s), www, linkedin.com)."""
    if not text:
        return ""
    out = text
    for rx in (_EMAIL, _URL, _PHONE_INTL, _PHONE_ES):
        out = rx.sub("", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"[ \t]+([,;:.])", r"\1", out)        # "Engineer , X" left by a removal
    out = re.sub(r"(?:,\s*){2,}", ", ", out)
    lines = (ln.strip(" \t,;|-:") for ln in out.split("\n"))
    return "\n".join(lines).strip()
