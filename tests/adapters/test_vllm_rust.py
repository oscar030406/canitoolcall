"""Tests for the vLLM Rust frontend adapter.

The ``engine("vllm_rust")`` tests need ``.venvs/vllm_rust`` from
``scripts/engines/vllm_rust.sh`` and are skipped without it.
"""

from __future__ import annotations

from typing import Any

import pytest

from canitoolcall.adapters.base import ReplayInput
from canitoolcall.adapters.vllm_rust import VllmRustAdapter
from canitoolcall.runner import RunConfig, run

ONE_CALL_PER_FAMILY = (
    "deepseek/vllm-v3-single-call",
    "gemma4/single-call",
    "glm/glm45-single-call",
    "gpt-oss/harmony-single-call",
    "kimi/k2i-vllm-single-call-content-before",
    "llama/l3-single-call",
    "minimax/single-call",
    "mistral/v13-single-call",
    "nemotron/v3-single-call",
    "qwen3-hermes/single-call-thinking",
    "qwen3-xml/q38-single-call",
    "seed-oss/single-call",
)


@pytest.mark.parametrize(
    ("family", "model", "supported"),
    [
        ("qwen3-hermes", "Qwen/Qwen3-8B", True),
        ("gpt-oss", "openai/gpt-oss-20b", True),
        ("mistral", "mistralai/Ministral-3-14B-Instruct-2512", True),
        ("mistral", "mistralai/Magistral-Small-2509", False),
        ("llama", "meta-llama/Llama-4-Scout-17B-16E-Instruct", False),
        ("no-such-family", "x/y", False),
    ],
)
def test_supports(family: str, model: str, supported: bool) -> None:
    support = VllmRustAdapter().supports(family, model)
    assert support.supported is supported
    assert supported or (support.reason and support.code)


class FakeFrontend:
    def __init__(self, status: int = 200, reply: str = "") -> None:
        self.status, self.reply = status, reply

    def request(self, method: str, path: str, body: Any = None) -> tuple[int, str]:
        return self.status, self.reply


@pytest.mark.parametrize(
    ("stop_tokens", "frontend", "error"),
    [
        ((), FakeFrontend(), "no stop token known for x/y"),
        (("<eos>",), FakeFrontend(400, "bad"), "cannot tokenize stop token '<eos>': HTTP 400: bad"),
        (("<eos>",), FakeFrontend(200, '{"tokens": [1, 2]}'), "stop token '<eos>' is not one token for x/y"),
    ],
)
def test_stop_token_errors_name_the_token(stop_tokens: tuple[str, ...], frontend: Any, error: str) -> None:
    raw = ReplayInput("f", "family", "x/y", "text", stop_tokens=stop_tokens)
    with pytest.raises((ValueError, RuntimeError), match=error):
        VllmRustAdapter._stop_token(raw, frontend)


class FakeEngine:
    """Fails during the request, as :class:`ReplayEngine` does when its handler raises."""

    updates: list[list[int]]
    stop_token: int | None

    @property
    def error(self) -> Exception | None:
        return KeyError("boom")

    @error.setter
    def error(self, value: Exception | None) -> None: ...


@pytest.mark.parametrize("status", [200, 500])
def test_replay_engine_failure_is_a_harness_error(monkeypatch: pytest.MonkeyPatch, status: int) -> None:
    adapter = VllmRustAdapter()
    monkeypatch.setattr(adapter, "_serve", lambda raw: (FakeEngine(), FakeFrontend(status, "{}")))
    raw = ReplayInput("f", "family", "x/y", "text", token_ids=(1,), truncated=True)
    with pytest.raises(RuntimeError, match="the replay engine failed"):
        adapter.parse(raw, [])
    with pytest.raises(ValueError, match="nothing to replay"):
        adapter.parse_stream(raw, [], [])


@pytest.mark.engine("vllm_rust")
def test_engine_replays_one_call_per_family() -> None:
    cases = run(RunConfig(engine="vllm_rust", ids=ONE_CALL_PER_FAMILY)).cases
    assert len(cases) == len(ONE_CALL_PER_FAMILY)
    assert {c.fixture_id: c.status for c in cases if c.status not in ("pass", "soft_pass")} == {}
