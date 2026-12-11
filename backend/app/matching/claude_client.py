"""Claude structured-output helper for Part 3. One call, one Pydantic schema, or LLMError."""
from __future__ import annotations

import os
import time
from typing import TypeVar

from pydantic import BaseModel

HAIKU = "claude-haiku-5-5"
SONNET = "claude-sonnet-5-5"

T = TypeVar("T", bound=BaseModel)

usage_log: list[dict] = []
_client = None


class LLMError(Exception):
    """The call failed, was refused, was cut by max_tokens, or returned nothing parseable."""


def _make_client():
    import anthropic

    return anthropic.Anthropic(timeout=20.0, max_retries=1)


def ask(model: str, system: str, user: str, schema: type[T], max_tokens: int = 8000,
        timeout: float | None = None) -> T:
    """Call Claude and return a parsed `schema` instance. PART3_MODEL, if set, overrides `model`.
    `timeout` (seconds) overrides the client default for this call only; None keeps the default."""
    global _client
    model = os.environ.get("PART3_MODEL") or model
    start = time.monotonic()
    try:
        if _client is None:
            _client = _make_client()
        extra = {} if timeout is None else {"timeout": timeout}
        resp = _client.messages.parse(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_format=schema,
            output_config={"effort": "low"},
            **extra,
        )
    except Exception as exc:  # SDK, network, auth, missing key: never crash the caller
        # Type name only: prompts can hold secrets and pydantic errors echo the input.
        raise LLMError(f"claude call failed: {type(exc).__name__}") from exc
    usage_log.append({
        "model": model,
        "input_tokens": resp.usage.input_tokens,
        "output_tokens": resp.usage.output_tokens,
        "ms": round((time.monotonic() - start) * 1000),
    })
    if resp.stop_reason in ("refusal", "max_tokens"):
        raise LLMError(f"claude stopped with {resp.stop_reason}")
    if resp.parsed_output is None:
        raise LLMError("claude returned no parsed output")
    return resp.parsed_output
