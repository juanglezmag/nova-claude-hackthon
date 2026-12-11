"""C8 organiser invites. No network: Nova is faked and the model step is off (no API key)."""
import pytest

from app.contracts import AgentCard, Person
from app.people import invites, nova


def person(pid, interests=(), offers=(), source="simulated"):
    return Person(id=pid, source=source, display_name=pid, interests=list(interests), offers=list(offers))


def nova_person(pid, name="Ana G."):
    return Person(id=pid, source="nova", display_name=name, headline="CTO", extra={"why": "CTO at Acme"})


ROOM = [
    person("a", ["Encontrar mentor/a", "CTOs"], ["Mentoría en mi campo"]),
    person("b", ["CTOs", "Founders"]),
    person("c", ["CTOs"], ["Revisar CV"]),
    person("d", ["Encontrar mentor/a"]),
    person("e", ["Diseñadores"], ["Frontend accesible"]),
]


def test_gaps_are_deterministic_and_carry_their_base():
    gaps = invites.find_gaps(ROOM)
    by_key = {g.theme.key: g for g in gaps}
    assert by_key["cto"].demand == 3 and by_key["cto"].supply == 0 and by_key["cto"].total == 5
    assert by_key["cto"].sentence == "3 de 5 buscan CTOs; 0 lo ofrecen"
    assert by_key["mentor"].demand == 2 and by_key["mentor"].supply == 1
    assert "design" not in by_key  # demand 1 < MIN_DEMAND
    assert gaps[0].theme.key == "cto"  # widest gap first
    assert invites.find_gaps(ROOM) == gaps


def test_card_wants_count_as_demand():
    room = [person("a"), person("b")]
    assert invites.find_gaps(room) == []
    cards = [AgentCard(person_id=p, summary="", wants=["un mentor"], offers=[]) for p in ("a", "b")]
    assert invites.find_gaps(room, cards)[0].theme.key == "mentor"


@pytest.fixture
def fake_nova(real_parts, monkeypatch):
    calls = []

    def fake(query, limit=5):
        calls.append(query)
        n = len(calls)
        return [nova_person(f"N{n}-{i}") for i in range(3)] + [nova_person("Ndup")]

    monkeypatch.setattr(nova, "search", fake)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    return calls


def test_suggestions_are_nova_deduped_with_gap_and_why(fake_nova):
    out = invites.suggest_invites(ROOM, k=5)
    assert len(out) == 5
    assert all(p.source == "nova" for p in out)
    assert len({p.id for p in out}) == 5
    assert out[0].extra["gap"].startswith("3 de 5 buscan CTOs")
    assert out[0].extra["why"] and "CTO at Acme" in out[0].extra["why"]
    assert len({p.extra["gap"] for p in out}) > 1  # several gaps covered


def test_never_more_than_three_searches(fake_nova):
    big = ROOM + [person(f"x{i}", ["Founders", "Diseñadores", "inversión", "clientes"]) for i in range(4)]
    invites.suggest_invites(big, k=5)
    assert 1 <= len(fake_nova) <= 3


def test_empty_nova_returns_empty_list(real_parts, monkeypatch):
    monkeypatch.setattr(nova, "search", lambda query, limit=5: [])
    assert invites.suggest_invites(ROOM, k=5) == []


def test_no_gaps_no_searches(fake_nova):
    assert invites.suggest_invites([person("a"), person("b")]) == []
    assert invites.suggest_invites([]) == []
    assert fake_nova == []


def test_search_error_does_not_raise(real_parts, monkeypatch):
    def boom(query, limit=5):
        raise RuntimeError("nova down")
    monkeypatch.setattr(nova, "search", boom)
    assert invites.suggest_invites(ROOM) == []


def test_model_queries_used_when_client_given(fake_nova):
    class Resp:
        class usage:
            input_tokens = output_tokens = 1
        model = "m"
        parsed_output = invites._Queries(queries=[invites._Query(gap="cto", query="cto query", why="porque si")])

    class Client:
        class messages:
            @staticmethod
            def parse(**kw):
                return Resp

    out = invites.suggest_invites(ROOM, k=1, client=Client)
    assert fake_nova[0] == "cto query"
    assert out[0].extra["why"].startswith("porque si")


def test_model_failure_falls_back_to_table(fake_nova):
    class Client:
        class messages:
            @staticmethod
            def parse(**kw):
                raise RuntimeError("api down")

    assert invites.suggest_invites(ROOM, k=2, client=Client)
    assert fake_nova[0] == invites.find_gaps(ROOM)[0].theme.query
