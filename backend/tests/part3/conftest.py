import pytest

from app.matching import vault


@pytest.fixture(autouse=True)
def fresh_vault(monkeypatch):
    monkeypatch.delenv("PART3_STATE", raising=False)
    vault._reset()
    yield
    vault._reset()
