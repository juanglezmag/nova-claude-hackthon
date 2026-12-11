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


def test_lazy_client_reused_across_calls(monkeypatch):
    made = []
    messages = FakeMessages(_reply(Out(a=1, b="x")))

    def factory():
        made.append(1)
        return SimpleNamespace(messages=messages)

    monkeypatch.setattr(cc, "_make_client", factory)
    cc.ask(cc.HAIKU, "s", "u", Out)
    cc.ask(cc.HAIKU, "s", "u", Out)
    assert len(made) == 1 and len(messages.calls) == 2


def test_failed_constructor_leaves_client_none_and_retries(monkeypatch):
    attempts = []
    messages = FakeMessages(_reply(Out(a=1, b="x")))

    def factory():
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("no key")
        return SimpleNamespace(messages=messages)

    monkeypatch.setattr(cc, "_make_client", factory)
    with pytest.raises(cc.LLMError):
        cc.ask(cc.HAIKU, "s", "u", Out)
    assert cc._client is None
    assert cc.ask(cc.HAIKU, "s", "u", Out).a == 1
    assert len(attempts) == 2


def test_refusal_still_logs_usage(monkeypatch):
    _install(monkeypatch, FakeMessages(_reply(None, "refusal")))
    with pytest.raises(cc.LLMError):
        cc.ask(cc.HAIKU, "s", "u", Out)
    assert len(cc.usage_log) == 1


def test_error_message_has_type_name_only(monkeypatch):
    _install(monkeypatch, FakeMessages(error=ValueError("secret-prompt-text")))
    with pytest.raises(cc.LLMError) as ei:
        cc.ask(cc.HAIKU, "s", "u", Out)
    assert "ValueError" in str(ei.value) and "secret-prompt-text" not in str(ei.value)
    assert isinstance(ei.value.__cause__, ValueError)


def test_timeout_is_passed_per_call_only_when_given(monkeypatch):
    m = _install(monkeypatch, FakeMessages(_reply(Out(a=1, b="x"))))
    cc.ask(cc.SONNET, "s", "u", Out, timeout=60)
    cc.ask(cc.SONNET, "s", "u", Out)
    assert m.calls[0]["timeout"] == 60
    assert "timeout" not in m.calls[1]
