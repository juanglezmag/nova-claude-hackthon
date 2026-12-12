"""Part 4. Tests never call Claude or Nova: the environment is set before app.main is imported and every part is mocked."""
import os

os.environ["MOCK_PARTS"] = "all"
os.environ["DB_PATH"] = ":memory:"
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["PAIR_CACHE"] = "0"          # tests of the pair cache turn it on themselves (test_pair_cache.py)
os.environ.pop("FAKE_NOVA", None)
os.environ.pop("MOCK_LLM", None)

from app.platform import parts  # noqa: E402

parts.apply_mocks("all")

import pytest  # noqa: E402


@pytest.fixture
def real_parts():
    """For the other parts: tests of their own real functions. Removes every mock, yields, then puts them all back.
    Use parts.real(group, name) or call people.*, agents.*, matching.*, interview.* inside the test."""
    parts.apply_mocks("")
    try:
        yield
    finally:
        parts.apply_mocks("all")


# #267: run and conversation routes are owner-only. The many tests that drive runs on seeded profiles (which have no
# edit token) keep working by lifting those two checks; tests/test_run_auth.py puts them back and checks them.
from app.main import app, conversation_reader, run_owner  # noqa: E402

app.dependency_overrides[run_owner] = lambda: None
app.dependency_overrides[conversation_reader] = lambda: None


@pytest.fixture
def run_auth():
    """Turns the owner checks of runs and conversations back on for one test."""
    saved = dict(app.dependency_overrides)
    app.dependency_overrides.pop(run_owner, None)
    app.dependency_overrides.pop(conversation_reader, None)
    try:
        yield
    finally:
        app.dependency_overrides.update(saved)
