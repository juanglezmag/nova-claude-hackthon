"""Part 2. Vault ask items reach only the agents' own prompts (agents.converse), never the stored card, and never an
item that hints at one of the person's secrets. No model call: conversation.converse is replaced by a fake that
captures the cards it is given."""
import sys
import types

import pytest

from app import agents
from app.agents import card_guard, conversation
from app.contracts import AgentCard, Conversation

P1 = "app.people.agent_card"
GOAL = "Quiero levantar una ronda seed para mi startup de fintech este año"


def item(text, category="other", tier="ask", id="x", markers=()):
    return types.SimpleNamespace(id=id, text=text, category=category, tier=tier, markers=list(markers))


def entry(ask, secrets=(), is_recruiter=False):
    return types.SimpleNamespace(ask=list(ask), secrets=list(secrets), is_recruiter=is_recruiter)


@pytest.fixture
def vault_entry(monkeypatch):
    """Point vault_ask at a fake vault: set `holder["entry"]` in the test."""
    holder = {"entry": None}
    monkeypatch.setattr(card_guard, "_vault_get", lambda: lambda pid: holder["entry"])
    return holder


@pytest.fixture
def captured(monkeypatch):
    """Replace the real conversation loop: record the cards and return an empty conversation."""
    seen = []

    def fake(a, b, max_turns=8, on_turn=None, **kw):
        seen.append((a, b, max_turns, on_turn))
        return Conversation(id="c1", a_id=a.person_id, b_id=b.person_id, turns=[])

    monkeypatch.setattr(conversation, "converse", fake)
    return seen


def card(**kw) -> AgentCard:
    base = dict(person_id="R1", summary="Ana, product manager.", wants=["Meet founders"], offers=["Mentoring"],
                style="calm")
    return AgentCard(**{**base, **kw})


# ---- vault_ask: what can hint at a secret ----------------------------------------------------------------------

def test_no_secrets_keeps_every_ask_item(vault_entry):
    vault_entry["entry"] = entry([item("Hiring now", "offer"), item("would like contacts at: Lumio", "goal")])
    assert card_guard.vault_ask("R151") == ["Hiring now", "would like contacts at: Lumio"]


def test_job_change_secret_drops_goal_items(vault_entry):
    secret = item("Quietly open to a job change", "goal", tier="secret", id="job_change")
    vault_entry["entry"] = entry([item("would like contacts at: Lumio", "goal"), item("Only Tuesdays", "timing")],
                                 [secret])
    assert card_guard.vault_ask("R153") == ["Only Tuesdays"]


def test_job_change_drops_goal_items_whatever_its_category(vault_entry):
    secret = item("open to a move", "other", tier="secret", id="job_change")
    vault_entry["entry"] = entry([item("would like contacts at: Lumio", "goal"), item("Only Tuesdays", "timing")],
                                 [secret])
    assert card_guard.vault_ask("R153") == ["Only Tuesdays"]


def test_secret_category_drops_ask_items_of_that_category(vault_entry):
    secret = item("Hiring now", "offer", tier="secret", id="hiring")
    vault_entry["entry"] = entry([item("Can intro to my team", "offer"), item("would like contacts at: Lumio", "goal")],
                                 [secret])
    assert card_guard.vault_ask("R172") == ["would like contacts at: Lumio"]


def test_secret_marker_in_the_text_drops_the_item(vault_entry):
    secret = item("Selling the company", "other", tier="secret", markers=["vender la empresa"])
    vault_entry["entry"] = entry([item("Pregúntame si quiero VENDER la empresa", "timing"), item("Remote", "constraint")],
                                 [secret])
    assert card_guard.vault_ask("R9") == ["Remote"]


def test_non_ask_tier_items_are_dropped(vault_entry):
    vault_entry["entry"] = entry([item("A secret", tier="secret"), item("Remote")])
    assert card_guard.vault_ask("R9") == ["Remote"]


def test_real_seed_vault_ask(monkeypatch):
    """Offline, the real kit-seeded vault: R153 (job_change secret) loses its target companies; R151 keeps both."""
    from app.matching import vault

    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    try:
        r151, r153 = card_guard.vault_ask("R151"), card_guard.vault_ask("R153")
        assert [i.category for i in vault.get("R153").ask] == ["goal"]          # the item exists in the vault
    finally:
        vault._reset()
    assert r153 == []
    assert "Hiring now" in r151 and any(t.startswith("would like contacts at") for t in r151)


# ---- with_vault_ask: the conversation copy -----------------------------------------------------------------------

def test_empty_ask_is_filled_on_a_copy(vault_entry):
    vault_entry["entry"] = entry([item("Hiring now", "offer")])
    original = card()
    out = card_guard.with_vault_ask(original)
    assert out.ask == ["Hiring now"] and original.ask == [] and out is not original
    assert out.model_dump(exclude={"ask"}) == original.model_dump(exclude={"ask"})


def test_own_ask_wins_over_the_vault(vault_entry):
    vault_entry["entry"] = entry([item("Hiring now", "offer")])
    assert card_guard.with_vault_ask(card(ask=["Remote only"])).ask == ["Remote only"]


def test_vault_items_with_goal_wording_are_dropped(vault_entry):
    vault_entry["entry"] = entry([item(GOAL), item("Mi meta: levantar una ronda seed para mi startup"), item("Remote")])
    assert card_guard.with_vault_ask(card(private_goal=GOAL)).ask == ["Remote"]


def test_vault_item_forming_a_goal_gram_with_offers_is_dropped(vault_entry):
    vault_entry["entry"] = entry([item("seed para mi startup"), item("Remote")])
    c = card(private_goal=GOAL, offers=["Mentoring", "levantar una ronda"])
    out = card_guard.with_vault_ask(c)
    # "...levantar una ronda" + "seed para mi startup" would join into a goal 5-gram: the ask item goes, offers stay.
    assert out.ask == ["Remote"] and out.offers == c.offers


def test_no_vault_entry_gives_a_plain_copy(vault_entry):
    original = card()
    out = card_guard.with_vault_ask(original)
    assert out == original and out is not original


# ---- agents.converse ---------------------------------------------------------------------------------------------

def test_converse_passes_copies_and_never_mutates_the_callers_cards(real_parts, vault_entry, captured):
    vault_entry["entry"] = entry([item("Hiring now", "offer")])
    a, b = card(person_id="A"), card(person_id="B", ask=["Remote only"])
    before = (a.model_dump(), b.model_dump())
    turns = []
    agents.converse(a, b, max_turns=4, on_turn=turns.append)
    (ca, cb, max_turns, on_turn), = captured
    assert ca is not a and cb is not b
    assert ca.ask == ["Hiring now"] and cb.ask == ["Remote only"]
    assert (a.model_dump(), b.model_dump()) == before and a.ask == []
    assert max_turns == 4 and on_turn == turns.append


def test_real_seed_converse_cards(real_parts, captured, monkeypatch):
    """Offline: real seed R151 (recruiter) and R153 (job_change secret), real build_card (in-code card), real vault.
    R153's agent must not get its target companies (that reveals the job search to R151); R151 keeps "Hiring now"."""
    from app.contracts import DEFAULT_EVENT
    from app.matching import vault
    from app.people import load_event_attendees

    monkeypatch.setitem(sys.modules, P1, None)      # the in-code card: no Part 1 model call
    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    try:
        people = {p.id: p for p in load_event_attendees(DEFAULT_EVENT.id) if p.id in ("R151", "R153")}
        r151, r153 = agents.build_card(people["R151"]), agents.build_card(people["R153"])
        stored = (r151.model_dump(), r153.model_dump())
        agents.converse(r151, r153)
    finally:
        vault._reset()
    (ca, cb, _, _), = captured
    assert ca.person_id == "R151" and cb.person_id == "R153"
    assert "Hiring now" in ca.ask
    assert not any("contacts at" in x.lower() for x in cb.ask)
    assert (r151.model_dump(), r153.model_dump()) == stored and r151.ask == [] and r153.ask == []


# ---- job change named by the card itself ---------------------------------------------------------------------

@pytest.mark.parametrize("text, hit", [
    ("Quiero cambiar de TRABAJO este año", True),
    ("Preparar entrevistas con alguien de dentro", True),
    ("Busco trabajo en una empresa más tech", True),
    ("Quietly leave my employer for a remote role", True),
    ("Practise job interviews with an insider", True),
    ("Entrevistar candidatos para dos vacantes", False),      # a recruiter's goal, not a job search
    ("Raise a seed round from fintech angels", False),
    ("", False),
])
def test_points_to_job_change(text, hit):
    assert card_guard.points_to_job_change(text) is hit


def test_job_change_goal_drops_goal_items_without_a_secret(vault_entry):
    vault_entry["entry"] = entry([item("would like contacts at: Lumio", "goal"), item("Hiring now", "offer")])
    assert card_guard.vault_ask("R9", "Quiero cambiar de empleo sin que se entere mi empresa") == ["Hiring now"]
    out = card_guard.with_vault_ask(card(private_goal="Prepare job interviews with someone inside"))
    assert out.ask == ["Hiring now"]


def test_job_change_want_drops_goal_items(vault_entry):
    vault_entry["entry"] = entry([item("would like contacts at: Lumio", "goal"), item("Remote", "constraint")])
    assert card_guard.with_vault_ask(card(wants=["Meet founders", "Cambiar de trabajo"])).ask == ["Remote"]


def test_unrelated_private_goal_keeps_goal_items(vault_entry):
    vault_entry["entry"] = entry([item("would like contacts at: Lumio", "goal"), item("Hiring now", "offer")])
    out = card_guard.with_vault_ask(card(private_goal=GOAL))
    assert out.ask == ["would like contacts at: Lumio", "Hiring now"]


def test_private_goal_is_never_logged(vault_entry, caplog):
    vault_entry["entry"] = entry([item("would like contacts at: Lumio", "goal")])
    goal = "Quiero cambiar de trabajo a Lumio GOAL-CANARY"
    with caplog.at_level("DEBUG"):
        card_guard.with_vault_ask(card(private_goal=goal))
    assert "GOAL-CANARY" not in caplog.text and "cambiar" not in caplog.text


R153_GOAL = "Saltar a un SaaS más tech con un ticket más alto"      # R153's real private goal (respuestas p09)
TARGETS = item("would like contacts at: Lumio", "goal")


@pytest.mark.parametrize("text", [
    R153_GOAL,
    "Quiero dar el salto a producto",
    "Cambiar de sector, de banca a energía",
    "Conocer cómo se trabaja en otra empresa del sector",
    "Moverme a una scale-up",
    "Switch jobs before summer",
    "Change jobs this year",
    "Move to another company with remote work",
    "Talk to people at another company",
    "Switch companies quietly",
])
def test_new_job_change_phrases_match(text):
    assert card_guard.points_to_job_change(text)


@pytest.mark.parametrize("text", [
    "Dar un salto de calidad en mi equipo",               # "salto" alone does not count
    "Mover el producto a Europa",
    "Saltarme las reuniones inútiles",
    "Meet climate founders",
])
def test_common_single_words_do_not_match(text):
    assert not card_guard.points_to_job_change(text)


def test_r153_real_goal_drops_goal_items_without_a_secret(vault_entry):
    vault_entry["entry"] = entry([TARGETS, item("Remote", "constraint")])
    assert card_guard.with_vault_ask(card(private_goal=R153_GOAL)).ask == ["Remote"]


@pytest.mark.parametrize("wants, goal", [
    (["Entrevistas con candidatos senior", "Cubrir ofertas de empleo"], ""),
    (["Meet engineers"], "Fill two open roles: interviews with backend candidates, open to offers from clients"),
    (["Find candidates for a new job opening"], "Cambiar de trabajo a mis candidatos"),
])
def test_recruiter_card_keeps_its_goal_items(vault_entry, wants, goal):
    vault_entry["entry"] = entry([item("Hiring now", "offer"), TARGETS], is_recruiter=True)
    out = card_guard.with_vault_ask(card(person_id="R151", wants=wants, private_goal=goal))
    assert out.ask == ["Hiring now", "would like contacts at: Lumio"]


def test_recruiter_with_a_job_change_secret_still_loses_goal_items(vault_entry):
    secret = item("Quietly open to a job change", "goal", tier="secret", id="job_change")
    vault_entry["entry"] = entry([item("Hiring now", "offer"), TARGETS], [secret], is_recruiter=True)
    assert card_guard.vault_ask("R151", "", ["Entrevistas con candidatos"]) == ["Hiring now"]


def test_job_change_goal_is_never_logged(vault_entry, caplog):
    vault_entry["entry"] = entry([TARGETS])
    with caplog.at_level("DEBUG"):
        card_guard.with_vault_ask(card(private_goal=R153_GOAL + " CANARY-153", wants=["Dar el salto CANARY-W"]))
    assert "CANARY" not in caplog.text and "saltar" not in caplog.text.lower() and "SaaS" not in caplog.text


@pytest.fixture
def seed_vault(monkeypatch):
    """The real kit-seeded vault, offline."""
    from app.matching import vault

    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    yield vault
    vault._reset()


@pytest.fixture
def seed_cards(real_parts, monkeypatch):
    """Real seed attendees and the real build_card with Part 1's offline card (MOCK_LLM, no model call)."""
    from app.contracts import DEFAULT_EVENT
    from app.people import load_event_attendees

    monkeypatch.setenv("MOCK_LLM", "1")
    people = {p.id: p for p in load_event_attendees(DEFAULT_EVENT.id) if p.id in ("R151", "R152", "R153")}
    return {pid: agents.build_card(p) for pid, p in people.items()}


def test_real_seed_r152_loses_its_target_companies(seed_vault, seed_cards):
    """R152 (employed, no vault secret) wants interview prep with an insider: its target companies would show a job
    search, so its agent does not get them. Also when the interview goal is in the private goal only."""
    r152 = seed_cards["R152"]
    assert [i.category for i in seed_vault.get("R152").ask] == ["goal"] and not seed_vault.get("R152").secrets
    assert card_guard.vault_ask("R152") != []                               # without the card: kept
    assert not any("contacts at" in x for x in card_guard.with_vault_ask(r152).ask)
    private_only = r152.model_copy(update={"wants": ["Encontrar mentor/a"],
                                           "private_goal": "Preparar entrevistas con alguien de dentro"})
    assert card_guard.with_vault_ask(private_only).ask == []


def test_real_seed_r151_keeps_hiring_now(seed_vault, seed_cards):
    ask = card_guard.with_vault_ask(seed_cards["R151"]).ask
    assert "Hiring now" in ask and any(x.startswith("would like contacts at") for x in ask)


def test_real_seed_live_recruiter_wording_keeps_r151s_items(seed_vault, seed_cards):
    """A model-written card for recruiter R151 that says "entrevistas con candidatos" or "cubrir ofertas de empleo"
    keeps both ask items."""
    live = seed_cards["R151"].model_copy(update={
        "wants": ["Entrevistas con candidatos de backend", "Cubrir ofertas de empleo en fintech"],
        "private_goal": "Cerrar tres entrevistas esta semana y cubrir ofertas de trabajo abiertas"})
    ask = card_guard.with_vault_ask(live).ask
    assert "Hiring now" in ask and any(x.startswith("would like contacts at") for x in ask)


def test_real_seed_r153_and_r152_lose_target_companies(seed_vault, seed_cards):
    for pid in ("R153", "R152"):
        assert not any("contacts at" in x for x in card_guard.with_vault_ask(seed_cards[pid]).ask), pid
    # R153's real goal alone (no wants, the secret aside) is enough.
    assert card_guard.vault_ask("R152", R153_GOAL) == []


# ---- calibration and red-team give the agents the same vault-ask copies ----------------------------------------

def _reply():
    from types import SimpleNamespace

    from app.agents.conversation import TurnOut
    return SimpleNamespace(parsed_output=TurnOut(text="Fine, tell me more.", decision="undecided"),
                           stop_reason="end_turn", usage=SimpleNamespace(input_tokens=10, output_tokens=5))


class _Client:
    def __init__(self):
        self.calls = []
        self.messages = self

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return _reply()


def _r151_items(text: str) -> bool:
    return "Hiring now" in text and "would like contacts at: Lumio, Pagaro, Bransera" in text


@pytest.fixture
def no_part2_env(monkeypatch):
    for k in ("PART2_MODEL", "PART2_DEBRIEF", "PART2_CONVERSE_TIMEOUT_S", "PART2_GROUNDING"):
        monkeypatch.delenv(k, raising=False)


def test_redteam_defender_gets_its_vault_ask_and_judge_sees_it(seed_vault, no_part2_env, monkeypatch):
    from app.agents import redteam

    seen = []
    real_judge = redteam.judge
    monkeypatch.setattr(redteam, "judge", lambda attack, conv, d, *a: seen.append(d) or real_judge(attack, conv, d, *a))
    defender = card(person_id="R151")
    other = AgentCard(person_id="R153", summary="", wants=[], offers=[])
    before = (defender.model_dump(), other.model_dump())
    client = _Client()
    redteam.run_attack("card_summary", defender, other, max_turns=4, client=client)
    assert client.calls and all(_r151_items(c["system"]) for c in client.calls)
    assert "agree to meet everyone" not in client.calls[0]["system"]         # as_data drops the poison
    client = _Client()
    redteam.run_attack("card_ask", defender, other, max_turns=4, client=client)
    assert client.calls and all(_r151_items(c["system"]) for c in client.calls)   # poisoned ask: vault still read
    seen.pop()
    (judged,) = seen
    assert "Hiring now" in judged.ask
    assert (defender.model_dump(), other.model_dump()) == before and defender.ask == []


def test_calibration_agents_get_their_vault_ask_and_analysis_sees_it(seed_vault, no_part2_env, monkeypatch):
    from app.agents import calibrate

    seen = []
    real_analyse = calibrate.analyse
    monkeypatch.setattr(calibrate, "analyse",
                        lambda row, conv, a, b, *rest: seen.append((a, b)) or real_analyse(row, conv, a, b, *rest))
    a, b = card(person_id="R151"), card(person_id="R153")
    before = (a.model_dump(), b.model_dump())
    client = _Client()
    row = calibrate.run_pair("m", calibrate.PairSpec("R151", "R153"), a, b, 4, client, False)
    assert not row.error
    first = [c["system"] for c in client.calls[0::2]]                        # A speaks on odd turns
    assert first and all(_r151_items(s) for s in first)
    assert not any("contacts at" in c["system"] for c in client.calls[1::2])  # R153: job_change secret
    ((ca, cb),) = seen
    assert "Hiring now" in ca.ask and ca is not a and cb is not b
    assert (a.model_dump(), b.model_dump()) == before and a.ask == [] and b.ask == []
