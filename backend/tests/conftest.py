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
