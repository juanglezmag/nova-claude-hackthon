"""Claude helper tests: a fake client replaces the module-level client, so no key and no network."""
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.matching import claude_client as cc


class Out(BaseModel):
    a: int
    b: str


class FakeMessages:
    def __init__(self, reply=None, error=None):
        self.reply, self.error, self.calls = reply, error, []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.reply


def _reply(parsed, stop_reason="end_turn"):
    usage = SimpleNamespace(input_tokens=11, output_tokens=7)
    return SimpleNamespace(parsed_output=parsed, stop_reason=stop_reason, usage=usage)


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv("PART3_MODEL", raising=False)
    cc.usage_log.clear()
    monkeypatch.setattr(cc, "_client", None)


def _install(monkeypatch, messages):
    monkeypatch.setattr(cc, "_make_client", lambda: SimpleNamespace(messages=messages))
    return messages


def test_parsed_output_returned(monkeypatch):
    out = Out(a=1, b="x")
    m = _install(monkeypatch, FakeMessages(_reply(out)))
    assert cc.ask(cc.SONNET, "sys", "hi", Out) is out
    call = m.calls[0]
    assert call["model"] == cc.SONNET
    assert call["output_format"] is Out
    assert call["output_config"] == {"effort": "low"}
    assert call["messages"] == [{"role": "user", "content": "hi"}]
    assert call["system"] == "sys"
    assert call["max_tokens"] == 8000
    assert "temperature" not in call and "tool_choice" not in call
    assert len(cc.usage_log) == 1
    assert cc.usage_log[0]["input_tokens"] == 11 and cc.usage_log[0]["output_tokens"] == 7
    assert {"model", "ms"} <= set(cc.usage_log[0])


def test_refusal_raises(monkeypatch):
    _install(monkeypatch, FakeMessages(_reply(None, "refusal")))
    with pytest.raises(cc.LLMError):
        cc.ask(cc.HAIKU, "s", "u", Out)


def test_max_tokens_raises(monkeypatch):
    _install(monkeypatch, FakeMessages(_reply(Out(a=1, b="x"), "max_tokens")))
    with pytest.raises(cc.LLMError):
        cc.ask(cc.HAIKU, "s", "u", Out)


def test_none_parsed_output_raises(monkeypatch):
    _install(monkeypatch, FakeMessages(_reply(None)))
    with pytest.raises(cc.LLMError):
        cc.ask(cc.HAIKU, "s", "u", Out)


def test_sdk_error_raises_llmerror(monkeypatch):
    _install(monkeypatch, FakeMessages(error=RuntimeError("boom")))
    with pytest.raises(cc.LLMError):
        cc.ask(cc.HAIKU, "s", "u", Out)


def test_client_error_raises_llmerror(monkeypatch):
    def boom():
        raise RuntimeError("no key")

    monkeypatch.setattr(cc, "_make_client", boom)
    with pytest.raises(cc.LLMError):
        cc.ask(cc.HAIKU, "s", "u", Out)


def test_part3_model_env_overrides(monkeypatch):
    monkeypatch.setenv("PART3_MODEL", cc.HAIKU)
    m = _install(monkeypatch, FakeMessages(_reply(Out(a=1, b="x"))))
    cc.ask(cc.SONNET, "s", "u", Out)
    assert m.calls[0]["model"] == cc.HAIKU
    assert cc.usage_log[0]["model"] == cc.HAIKU


def test_constants():
    assert cc.HAIKU == "claude-haiku-5-5" and cc.SONNET == "claude-sonnet-5-5"
