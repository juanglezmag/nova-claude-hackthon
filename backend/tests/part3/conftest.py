import pytest

from app.matching import vault


@pytest.fixture(autouse=True)
def fresh_vault(monkeypatch):
    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    yield
    vault._reset()


@pytest.fixture(autouse=True)
def fresh_interviews():
    import importlib

    router = importlib.import_module("app.interview.router")

    router._reset()
    yield
    router._reset()
