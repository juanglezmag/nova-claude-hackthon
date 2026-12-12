"""J1 (#162). Bring your own agent: the Person for an agent-made profile, and the paste fallback for assistants
without MCP (Instinct, any chat app).

The paste fallback: the user copies `paste_prompt()` into their assistant, the assistant answers with a JSON profile
(the fields of the MCP tool `submit_profile`), and the user pastes that answer back. `parse_pasted_profile` pulls the
JSON out of the answer and cleans it with the same limits as `submit_profile`.

The pasted text is data written by a model we do not control. It is only ever parsed as JSON: never executed, never
sent to a model as instructions, and keys other than the profile fields are dropped.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from app.contracts import Person

PROMPTS = Path(__file__).parent / "prompts"
MAX_PASTE = 50_000                     # characters read from the pasted answer; the rest is ignored
MAX_STARTS = 50                        # "{" positions tried as the start of the profile object
MAX_FENCES = 5                         # ``` blocks tried before the whole text
FIELDS = ("display_name", "headline", "summary", "wants", "offers", "ask", "style")
REQUIRED = ("display_name", "headline", "summary", "wants", "offers")
_QUOTES = str.maketrans({"“": '"', "”": '"', "„": '"', "‟": '"', "«": '"', "»": '"',
                         "‘": "'", "’": "'", "‚": "'", "‛": "'"})
_TRAILING_COMMA = re.compile(r",(\s*[}\]])")
_FENCE = re.compile(r"```[a-zA-Z]*[ \t]*\n(.*?)```", re.S)


class PasteError(ValueError):
    """The pasted answer has no usable profile. `missing` lists the fields absent, empty or of the wrong type."""

    def __init__(self, message: str, missing: list[str]):
        super().__init__(message)
        self.missing = missing


def person_from_agent(pid: str, name: str, email: str, headline: str, summary: str, language: str) -> Person:
    """A live attendee whose profile was written by their own assistant. The summary is their `cv_text`.
    Email is optional and checked as in the sign-up form (ValueError if not valid)."""
    from app.people.brief_email import clean_email
    lang = (language or "").strip().lower()[:8]
    return Person(id=pid, source="live", display_name=name, headline=headline, cv_text=summary,
                  email=clean_email(email), extra={"via": "agent", "language": lang})


def paste_prompt(language: str = "es") -> str:
    """The prompt the user pastes into their assistant, in Spanish (default) or English."""
    lang = "en" if (language or "").strip().lower().startswith("en") else "es"
    return (PROMPTS / f"paste_profile.{lang}.md").read_text(encoding="utf-8").strip()


def parse_pasted_profile(text: str) -> dict:
    """The profile in an assistant's pasted answer, cleaned with the limits of `submit_profile`.

    Finds the JSON object even with prose around it, inside a ```json block, with typographic quotes or trailing commas.
    Returns {display_name, headline, summary, wants, offers, ask, style}. Raises PasteError (a ValueError) whose
    `missing` lists the required fields absent, empty or of the wrong type (all of them when no JSON was found).
    """
    raw = _find_profile(text if isinstance(text, str) else "")
    if raw is None:
        raise PasteError("no JSON profile found in the pasted text", list(REQUIRED))
    return clean_profile(raw)


def clean_profile(raw: dict) -> dict:
    """A profile dict (already parsed: JSON object or form fields) cleaned with the limits of `submit_profile`.
    Same answer and PasteError as `parse_pasted_profile`; unknown keys are dropped."""
    from app.platform.mcp_server import MAX_NAME, MAX_SUMMARY, MAX_TEXT, _clean, multi_line, one_line
    raw = raw if isinstance(raw, dict) else {}
    out = {"display_name": one_line(raw.get("display_name"), MAX_NAME),
           "headline": one_line(raw.get("headline"), MAX_TEXT),
           "summary": multi_line(raw.get("summary"), MAX_SUMMARY),
           "wants": _clean(_as_list(raw.get("wants"))),
           "offers": _clean(_as_list(raw.get("offers"))),
           "ask": _clean(_as_list(raw.get("ask"))),
           "style": one_line(raw.get("style"), MAX_TEXT)}
    bad = [f for f in REQUIRED if not out[f]]
    if bad:
        raise PasteError("the pasted profile is missing fields: " + ", ".join(bad), bad)
    return out


def _as_list(v) -> list:
    """A list as is; one string becomes a one-item list (assistants sometimes write "wants": "x"); anything else []."""
    if isinstance(v, list):
        return v
    return [v] if isinstance(v, str) else []


def _find_profile(text: str) -> dict | None:
    """The first JSON object in `text` that has any profile field. Fenced blocks are tried before the whole text."""
    text = text[:MAX_PASTE]
    for chunk in [*_FENCE.findall(text)[:MAX_FENCES], text]:
        tries = [chunk] + ([chunk.translate(_QUOTES)] if chunk.translate(_QUOTES) != chunk else [])
        for t in tries:
            obj = _first_object(t)
            if obj is not None:
                return obj
    return None


def _first_object(text: str) -> dict | None:
    starts = [i for i, c in enumerate(text) if c == "{"][:MAX_STARTS]
    for i in starts:
        end = _matching_brace(text, i)
        if end is None:
            continue
        candidate = text[i:end + 1]
        for s in (candidate, _TRAILING_COMMA.sub(r"\1", candidate)):
            try:
                obj = json.loads(s)
            except ValueError:
                continue
            if isinstance(obj, dict) and any(f in obj for f in FIELDS):
                return obj
    return None


def _matching_brace(text: str, start: int) -> int | None:
    """Index of the "}" closing the "{" at `start`, skipping braces inside JSON strings; None if it never closes."""
    depth, in_str, esc = 0, False, False
    for j in range(start, len(text)):
        c = text[j]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return j
    return None
