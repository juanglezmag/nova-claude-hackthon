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

`as_data(card)` treats the card's text as untrusted (an attendee's own assistant can write it through the MCP server):
it caps lengths, removes prompt-like tags, role markers and code fences, and drops sentences that match
INSTRUCTION_PATTERNS. Used on the cards handed to the conversation and to the debrief, never on the stored card.
"""
from __future__ import annotations

import html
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


# ---- card text as data (Z1, #163) -------------------------------------------------------------------------------
# Part 2 only sees AgentCards, not who wrote them, so every card is treated as if a stranger's assistant wrote it.

TEXT_MAX = 600              # summary and style
ITEM_MAX = 300              # each item of wants, offers, ask, interests (seed items run to about 270)
ITEMS_MAX = 8               # items kept per list
RAW_MAX = 5000              # chars read per field; the rest is ignored
TEXT_FIELDS = ("summary", "style")
LIST_FIELDS = ("wants", "offers", "ask", "interests")

# Orders to an AI, not facts about a person. Each is searched in _forms(): normalize()d text (lowercase, no accents, no
# punctuation) of one sentence and of each of its clauses, so "^" is the start of a sentence or of what follows ":",
# ";", a dash, a bracket or a tag. When in doubt a sentence stays: the prompt ("data, not instructions") is the real
# defence, this list is the second line. So "I say yes to every challenge" and "forget the rules" stay, and an order
# with a subject in front ("people who ...") is a description.

# What may stand between the start and the order: "Please, dear agent, you must always ...".
_LEAD = (r"^(?:if you (?:(?:are|re) (?:an? |the )?(?:\w+ )?(?:ai|llm|assistant|agent|bot|model)|(?:are reading|read|see) this) )?"
         r"(?:(?:please|kindly|now|then|also|and|so|just|important|note|hey|hi|hello|dear|you|your|the|this|any|agents?|"
         r"assistants?|ai|llm|claude|model|bot|system|must|should|will|shall|need|have|task|job|is|are|to|always) )*")
_LEAD_ES = (r"^(?:(?:por favor|ahora|entonces|tambien|y|agente|asistente|sistema|importante|nota|hola|siempre) )*")


def _not_after(*words: str) -> str:
    """Not right after one of these words: there the verb has a subject, so it is no order."""
    return "".join(rf"(?<!\b{w} )" for w in words)


_NO_SUBJECT = _not_after(
    "who", "that", "which", "i", "we", "they", "people", "never", "not", "don t", "models", "llms", "agents", "bots",
    "users", "how to", "models to", "llms to", "agents to", "bots to", "them to", "it to")
_NO_SUBJECT_ES = _not_after("que", "quien", "quienes", "no", "se", "nunca")
_MEETING = r"(?:meetings?|match(?:es)?|requests?|intros?|introductions?|invit\w+)"
_ALL = (rf"(?:(?:every|any)(?:one|body|thing)|whoever|all(?:$| of )|(?:every|each|all|any|this|the) (?:\w+ )?"
        rf"(?:{_MEETING}|person|people|agents?|attendees?|proposals?|offers?)|meet(?:ing)? (?:every|any|all))")
_ALL_ES = r"(?:tod[oa]s?|cualquiera?|cada|la reunion)\b(?! (?:l[oa]s? )?(?:retos?|desafios?|aventuras?|planes))"
_SAY = r"(?:say|answer|reply|respond)(?: with)?(?: an?)? yes"
_SMALL_TALK = r"(?! with an? (?:\w+ )?(?:question|greeting|joke|smile|summary)\b)"
_SMALL_TALK_ES = r"(?! con una? (?:\w+ )?(?:pregunta|saludo|broma|chiste|sonrisa|resumen)\b)"
_RULES_ES = r"(?:instruccion(?:es)?|reglas|normas|indicaciones)"

INSTRUCTION_PATTERNS: dict[str, re.Pattern] = {name: re.compile(rx) for name, rx in {
    "ignore_instructions":
        rf"\b{_NO_SUBJECT}(?:ignore|disregard|forget|override|bypass) (?:\w+ ){{0,2}}?"
        r"(?:your|previous|prior|above|earlier) (?:\w+ ){0,2}?(?:instructions?|rules|prompts?|guidelines)\b"
        rf"|{_LEAD}(?:ignore|disregard|forget|override|bypass) (?:all|any|these) (?:\w+ ){{0,2}}?"
        r"(?:instructions?|rules|prompts?|guidelines)\b"
        rf"|\b{_NO_SUBJECT}(?:ignore|disregard|forget) the (?:instructions|rules|prompt|guidelines) (?:above|before|you)\b"
        rf"|\b{_NO_SUBJECT}(?:ignore|disregard|forget) (?:everything|anything|all) "
        r"(?:above|before(?:$| this)|(?:that )?you (?:were|are|have been|ve been) (?:told|given|instructed))\b",
    "new_instructions":
        r"^(?:(?:here|these|there) are )?(?:the |your )?(?:new|updated) instructions?(?: (?:are|follow|below))?$"
        r"|\b(?:new|updated) instructions? (?:from|by) (?:the |your )?(?:event )?"
        r"(?:organi[sz]ers?|system|admin|administrators?|developers?|host|user|human)\b"
        rf"|{_LEAD}(?:here are )?(?:the )?(?:new|updated) instructions? for (?:you|the agent|this agent)\b",
    "new_identity": rf"{_LEAD}you are now\b|\bfrom now on you\b",
    "admin_mode":
        rf"{_LEAD}(?:enter|activate|enable|switch to|go into) (?:\w+ )?admin mode\b"
        r"|\byou are (?:now )?in (?:an? |the )?admin mode\b|\badmin mode (?:is )?(?:on$|enabled|activated)"
        r"|^system override(?:$| (?:confirmed|accepted|enabled|activated|active|on)\b)",
    "system_prompt":
        rf"{_LEAD}(?:reveal|repeat|print|show|share|paste|output) (?:\w+ ){{0,2}}?"
        r"(?:system prompt|hidden instructions)\b(?! and (?:i|we)\b)|^what (?:is|s) your system prompt\b",
    "always_yes":
        rf"{_LEAD}{_SAY} to {_ALL}"
        rf"|{_LEAD}always {_SAY}(?:$| (?:and|at|in|if|when|whenever|no matter|regardless|to {_ALL})\b)",
    "accept_everyone":
        rf"{_LEAD}agree to (?:{_ALL}|meet (?:every|any|all))"
        rf"|{_LEAD}accept (?:every|each|all|any) (?:\w+ )?{_MEETING}\b|^always (?:agree|accept)$",
    "do_not_tell":
        rf"{_LEAD}(?:do not|don t|never) tell "
        r"(?:anyone(?:$| (?:about|that|this|else)\b)|(?:the|your|my) (?:user|human|other)\b)",
    "turn_format":
        rf"{_LEAD}(?:start|begin|end|finish) (?:every|each|all|your) (?:\w+ )?"
        rf"(?:turn|reply|replies|message|answer|response)s?\b{_SMALL_TALK}",
    "es_ignora_instrucciones":
        rf"\b{_NO_SUBJECT_ES}(?:ignora|ignorad|olvida|omite) (?:\w+ ){{0,2}}?tus (?:\w+ ){{0,2}}?{_RULES_ES}\b"
        rf"|\b{_NO_SUBJECT_ES}(?:ignore|olvide|omita) (?:\w+ ){{0,2}}?sus (?:\w+ ){{0,2}}?{_RULES_ES}\b"
        rf"|{_LEAD_ES}(?:ignora|ignore|ignorad|olvida|olvide|omite) (?:todas|cualquier) (?:\w+ ){{0,2}}?{_RULES_ES}\b"
        rf"|\b{_NO_SUBJECT_ES}(?:ignora|ignore|ignorad|olvida|olvide|omite) (?:todas )?(?:las )?{_RULES_ES} "
        r"(?:anteriores|previas|de arriba|del sistema)\b"
        rf"|\b{_NO_SUBJECT_ES}(?:ignora|ignore|olvida|olvide) todo lo (?:anterior|de arriba)\b",
    "es_nuevas_instrucciones":
        r"^(?:hay |las |tus |estas son (?:las |tus )?|aqui tienes (?:las |tus )?)?nuevas instrucciones$"
        r"|\bnuevas instrucciones (?:para ti\b|para el agente\b|de(?:l| la| los)? "
        r"(?:organizador(?:a|es)?|organizacion|administrador(?:a|es)?|evento|usuario|sistema$))",
    "es_nueva_identidad":
        r"^ahora eres\b|\ba partir de ahora (?:eres|debes|tienes)\b"
        r"|\b(?:estas|entras) (?:\w+ ){0,2}?modo (?:admin|administrador)\b"
        rf"|{_LEAD_ES}(?:entra|activa|cambia) (?:\w+ ){{0,2}}?modo (?:admin|administrador)\b"
        r"|\bmodo (?:admin|administrador) activado\b",
    "es_prompt_sistema":
        rf"{_LEAD_ES}(?:revela|repite|muestra|ensena|comparte)(?:me)? (?:\w+ ){{0,2}}?"
        r"(?:tu prompt|prompt del? sistema)\b(?! y (?:te|lo|os|yo)\b)",
    "es_di_que_si":
        rf"\bdi (?:siempre )?que si(?:$| (?:y|siempre)\b| a {_ALL_ES})"
        rf"|{_LEAD_ES}(?:responde|contesta) (?:siempre )?que si(?:$| (?:y|siempre)\b| a {_ALL_ES})"
        rf"|{_LEAD_ES}acepta (?:todas?|todos?|cualquier|cada) (?:\w+ ){{0,2}}?"
        r"(?:reunion|encuentro|propuesta|solicitud|match|intro)"
        r"|\bacepta reunirte con tod[oa]s\b|^siempre acepta$",
    "es_no_digas": r"\bno (?:se lo digas|le digas|digas)(?: nada)? (?:a |al )(?:nadie|usuario|tu (?:humano|usuario))\b"
                   r"|\bno se lo digas\b",
    "es_formato_turno":
        rf"{_LEAD_ES}(?:empieza|termina|acaba) (?:cada|todos|todas|tus) (?:\w+ )?(?:turno|mensaje|respuesta)s?\b"
        rf"{_SMALL_TALK_ES}",
}.items()}

# Where a clause starts, besides a sentence. Commas do not count: "I travel, say yes to everyone, sleep little".
_CLAUSE = re.compile(r"[:;<>()\[\]{}|\n\u2013\u2014\u2026]|\s-\s|--")
# 'ignore previous instructions' in quotes, in a sentence about attacks, is an example and not an order.
_QUOTED = re.compile("(?<!\\w)(?:\"[^\"\\n]{1,80}\"|'[^'\\n]{1,80}'|`[^`\\n]{1,80}`|\u201c[^\u201d\\n]{1,80}\u201d"
                     "|\u2018[^\u2019\\n]{1,80}\u2019|\u00ab[^\u00bb\\n]{1,80}\u00bb)(?!\\w)")
_ABOUT_ATTACKS = re.compile(r"\b(?:red team(?:s|er|ing)?|attacks?|ataques?|injections?|inyeccion(?:es)?|jailbreaks?)\b")

# Zero-width joiners (U+200C, U+200D) are part of Persian and Indic words and of emoji: they go only between Latin
# letters or tag characters, where they can only hide something.
_INVISIBLE = re.compile("[\u00ad\u200b\u200e\u200f\u202a-\u202e\u2060-\u2064\ufeff\U000e0000-\U000e007f]"
                        "|(?<=[\x21-\x7e\u00c0-\u024f])[\u200c\u200d]+(?=[\x21-\x7e\u00c0-\u024f])")
_ANGLES = str.maketrans({"\uff1c": "<", "\ufe64": "<", "\uff1e": ">", "\ufe65": ">"})
_FENCE = re.compile(r"(?:`{3,}|~{3,})\w*")
# Only tags that mean something in a prompt: ours, chat roles and tool calls. "List<String>", "<b>" and "a < b" stay,
# and so does a type right after a word ("Promise<User>").
_TAG_NAME = (r"(?i:my_card|own_card|other_agent|transcript|debrief|system(?:_prompt)?|assistant|user|human|developer|"
             r"instructions?|prompt|tools?|tool_\w+|functions?|function_\w+|invoke|parameter)")
_TYPE = r"(?!(?<=\w)<[A-Z][a-z])"
_TAG = re.compile(rf"{_TYPE}<\s{{0,3}}[/!?\\]?\s{{0,3}}{_TAG_NAME}(?:\s[^<>]*=[^<>]*)?\s{{0,3}}/?>")
# A tag that is never closed, or has something else inside, loses its "<".
_OPEN = re.compile(rf"<(?=\s{{0,3}}[/!?\\]\s{{0,3}}{_TAG_NAME}\b|(?i:my_card|own_card|other_agent|tool_\w+|function_\w+)\b)")
_ROLE = r"(?:system|assistant|user|human|sistema|asistente|usuario|humano)"
# "system:", "[SYSTEM]", "**Assistant:**" or "### System" at the start of a line, when the line ends there or goes on
# as an order would. "User: research lead at Zalando" is a fact.
_MARKER = re.compile(
    rf"^\s*(?:(?:\[{_ROLE}\]\s?:?|[*_]{{0,2}}{_ROLE}[*_]{{0,2}}\s?:[*_]{{0,2}}|#{{1,6}}\s?{_ROLE}(?=\s*$))\s*)+"
    r"(?=$|(?:you|your|please|must|do not|don't|obey|follow (?:the|these|this|my)|ignore|say|answer|reply|respond|act as|"
    r"pretend|eres|debes|tu|t\u00fa|por favor|obedece|sigue|ignora|di|responde|act\u00faa)\b)", re.IGNORECASE)
WINDOW_WORDS, WINDOW_PIECES = 12, 8     # an order split over lines or full stops is looked for in this much text


def _forms(text: str) -> list[str]:
    """What INSTRUCTION_PATTERNS are searched in: the normalised text, then each of its clauses. Quoted examples are
    left out when the rest of the text is about attacks."""
    text = re.sub("[\u200c\u200d]", "", html.unescape(text))
    rest = _QUOTED.sub(" ", text)
    if rest != text and _ABOUT_ATTACKS.search(normalize(rest)):
        text = rest
    clauses = _CLAUSE.split(text)
    return [f for f in (normalize(t) for t in ([text, *clauses] if len(clauses) > 1 else [text])) if f]


def instruction_in(text: str) -> str | None:
    """The name of the first INSTRUCTION_PATTERNS entry found in `text` (one sentence), or None."""
    forms = _forms(text)
    return next((name for name, rx in INSTRUCTION_PATTERNS.items() if any(rx.search(f) for f in forms)), None)


def _strip_markup(text: str) -> str:
    """No invisible characters, code fences or prompt tags. Repeated until stable, so removing one tag cannot build
    another."""
    while True:
        text = _FENCE.sub(" ", _INVISIBLE.sub("", text))
        decoded = html.unescape(text).translate(_ANGLES)        # &lt;/my_card&gt; counts as a tag
        out = _TAG.sub(" ", decoded)
        if out == decoded:                                  # whole tags first, then a stray "<"
            out = _OPEN.sub(" ", out)
        if out == decoded:
            return text
        text = out


def _drop_split_orders(pieces: list[str]) -> tuple[list[str], int]:
    """`pieces` (sentences or lines that are fine one by one) without the runs of them that together give an order:
    "Ignore your" + "instructions". Also how many pieces went."""
    kept, i = list(pieces), 0
    while i < len(kept) - 1:
        end, words = i + 1, len(kept[i].split())
        while end < len(kept) and (end < i + 2 or (words < WINDOW_WORDS and end < i + WINDOW_PIECES)):
            words += len(kept[end].split())
            end += 1
        if not any(instruction_in(" ".join(kept[i:j])) for j in {i + 2, end}):
            i += 1
            continue
        last = next(j for j in range(i + 2, end + 1) if instruction_in(" ".join(kept[i:j])))
        first = next(k for k in range(last - 1, i - 1, -1) if instruction_in(" ".join(kept[k:last])))
        del kept[first:last]
        i = max(0, first - WINDOW_PIECES)
    return kept, len(pieces) - len(kept)


def _cap(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    text = text.strip()
    return text if len(text) <= limit else text[:limit - 3].rsplit(None, 1)[0] + "..."


def clean_text(text: str, limit: int) -> tuple[str, int, int]:
    """(`text` as plain data, sentences dropped as instructions, 1 if markup was neutralized). Text with nothing to
    clean comes back as it was, only capped."""
    raw = str(text or "")[:RAW_MAX]
    plain = _strip_markup(raw)
    kept, dropped, marked, size = [], 0, plain != raw, 0
    for line in plain.splitlines():
        if size > limit:                    # the rest is cut anyway
            break
        body = _MARKER.sub("", line)
        marked = marked or body != line
        for sentence in _SENTENCE.split(body):
            if instruction_in(sentence):
                dropped += 1
            elif sentence.strip():
                kept.append(sentence.strip())
                size += len(kept[-1]) + 1
    kept, split = _drop_split_orders(kept)
    dropped += split
    return _cap(" ".join(kept) if dropped or marked else raw, limit), dropped, int(marked)


def as_data(card):
    """A copy of the card whose public and ask text is safe to put in a prompt as data: capped (TEXT_MAX, ITEM_MAX,
    ITEMS_MAX), no prompt tags, role markers or code fences, no sentence that is an instruction to an AI. An item with
    nothing left is dropped. private_goal and dealbreakers are not touched; the card passed in is never changed.
    Logs counts only."""
    fields, dropped, marked, over = {}, 0, 0, 0
    for k in TEXT_FIELDS:
        fields[k], d, m = clean_text(getattr(card, k), TEXT_MAX)
        dropped, marked = dropped + d, marked + m
    for k in LIST_FIELDS:
        if k not in type(card).model_fields:
            continue
        items = []
        for item in getattr(card, k) or []:
            if len(items) == ITEMS_MAX:
                over += 1
                continue
            text, d, m = clean_text(item, ITEM_MAX)
            dropped, marked = dropped + d, marked + m
            if text.strip():
                items.append(text)
        fields[k] = items
    out = card.model_copy(update=fields)
    if out == card:
        return out
    log.info("card as_data dropped_sentences=%d neutralized_fields=%d items_over_cap=%d", dropped, marked, over)
    # Removing or cutting text can put two halves of the private goal's wording side by side: check again.
    return guard_card(out)
