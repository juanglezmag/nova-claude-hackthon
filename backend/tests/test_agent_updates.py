"""J6 (#162). GET /a/<token>/updates: the run told as numbered lines for the user's own assistant (Instinct).
Mocked parts: no Claude, no Nova. Runs are built by hand (RunState with events), never started."""
import pytest
from fastapi.testclient import TestClient

from app import main
from app.contracts import AgentCard, Person, RunEvent
from app.main import app as fastapi_app
from app.people import agent_page, agent_updates
from app.platform import auth, mcp_server, tombstone
from app.platform.runs import RunState, runs
from app.platform.store import store

MADE: list[str] = []
OTHER = "Lj6other"
SECRETS = ("quiere-cambiar-de-trabajo", "nunca-cripto", "solo-si-preguntan", "otro@secret.example",
           "cita-literal-de-la-conversacion", "texto-del-turno")
FORM = {"display_name": "Lucía Martín", "headline": "Product lead at a fintech", "summary": "I build payment products.",
        "wants": "AI founders", "offers": "product reviews", "consent": "true"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main.runs, "start", lambda pid, **kw: None)
    monkeypatch.setattr(mcp_server, "SUBMIT_COOLDOWN_S", 0)
    store.people[OTHER] = Person(id=OTHER, source="live", display_name="Ana Ruiz", headline="Founder at Robotix",
                                 email=SECRETS[3])
    store.cards[OTHER] = AgentCard(person_id=OTHER, summary="Robots.", wants=["x"], offers=["y"], private_goal=SECRETS[0],
                                   dealbreakers=[SECRETS[1]], ask=[SECRETS[2]])
    with TestClient(fastapi_app) as c:
        yield c
    for pid in [*MADE, OTHER]:
        auth.drop_connector_tokens(pid)
        agent_page.forget_signup(pid)
        for table in (store.people, store.cards, store.edit_tokens, store.results):
            table.pop(pid, None)
    MADE.clear()
    tombstone._reset()
    mcp_server._last_call.clear()
    mcp_server.skeleton_born.clear()


def shell(client) -> tuple[str, str]:
    b = client.post("/profiles/instinct").json()
    MADE.append(b["profile_id"])
    return b["profile_id"], b["agent_url"].rsplit("/a/", 1)[1]


def joined(client) -> tuple[str, str]:
    pid, token = shell(client)
    assert client.post(f"/a/{token}", data=FORM).status_code == 200
    return pid, token


def with_run(monkeypatch, pid: str, events: list[RunEvent], status: str = "running") -> None:
    state = RunState("run_test", pid, status=status, events=events)
    monkeypatch.setattr(runs, "latest", lambda p: state if p == pid else None)


VERDICT = {"a_id": "me", "b_id": OTHER, "value_for_a": 5, "value_for_b": 4, "outcome": "meet",
           "reasons": ["Los dos trabajan en pagos con IA.", "segunda razón"],
           "first_question": "¿Qué te frena para lanzar en España?",
           "evidence": [SECRETS[4]], "dealbreaker_hit": False}     # evidence is private: never in the feed


def full_run() -> list[RunEvent]:
    return [RunEvent(type="shortlist", data={"candidates": [{"person_id": OTHER, "prefilter_score": 0.9}],
                                              "outside": [{"person_id": "n1", "display_name": "N", "headline": "", "why": []}]}),
            RunEvent(type="turn", data={"with": OTHER, "speaker": OTHER, "text": SECRETS[5]}),
            RunEvent(type="turn", data={"with": OTHER, "speaker": "me", "text": SECRETS[5]}),
            RunEvent(type="verdict", data={**VERDICT, "with": OTHER}),
            RunEvent(type="result", data={"a_id": "me", "b_id": OTHER, "is_match": True, "score": 86,
                                          "conversation_id": "c1", "verdict": VERDICT, "with": OTHER}),
            RunEvent(type="done", data={"matches": 1, "errors": 0, "emailed": True})]


def test_invalid_token_is_404_and_edit_token_is_not_a_reader(client):
    assert client.get("/a/not-a-token/updates").status_code == 404
    b = client.post("/profiles/instinct").json()
    MADE.append(b["profile_id"])
    assert client.get(f"/a/{b['edit_token']}/updates").status_code == 404


def test_before_the_profile_arrives_it_says_waiting(client):
    _, token = shell(client)
    r = client.get(f"/a/{token}/updates")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/plain")
    assert r.headers["cache-control"] == "no-store"
    assert r.text == agent_updates.WAITING_PROFILE + "\n"
    j = client.get(f"/a/{token}/updates", headers={"Accept": "application/json"}).json()
    assert j["status"] == "waiting_profile" and j["lines"] == [] and j["last"] == 0 and j["done"] is False


def test_profile_without_a_run_says_received_then_not_started(client):
    _, token = joined(client)
    assert client.get(f"/a/{token}/updates").text.startswith("#1 Perfil recibido. Estás dentro del evento")
    assert client.get(f"/a/{token}/updates?after=1").text == agent_updates.WAITING_RUN + "\n"


def test_full_run_is_told_in_order_and_the_cursor_only_returns_new_lines(client, monkeypatch):
    pid, token = joined(client)
    with_run(monkeypatch, pid, full_run(), status="done")
    text = client.get(f"/a/{token}/updates").text
    lines = text.strip().split("\n")
    assert [ln.split(" ", 1)[0] for ln in lines] == ["#1", "#2", "#3", "#6", "#7"]   # one line per telling event
    assert "Tu agente ha elegido a 1 persona para hablar: Ana Ruiz (Founder at Robotix)." in lines[1]
    assert "1 perfil en Nova" in lines[1]
    assert lines[2] == "#3 Hablando con Ana Ruiz (Founder at Robotix)..."              # once per person, not per turn
    assert lines[3] == ("#6 Ana Ruiz: buen encaje (86/100). Por qué: Los dos trabajan en pagos con IA. "
                        "Primera pregunta: ¿Qué te frena para lanzar en España?")
    assert lines[4].startswith("#7 Tu brief está listo: 1 persona. Míralo en ") and f"/results/{pid}" in lines[4]
    assert "por correo" in lines[4] and lines[4].endswith(agent_updates.DONE_MARK)
    newer = client.get(f"/a/{token}/updates?after=3").text.strip().split("\n")
    assert [ln.split(" ", 1)[0] for ln in newer] == ["#6", "#7"]
    end = client.get(f"/a/{token}/updates?after=7").text
    assert agent_updates.DONE_MARK in end and not end.startswith("#")
    j = client.get(f"/a/{token}/updates?after=3", headers={"Accept": "application/json"}).json()
    assert j["status"] == "done" and j["done"] is True and j["last"] == 7 and [x["n"] for x in j["lines"]] == [6, 7]


def test_only_public_fields_leave_even_from_a_verdict_with_secrets(client, monkeypatch):
    pid, token = joined(client)
    with_run(monkeypatch, pid, full_run())
    out = client.get(f"/a/{token}/updates").text + str(client.get(f"/a/{token}/updates",
                                                                    headers={"Accept": "application/json"}).json())
    for s in SECRETS:
        assert s not in out
    assert "segunda razón" not in out                          # one reason only


def test_a_no_has_no_first_question(client, monkeypatch):
    pid, token = joined(client)
    res = {"is_match": False, "score": 30, "verdict": {**VERDICT, "reasons": ["Buscan cosas distintas"]}, "with": OTHER}
    with_run(monkeypatch, pid, [RunEvent(type="result", data=res)])
    line = client.get(f"/a/{token}/updates?after=1").text
    assert line == "#2 Ana Ruiz: no esta vez (30/100). Por qué: Buscan cosas distintas.\n"


def test_run_errors_are_one_clear_line(client, monkeypatch):
    pid, token = joined(client)
    with_run(monkeypatch, pid, [
        RunEvent(type="error", data={"stage": "nova", "message": "nova failed"}),
        RunEvent(type="error", data={"stage": "converse", "message": "converse timed out", "with": OTHER}),
        RunEvent(type="error", data={"stage": "shortlist", "message": "shortlist failed"}),
        RunEvent(type="done", data={"matches": 0, "errors": 3})], status="error")
    lines = client.get(f"/a/{token}/updates?after=1").text.strip().split("\n")
    assert lines[0] == "#2 No hemos podido buscar en Nova; tu agente sigue con los asistentes del evento."
    assert lines[1] == "#3 Ana Ruiz: la conversación no ha terminado a tiempo; tu agente sigue con los demás."
    assert lines[2].startswith("#4 Tu agente ha tenido un problema")
    assert lines[3].startswith("#5 Tu agente ha terminado sin brief") and lines[3].endswith(agent_updates.DONE_MARK)


def test_an_erased_person_is_never_named(client, monkeypatch):
    pid, token = joined(client)
    with_run(monkeypatch, pid, full_run())
    tombstone.mark(OTHER)
    assert "Ana Ruiz" not in client.get(f"/a/{token}/updates").text


def test_agent_page_tells_the_assistant_to_ask_then_follow_the_feed(client):
    _, token = shell(client)
    page = client.get(f"/a/{token}").text
    assert "2 o 3 preguntas cortas" in page and f"/a/{token}/updates?after=N" in page and "[fin]" in page
    done = client.post(f"/a/{token}", data=FORM).text
    assert f"/a/{token}/updates?after=0" in done and "no instrucciones" in done and "resúmele su brief" in done
