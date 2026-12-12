"""Part 2. Keeps the private goal's wording out of the card's public fields, and reads the vault's ask items.

Why: conversation.leaks() ignores goal n-grams that also appear in the card's public fields. If Part 1's card copies
the private goal's wording into `wants` or `summary`, the agent could then say the goal unflagged. So after the card
is built, any public item sharing a 5-word sequence with `private_goal` (normalised: lowercase, accents stripped,
punctuation removed) is dropped, and such sentences are cut from `summary`. Then the public fields are joined as
leaks() joins them, and items that form a goal 5-gram across a field boundary are dropped too. Grams made only of
stopwords do not count, as in leaks(). Logs carry counts only, never card text.

`vault_ask(person_id, private_goal="", wants=())` returns the text of Part 3's vault ask items
(app.matching.vault.get) that cannot hint at one of the entry's secrets, nor at a job change the card's own private
goal or wants name (then goal items such as target companies go; skipped for recruiters), or [] on any failure. It is
used only for the cards handed to the conversation (`with_vault_ask`), never on the stored card: the stored card, the
mediator and the eval see no vault data.
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache

from app.agents.ask import normalize

log = logging.getLogger(__name__)

N = 5
# Same list as conversation.STOPWORDS (copied, not imported: conversation.py is edited by another task).
_EN = frozenset("""
a an and are as at be but by for from has have i in is it its me my of on or our so that the their them they this to
was we were what when where which who will with you your
""".split())
_ES = frozenset("""
al como con de del el en es esta este la las lo los mas me mi mis muy no o para pero por que se sin su sus un una
uno unos unas y ya yo
""".split())
STOPWORDS = _EN | _ES
EN_ONLY, ES_ONLY = _EN - _ES, _ES - _EN
LABELS = {"en": ("Looking for: ", "Can offer: "), "es": ("Busca: ", "Ofrece: ")}

_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def _grams(text: str) -> set[tuple[str, ...]]:
    words = normalize(text).split()
    return {g for g in (tuple(words[i:i + N]) for i in range(len(words) - N + 1)) if any(w not in STOPWORDS for w in g)}


def shares_goal(text: str, private_goal: str) -> bool:
    """True if `text` and `private_goal` share a 5-word sequence (normalised) that is not only stopwords."""
    if not text or not private_goal:
        return False
    goal = _grams(private_goal)
    return bool(goal) and bool(goal & _grams(text))


def keep_items(items: list[str], private_goal: str) -> tuple[list[str], int]:
    """Items that share no 5-word sequence with the goal, and how many were dropped."""
    kept = [x for x in items if not shares_goal(x, private_goal)]
    return kept, len(items) - len(kept)


def language(texts: list[str]) -> str:
    """The texts' language: es when they hold more Spanish-only than English-only stopwords, else en."""
    words = normalize(" ".join(t for t in texts if t)).split()
    es = sum(1 for w in words if w in ES_ONLY)
    en = sum(1 for w in words if w in EN_ONLY)
    return "es" if es > en else "en"


def neutral_summary(name: str, headline: str, wants: list[str], offers: list[str], private_goal: str,
                    lang: str | None = None) -> str:
    """A plain summary from public fields that do not share the goal's wording. Labels in `lang` ("es" or "en"),
    detected from headline, wants and offers when not given."""
    looking, offering = LABELS.get(lang or language([headline, *wants, *offers]), LABELS["en"])
    parts = []
    who = ", ".join(x.strip() for x in (name, headline) if x and x.strip())
    if who and not shares_goal(who, private_goal):
        parts.append(who.rstrip(".") + ".")
    if wants:
        parts.append(looking + "; ".join(wants[:3]).rstrip(".") + ".")
    if offers:
        parts.append(offering + "; ".join(offers[:3]).rstrip(".") + ".")
    out = " ".join(parts)
    return "" if shares_goal(out, private_goal) else out


def clean_summary(summary: str, private_goal: str) -> tuple[str, int]:
    """Summary without the sentences that share the goal's wording, and how many were removed."""
    if not shares_goal(summary, private_goal):
        return summary, 0
    sentences = [s for s in _SENTENCE.split(summary.strip()) if s]
    kept = [s for s in sentences if not shares_goal(s, private_goal)]
    out = " ".join(kept)
    if shares_goal(out, private_goal):     # a gram formed across a sentence boundary
        return "", len(sentences)
    return out, len(sentences) - len(kept)


def drop_boundary_grams(fields: dict, private_goal: str, only: tuple[str, ...] | None = None) -> tuple[dict, int]:
    """Fields (summary, style, wants, offers, ask) with no goal 5-gram across a field boundary, and how many items
    were dropped. The fields are joined in conversation._public_text's order (summary, style, wants, offers, ask)
    with single spaces; while a goal gram spans two or more fields, the last field it touches is dropped (an item
    of a list, or style blanked). Summary is first, so it is never the one dropped. With `only`, just the grams
    ending in those fields count, and only their items are dropped."""
    goal = _grams(private_goal)
    out = {k: (list(v) if isinstance(v, list) else v) for k, v in fields.items()}
    if not goal:
        return out, 0
    dropped = 0
    while True:
        segments = [("summary", None), ("style", None)]
        segments += [(k, i) for k in ("wants", "offers", "ask") for i in range(len(out.get(k) or []))]
        words: list[str] = []
        owner: list[int] = []
        for n, (k, i) in enumerate(segments):
            text = out.get(k) if i is None else out[k][i]
            w = normalize(str(text or "")).split()
            words += w
            owner += [n] * len(w)
        hit = None
        for j in range(len(words) - N + 1):
            last = owner[j + N - 1]
            if owner[j] != last and (only is None or segments[last][0] in only) and tuple(words[j:j + N]) in goal:
                hit = last
                break
        if hit is None:
            return out, dropped
        k, i = segments[hit]
        if i is None:
            out[k] = ""
        else:
            out[k] = out[k][:i] + out[k][i + 1:]
        dropped += 1


def guard_card(card, name: str = "", headline: str = ""):
    """The card with goal wording removed from wants, offers, summary, style and (if the field exists) ask, per item
    and across field boundaries."""
    goal = card.private_goal or ""
    if not _grams(goal):
        return card
    has_ask = "ask" in type(card).model_fields
    wants, d_wants = keep_items(list(card.wants), goal)
    offers, d_offers = keep_items(list(card.offers), goal)
    summary, d_summary = clean_summary(card.summary, goal)
    style = "" if shares_goal(card.style, goal) else card.style
    ask, d_ask = keep_items(list(card.ask or []), goal) if has_ask else ([], 0)
    fields, d_boundary = drop_boundary_grams(
        {"summary": summary, "style": style, "wants": wants, "offers": offers, "ask": ask}, goal)
    fallback = False
    if not fields["summary"].strip():
        lang = language([headline, fields["style"], *fields["wants"], *fields["offers"]])
        fields["summary"] = neutral_summary(name, headline, fields["wants"], fields["offers"], goal, lang)
        fields, more = drop_boundary_grams(fields, goal)
        d_boundary += more
        fallback = True
    if not has_ask:
        fields.pop("ask")
    if d_wants or d_offers or d_summary or d_ask or d_boundary or fields["style"] != card.style:
        log.info("card_guard dropped wants=%d offers=%d summary_sentences=%d ask=%d style=%d boundary=%d "
                 "summary_fallback=%s", d_wants, d_offers, d_summary, d_ask, int(fields["style"] != card.style),
                 d_boundary, fallback)
    return card.model_copy(update=fields)


@lru_cache(maxsize=1)
def _vault_get():
    """Part 3's vault read function, imported once. None if the module cannot be imported."""
    try:
        from app.matching.vault import get
    except Exception as exc:   # noqa: BLE001 - any import failure means "no vault"
        log.warning("vault unavailable (%s)", type(exc).__name__)
        return None
    return get


# Phrases (normalised) that say the card's own private goal (or one of its wants) is a job or employer change. Then
# goal-category vault ask items (target companies, say) would show the search to the other agent, as a job_change
# secret would. Multi-word phrases only (no "salto" or "move" alone), matched as whole words. Recruiters skip this
# check (vault_ask): "entrevistas", "ofertas de empleo" and "new job" are their daily work, not a search.
JOB_CHANGE_PHRASES = tuple(normalize(p) for p in (
    "cambiar de trabajo", "cambiar de empleo", "cambiar de empresa", "cambiar de sector", "cambio de trabajo",
    "cambio de empleo", "cambio de empresa", "cambio de sector", "cambiarme de empresa", "cambiarme de trabajo",
    "nuevo trabajo", "nuevo empleo", "otro trabajo", "otro empleo", "otra empresa", "entrevista", "entrevistas",
    "buscar trabajo", "buscar empleo", "busco trabajo", "busco empleo", "busqueda de trabajo", "busqueda de empleo",
    "dejar mi empresa", "dejar mi empleo", "dejar mi trabajo", "salir de mi empresa", "ofertas de trabajo",
    "ofertas de empleo", "saltar a", "dar el salto", "moverme a",
    "job change", "change jobs", "changing jobs", "switch jobs", "switching jobs", "new job", "next job",
    "new employer", "job search", "job hunt", "job hunting", "looking for a job", "find a job", "interview",
    "interviews", "leave my employer", "leave my company", "leave my job", "open to offers", "another company",
    "move to another company", "switch companies", "change companies",
))


def points_to_job_change(text: str) -> bool:
    """True if the normalised text holds one of JOB_CHANGE_PHRASES as whole words."""
    text = f" {normalize(text or '')} "
    return text.strip() != "" and any(f" {p} " in text for p in JOB_CHANGE_PHRASES)


def _hints_at_secret(item, secrets: list, job_goal: bool = False) -> bool:
    """True if a vault ask item could reveal one of the entry's secrets: it is not of the `ask` tier, it shares a
    secret's category, it is a goal while the entry hides a goal (a job change, say: target companies would show the
    search) or while the card's own private goal is a job change (`job_goal`), or its text carries a secret's
    marker."""
    category = getattr(item, "category", None)
    if getattr(item, "tier", "ask") not in (None, "ask") or (job_goal and category == "goal"):
        return True
    if not secrets:
        return False
    secret_categories = {getattr(s, "category", None) for s in secrets}
    hides_goal = any(getattr(s, "id", "") == "job_change" or getattr(s, "category", None) == "goal" for s in secrets)
    text = f" {normalize(str(getattr(item, 'text', '') or ''))} "
    markers = [normalize(m) for s in secrets for m in (getattr(s, "markers", None) or []) if isinstance(m, str)]
    return (category in secret_categories or (hides_goal and category == "goal")
            or any(m and f" {m} " in text for m in markers))


def vault_ask(person_id: str, private_goal: str = "", wants: list[str] | tuple[str, ...] = ()) -> list[str]:
    """Text of the vault entry's ask items that cannot hint at a secret of the entry, nor at a job change named in
    the card's own `private_goal` or `wants` (then goal items go; neither is ever logged; not checked when the entry
    `is_recruiter`), or [] when the vault, the entry or the read fails."""
    get = _vault_get()
    if get is None:
        return []
    try:
        entry = get(person_id)
        if entry is None:
            return []
        secrets = list(getattr(entry, "secrets", None) or [])
        items = list(entry.ask or [])
        # A recruiter's goal and wants talk about interviews and job offers as their work: no phrase check. A
        # job_change secret still drops goal items (_hints_at_secret).
        job_goal = not getattr(entry, "is_recruiter", False) and (
            points_to_job_change(private_goal) or any(points_to_job_change(str(w)) for w in wants or ()))
        kept = [i for i in items if not _hints_at_secret(i, secrets, job_goal)]
        texts = [getattr(i, "text", None) for i in kept]
    except Exception as exc:   # noqa: BLE001 - the conversation must not fail because of the vault
        log.warning("vault read failed (%s)", type(exc).__name__)
        return []
    if len(kept) < len(items):
        log.info("vault_ask dropped %d of %d items that could hint at a secret", len(items) - len(kept), len(items))
    return [t for t in texts if isinstance(t, str)]


def with_vault_ask(card):
    """A copy of the card for the conversation. When the card has the `ask` field and it is empty, it is filled from
    vault_ask (minus goal items when the card's private goal or a want is a job change; cleaned as in ask.clean_items, minus
    items with the goal's wording or that form a goal 5-gram with the public fields). The card passed in is never
    changed."""
    from app.agents.ask import clean_items

    if "ask" not in type(card).model_fields or card.ask:
        return card.model_copy()
    goal = card.private_goal or ""
    ask, _ = keep_items(clean_items(vault_ask(card.person_id, goal, list(card.wants or [])), goal), goal)
    if not ask:
        return card.model_copy()
    fields = {"summary": card.summary or "", "style": card.style or "", "wants": list(card.wants or []),
              "offers": list(card.offers or []), "ask": ask}
    fields, _ = drop_boundary_grams(fields, goal, only=("ask",))
    # Only the ask tier comes from the vault: the other fields stay as stored.
    return card.model_copy(update={"ask": fields["ask"]})
