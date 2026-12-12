"""J6 (#162). GET /a/<token>/updates: the profile's progress as four structured states, for the user's own assistant
(Instinct) and their read-only progress view. POST /a/<token>/notify: the participant's switch.
Mocked parts: no Claude, no Nova. Runs are built by hand (RunState with events), never started."""
import re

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
OTHER, SEED = "Lj6other", "Lj6seed"
SECRETS = ("quiere-cambiar-de-trabajo", "nunca-cripto", "solo-si-preguntan", "otro@secret.example",
           "cita-literal-de-la-conversacion", "texto-del-turno", "Ana Ruiz", "Robotix", "Los dos trabajan",
           "Qué te frena", "Semilla Sintética", "Pregúntale")
FORM = {"display_name": "Lucía Martín", "headline": "Product lead at a fintech", "summary": "I build payment products.",
        "wants": "AI founders", "offers": "product reviews", "ask": "busco-trabajo-privado", "consent": "true",
        "email": "lucia@private.example"}
JSON = {"Accept": "application/json"}
# Orders to the assistant that the feed and the agent page used to carry (J6 polling): none may come back.
IMPERATIVES = re.compile(r"pregúntale|mándale|cuéntale|resúmele|vuelve a abrir|abre |cada \d|\[fin\]|dile |avísale|"
                         r"no sigas|sondea|refresca", re.IGNORECASE)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main.runs, "start", lambda pid, **kw: None)
    monkeypatch.setattr(mcp_server, "SUBMIT_COOLDOWN_S", 0)
    monkeypatch.setenv("FRONT_URL", "https://front.example")
    store.people[OTHER] = Person(id=OTHER, source="live", display_name="Ana Ruiz", headline="Founder at Robotix",
                                 email=SECRETS[3])
    store.cards[OTHER] = AgentCard(person_id=OTHER, summary="Robots.", wants=["x"], offers=["y"], private_goal=SECRETS[0],
                                   dealbreakers=[SECRETS[1]], ask=[SECRETS[2]])
    store.people[SEED] = Person(id=SEED, source="simulated", display_name="Semilla Sintética", headline="Seed")
    with TestClient(fastapi_app) as c:
        yield c
    for pid in [*MADE, OTHER, SEED]:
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
           "reasons": ["Los dos trabajan en pagos con IA."], "first_question": "¿Qué te frena para lanzar en España?",
           "evidence": [SECRETS[4]], "dealbreaker_hit": False}


def result(who: str, match: bool = True) -> RunEvent:
    return RunEvent(type="result", data={"a_id": "me", "b_id": who, "is_match": match, "score": 86,
                                         "conversation_id": "c1", "verdict": VERDICT, "with": who})


def full_run(*matched: str) -> list[RunEvent]:
    who = list(matched) or [OTHER]
    return [RunEvent(type="shortlist", data={"candidates": [{"person_id": p, "prefilter_score": 0.9} for p in who],
                                              "outside": [{"person_id": "n1", "display_name": "N", "headline": "", "why": []}]}),
            RunEvent(type="turn", data={"with": who[0], "speaker": who[0], "text": SECRETS[5]}),
            RunEvent(type="verdict", data={**VERDICT, "with": who[0]}),
            *[result(p) for p in who],
            RunEvent(type="done", data={"matches": len(who), "errors": 0, "emailed": True})]


def get(client, token, after=0):
    return client.get(f"/a/{token}/updates?after={after}", headers=JSON).json()


def test_invalid_token_is_404_and_edit_token_is_not_a_reader(client):
    assert client.get("/a/not-a-token/updates").status_code == 404
    b = client.post("/profiles/instinct").json()
    MADE.append(b["profile_id"])
    assert client.get(f"/a/{b['edit_token']}/updates").status_code == 404
    assert client.post(f"/a/{b['edit_token']}/notify", json={"notify": False}).status_code == 404


def test_header_says_who_publishes_it_whose_it_is_and_that_it_is_data(client):
    pid, token = shell(client)
    r = client.get(f"/a/{token}/updates", headers=JSON)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    j = r.json()
    assert j == {"source": agent_updates.SOURCE, "content": "status-data", "profile": pid, "status": "waiting_profile",
                 "done": False, "notify": True, "last": 0, "states": []}
    text = client.get(f"/a/{token}/updates")
    assert text.headers["content-type"].startswith("text/plain")
    assert text.text.splitlines()[:3] == [f"source: {agent_updates.SOURCE}", "content: status-data", f"profile: {pid}"]


def test_profile_without_a_run_is_received_only(client):
    _, token = joined(client)
    j = get(client, token)
    assert j["status"] == "waiting_run" and [s["state"] for s in j["states"]] == ["profile_received"]
    s = j["states"][0]
    assert s == {"n": 1, "state": "profile_received", "label": "Perfil recibido", "at": s["at"], "simulated": False}
    assert s["at"].endswith("Z")


def test_full_run_is_the_four_states_in_order_and_the_cursor_returns_only_new_ones(client, monkeypatch):
    pid, token = joined(client)
    with_run(monkeypatch, pid, full_run(OTHER, OTHER), status="done")
    j = get(client, token)
    assert j["status"] == "done" and j["done"] is True and j["last"] == 4
    assert [(s["n"], s["state"], s["label"]) for s in j["states"]] == [
        (1, "profile_received", "Perfil recibido"), (2, "searching", "Buscando coincidencias"),
        (3, "suggestions_ready", "2 sugerencias listas"), (4, "brief_sent", "Brief enviado")]
    assert j["states"][2]["count"] == 2 and all(s["at"] for s in j["states"])
    assert all(s["simulated"] is False for s in j["states"])            # live people only
    assert [s["n"] for s in get(client, token, after=2)["states"]] == [3, 4]
    assert get(client, token, after=4)["states"] == []
    lines = client.get(f"/a/{token}/updates?after=2").text.splitlines()
    assert lines[-2].startswith("#3 suggestions_ready ") and lines[-2].endswith(" 2 sugerencias listas")
    assert lines[-1].startswith("#4 brief_sent ") and lines[-1].endswith(" Brief enviado")


def test_only_the_four_states_while_running(client, monkeypatch):
    pid, token = joined(client)
    with_run(monkeypatch, pid, full_run()[:-1])                         # no done yet
    j = get(client, token)
    assert j["status"] == "running" and [s["state"] for s in j["states"]] == ["profile_received", "searching"]
    assert {s["state"] for s in j["states"]} <= set(agent_updates.STATES)


def test_matches_with_seed_people_are_marked_simulated(client, monkeypatch):
    pid, token = joined(client)
    with_run(monkeypatch, pid, full_run(OTHER, SEED), status="done")
    by = {s["state"]: s for s in get(client, token)["states"]}
    assert by["profile_received"]["simulated"] is False
    assert by["searching"]["simulated"] and by["suggestions_ready"]["simulated"] and by["brief_sent"]["simulated"]
    assert "[simulated]" in client.get(f"/a/{token}/updates").text


def test_a_brief_not_emailed_says_ready_and_a_failed_run_has_no_brief(client, monkeypatch):
    pid, token = joined(client)
    evs = full_run()
    evs[-1] = RunEvent(type="done", data={"matches": 1, "errors": 0})
    with_run(monkeypatch, pid, evs, status="done")
    assert get(client, token)["states"][3]["label"] == "Brief listo en la web"
    with_run(monkeypatch, pid, [RunEvent(type="error", data={"stage": "shortlist", "message": "x"}),
                                RunEvent(type="done", data={"matches": 0, "errors": 1})], status="error")
    j = get(client, token)
    assert j["status"] == "failed" and j["done"] is True
    assert [s["state"] for s in j["states"]] == ["profile_received", "searching"]


def test_nothing_private_nothing_written_by_people_and_no_orders_leave(client, monkeypatch):
    pid, token = joined(client)
    with_run(monkeypatch, pid, full_run(OTHER, SEED), status="done")
    out = client.get(f"/a/{token}/updates").text + str(get(client, token))
    for s in (*SECRETS, "busco-trabajo-privado", "lucia@private.example", "Lucía Martín"):
        assert s not in out, s
    assert not IMPERATIVES.search(out)


def test_a_token_reads_only_its_own_profile(client, monkeypatch):
    pid, token = joined(client)
    other_pid, other_token = joined(client)
    with_run(monkeypatch, pid, full_run(), status="done")
    j = get(client, other_token)
    assert j["profile"] == other_pid and j["status"] == "waiting_run" and len(j["states"]) == 1


def test_notify_switch_is_kept_with_the_profile_and_shown_in_the_feed(client, monkeypatch):
    pid, token = shell(client)
    assert client.post(f"/a/{token}/notify", json={"notify": False}).status_code == 409     # no profile yet
    client.post(f"/a/{token}", data=FORM)
    with_run(monkeypatch, pid, full_run(), status="done")
    r = client.post(f"/a/{token}/notify", json={"notify": False})
    assert r.status_code == 200 and r.json() == {"notify": False}
    assert store.people[pid].extra["notify"] is False
    j = get(client, token)
    assert j["notify"] is False and len(j["states"]) == 4                # still the states, only no notice
    assert "notify: false" in client.get(f"/a/{token}/updates").text
    assert client.post(f"/a/{token}/notify", json={"notify": True}).json() == {"notify": True}
    assert get(client, token)["notify"] is True
    assert client.post(f"/a/{token}/notify", json={"notify": "maybe"}).status_code == 422


def test_an_erased_profile_cannot_be_switched(client):
    pid, token = joined(client)
    tombstone.mark(pid)
    assert agent_updates.set_notify(pid, False) is False


def test_agent_page_and_receipt_give_no_orders_and_the_receipt_has_progress_url(client):
    _, token = shell(client)
    page = client.get(f"/a/{token}").text
    assert "progress_url" in page and "/updates" not in page
    assert not re.search(r"cada \d|vuelve a abrir|\[fin\]|mándale|cuéntale|resúmele|pregúntale", page, re.IGNORECASE)
    done = client.post(f"/a/{token}", data=FORM).text
    assert f'href="https://front.example/progress#{token}"' in done and "Ver progreso" in done
    assert f"/a/{token}/updates" in done and "ya está dentro" in done
    assert not IMPERATIVES.search(re.sub(r"<[^>]+>", " ", done))


def test_no_front_url_means_no_progress_link(client, monkeypatch):
    monkeypatch.delenv("FRONT_URL")
    _, token = shell(client)
    done = client.post(f"/a/{token}", data=FORM).text
    assert "Ver progreso no disponible" in done and "href=\"\"" not in done and "Perfil recibido" in done
    j = client.post(f"/a/{token}", json={**FORM, "consent": True}).json()
    assert j["saved"] is True and j["progress_url"] is None and j["progress_note"] == "Ver progreso no disponible"
