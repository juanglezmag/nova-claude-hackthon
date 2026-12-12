"""app.platform.auth: the owner check other parts reuse (interview, reveal)."""
import pytest
from fastapi import HTTPException

from app.platform import auth
from app.platform.store import store


@pytest.fixture(autouse=True)
def tokens(monkeypatch):
    monkeypatch.setattr(store, "edit_tokens", {})


def test_only_the_right_token_passes():
    t = auth.new_token("p1")
    assert auth.is_owner("p1", t)
    assert store.edit_tokens["p1"] != t                       # only the hash is stored
    for bad in (None, "", " ", t + "x", store.edit_tokens["p1"], "ñandú²"):
        assert not auth.is_owner("p1", bad), bad
    assert not auth.is_owner("nobody", t)


def test_require_owner_raises_403_with_a_code():
    auth.new_token("p1")
    with pytest.raises(HTTPException) as e:
        auth.require_owner("p1", "wrong")
    assert e.value.status_code == 403 and e.value.detail["code"] == "not_owner"


def test_has_owner():
    assert not auth.has_owner("p1")
    auth.new_token("p1")
    assert auth.has_owner("p1")
