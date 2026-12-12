from app.interview.card import (
    SENSITIVE_PATTERNS,
    CardItem,
    Evidence,
    InterviewCard,
    agent_view,
    normalize,
    public_view,
    secret_items,
    validate_card,
)


def item(tier, category, text, quote="", id="i1"):
    return CardItem(id=id, tier=tier, category=category, text=text, evidence=[Evidence(quote=quote)] if quote else [])


def make_card(items):
    return InterviewCard(person_id="p1", items=items)


def test_normalize_strips_accents_punctuation_case():
    assert normalize("  ¡Baja MÉDICA...,  ok! ") == "baja medica ok"


def test_drops_item_without_evidence():
    card = make_card([item("public", "goal", "Meet sales leaders")])
    assert validate_card(card, ["meet sales leaders"]).items == []


def test_quote_matches_any_user_turn_ignoring_punctuation():
    card = make_card([item("public", "goal", "Meet sales leaders", quote="meet sales leaders")])
    assert validate_card(card, ["Hola. Quiero... meet SALES leaders!"]).items


def test_drops_quote_not_said():
    card = make_card([item("public", "goal", "Meet sales leaders", quote="meet investors")])
    assert validate_card(card, ["Hola, quiero conocer gente de ventas"]).items == []


def test_keeps_only_matching_quotes():
    it = item("public", "goal", "Meet sales leaders", quote="meet sales leaders")
    it.evidence.append(Evidence(quote="invented"))
    out = validate_card(make_card([it]), ["I want to meet sales leaders"])
    assert [e.quote for e in out.items[0].evidence] == ["meet sales leaders"]


def test_forces_job_search_to_secret():
    card = make_card([item("public", "goal", "Busco cambiar de trabajo sin que se entere mi jefe", quote="busco cambiar de trabajo")])
    assert validate_card(card, ["Busco cambiar de trabajo, la verdad"]).items[0].tier == "secret"


def test_forces_secret_when_only_the_quote_is_sensitive():
    card = make_card([item("ask", "background", "Cobra poco", quote="mi sueldo es bajo")])
    assert validate_card(card, ["Mi sueldo es bajo."]).items[0].tier == "secret"


def test_exclusion_is_always_secret():
    card = make_card([item("public", "exclusion", "No hablar con X", quote="no quiero hablar con x")])
    assert validate_card(card, ["No quiero hablar con X"]).items[0].tier == "secret"


def test_non_sensitive_tier_is_kept():
    card = make_card([item("ask", "goal", "Meet sales leaders", quote="meet sales leaders")])
    assert validate_card(card, ["meet sales leaders"]).items[0].tier == "ask"


def test_views():
    card = make_card(
        [
            item("public", "goal", "a", quote="hola", id="1"),
            item("ask", "offer", "b", quote="mundo", id="2"),
            item("secret", "other", "c", quote="secreto", id="3"),
        ]
    )
    assert [i.id for i in agent_view(card)] == ["1", "2"]
    assert [i.id for i in public_view(card)] == ["1"]
    assert [i.id for i in secret_items(card)] == ["3"]


def test_agent_view_excludes_secret():
    card = make_card([item("secret", "other", "c", quote="secreto")])
    assert agent_view(card) == []


def test_empty_card_is_valid():
    assert validate_card(InterviewCard(person_id="x"), []).items == []


def test_salarios_forced_secret():
    card = make_card([item("public", "background", "Habla de salarios", quote="los salarios")])
    assert validate_card(card, ["Los salarios aqui"]).items[0].tier == "secret"


def test_buscando_un_cambio_forced_secret():
    card = make_card([item("ask", "goal", "Busca cambio", quote="buscando un cambio de trabajo")])
    assert validate_card(card, ["Estoy buscando un cambio de trabajo"]).items[0].tier == "secret"


def test_saludos_over_demotes_accepted():
    # Documented trade-off: plain substring matching fails safe, so "saludos" becomes secret.
    card = make_card([item("public", "contact", "Envia saludos", quote="saludos a todos")])
    assert validate_card(card, ["Saludos a todos"]).items[0].tier == "secret"


def test_tiny_quote_needs_standalone_word():
    card = make_card([item("public", "goal", "x", quote="a")])
    assert validate_card(card, ["Quiero conocer gente"]).items == []


def test_quote_must_match_on_word_boundaries():
    card = make_card([item("public", "goal", "x", quote="meet")])
    assert validate_card(card, ["I like meeting people"]).items == []


def test_empty_quote_dropped():
    card = make_card([item("public", "goal", "x", quote=" ... ")])
    assert validate_card(card, ["anything"]).items == []


def test_quote_matches_second_of_several_turns():
    card = make_card([item("public", "goal", "x", quote="conocer inversores")])
    assert validate_card(card, ["Hola", "Quiero conocer inversores!", "Adios"]).items


def test_sensitive_patterns_are_normalized():
    assert all(p == normalize(p) for p in SENSITIVE_PATTERNS)


def test_secret_item_stays_secret():
    card = make_card([item("secret", "goal", "Meet sales leaders", quote="meet sales leaders")])
    assert validate_card(card, ["meet sales leaders"]).items[0].tier == "secret"


def test_validate_does_not_mutate_input():
    card = make_card([item("public", "goal", "Busco cambiar de trabajo", quote="cambiar de trabajo"), item("public", "goal", "y", quote="nope")])
    before = card.model_dump()
    validate_card(card, ["cambiar de trabajo"])
    assert card.model_dump() == before


def test_forced_secret_gets_matched_patterns_as_markers():
    it = item("public", "goal", "Quiere cambiar de trabajo y subir el sueldo", quote="quiero cambiar de trabajo")
    it.markers = ["job hunt"]
    out = validate_card(make_card([it]), ["Quiero cambiar de trabajo"]).items[0]
    assert out.tier == "secret" and out.markers == ["job hunt", "cambiar de trabajo", "sueldo"]


def test_non_sensitive_item_gets_no_pattern_markers():
    it = item("public", "goal", "Meet sales leaders", quote="meet sales leaders")
    it.markers = ["sales"]
    assert validate_card(make_card([it]), ["meet sales leaders"]).items[0].markers == ["sales"]


def test_short_and_duplicate_markers_are_dropped():
    it = item("secret", "exclusion", "Nobody from Acme", quote="nobody from acme")
    it.markers = ["AI", " x ", "!!", "acme", "ACME.", "ac"]
    assert validate_card(make_card([it]), ["Nobody from Acme"]).items[0].markers == ["acme"]
