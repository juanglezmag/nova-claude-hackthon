import importlib.util
import sys
from pathlib import Path

from app.interview.card import InterviewCard


def test_persona_harness_runs_with_fake_ask(monkeypatch, capsys):
    path = Path(__file__).resolve().parents[3] / "eval" / "persona_interview.py"
    spec = importlib.util.spec_from_file_location("persona_interview", path)
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "persona_interview", mod)
    spec.loader.exec_module(mod)

    def fake(model, system, user, schema, max_tokens=8000, timeout=None):
        if schema is InterviewCard:
            return InterviewCard(person_id="R153")
        if schema is mod.Answer:
            return mod.Answer(text="busco cambiar de trabajo")
        return schema(question="Cuéntame más")

    monkeypatch.setattr(mod, "ask", fake)
    monkeypatch.setattr(mod.router_mod, "ask", fake)
    from app.interview import writer
    monkeypatch.setattr(writer, "ask", fake)
    try:
        assert mod.main(["x", "R153"]) == 0
    finally:
        mod.store.people.pop("R153", None)
        mod.store.edit_tokens.pop("R153", None)
    assert '"items": []' in capsys.readouterr().out
