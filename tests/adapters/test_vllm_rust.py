"""Tests for the vLLM Rust frontend adapter.

The ``engine("vllm_rust")`` tests need ``.venvs/vllm_rust`` from
``scripts/engines/vllm_rust.sh`` and are skipped without it.
"""

from __future__ import annotations

import pytest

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


@pytest.mark.engine("vllm_rust")
def test_engine_replays_one_call_per_family() -> None:
    cases = run(RunConfig(engine="vllm_rust", ids=ONE_CALL_PER_FAMILY)).cases
    assert len(cases) == len(ONE_CALL_PER_FAMILY)
    assert {c.fixture_id: c.status for c in cases if c.status not in ("pass", "soft_pass")} == {}
