from app.interview.card import (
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
            item("public", "goal", "a", quote="a", id="1"),
            item("ask", "offer", "b", quote="b", id="2"),
            item("secret", "other", "c", quote="c", id="3"),
        ]
    )
    assert [i.id for i in agent_view(card)] == ["1", "2"]
    assert [i.id for i in public_view(card)] == ["1"]
    assert [i.id for i in secret_items(card)] == ["3"]


def test_agent_view_excludes_secret():
    card = make_card([item("secret", "other", "c", quote="c")])
    assert agent_view(card) == []


def test_empty_card_is_valid():
    assert validate_card(InterviewCard(person_id="x"), []).items == []


def test_sensitive_pattern_matches_whole_words_only():
    card = make_card([item("public", "background", "Works in healthcare", quote="trabajo en healthcare, saludos")])
    assert validate_card(card, ["Trabajo en healthcare, saludos"]).items[0].tier == "public"
