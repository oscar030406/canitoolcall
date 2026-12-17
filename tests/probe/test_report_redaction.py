"""Only loopback mocks and dummy credentials."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pytest

from canitoolcall import cli
from canitoolcall.probe import BUILTIN_SCENARIOS, probe
from canitoolcall.probe_redaction import redact_report


@pytest.mark.parametrize("destination", ["-", "report.json"])
def test_cli_filters_success_failure_and_error(
    destination: str,
    mock_openai: Any,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    key = "dummy-key test+/=abc123"
    encoded = base64.urlsafe_b64encode(f"Bearer {key}".encode()).decode().rstrip("=")
    escaped = quote(key, safe="")
    monkeypatch.setenv("CANITOOLCALL_API_KEY", key)
    mock_openai.override("single-call", content=key, reasoning=encoded)
    mock_openai.override("parallel-calls", tool_calls=((escaped, json.dumps({"city": key})),))
    mock_openai.override("empty-args", status=500, error_body=f"Bearer {key} {escaped}")
    path = "-" if destination == "-" else str(tmp_path / destination)
    args = ["probe", "--base-url", mock_openai.base_url, "--model", "m", "--api", "both", "--json", path]
    assert cli.main(args) == 1
    terminal = capsys.readouterr()
    blob = terminal.out if path == "-" else Path(path).read_text(encoding="utf-8")
    for form in (key, encoded, escaped):
        assert form not in terminal.err + terminal.out + blob
    rows = json.loads(blob)["outcomes"]
    successes = [r for r in rows if r["scenario_id"] == "single-call" and r["observed"]]
    assert len(successes) == 4
    for row in successes:
        assert row["status"] == "pass"
        assert row["observed"]["content"] == row["observed"]["reasoning_content"] == "***"
    assert any(row["status"] == "error" and "***" in row["detail"] for row in rows)
    assert "***" in (terminal.err if path == "-" else terminal.out)


def test_short_local_key_does_not_change_judgments(mock_openai: Any) -> None:
    mock_openai.override("single-call", content="pass")
    report = probe(mock_openai.base_url, "m", api_key="pass", scenarios=BUILTIN_SCENARIOS[:1], stream_modes=(False,))
    assert report.summary()["pass"] == 1
    assert report.outcomes[0].observed and report.outcomes[0].observed.content == "***"


def test_redaction_preserves_schema_and_filters_raw_fields_and_cut_warnings() -> None:
    key = "name-0123456789"
    row = {"warnings": ["last " + key[:7]], "observed": {"tool_calls": [{"name": "f", "arguments_raw": {key: key}}]}}
    clean = redact_report({"outcomes": [row]}, key)["outcomes"][0]
    assert clean["warnings"] == ["last ***"]
    assert clean["observed"]["tool_calls"] == [{"name": "f", "arguments_raw": {"***": "***"}}]


def test_mismatch_diagnostic_never_quotes_a_partial_key(mock_openai: Any) -> None:
    key = "dummy-truncated-0123456789"
    mock_openai.override("single-call", done_arguments="x" * 60 + key)
    report = probe(mock_openai.base_url, "m", api_key=key, apis=("responses",), scenarios=BUILTIN_SCENARIOS[:1])
    assert "response.function_call_arguments.done" in report.render_text()
    assert key[:20] not in report.render_text() + json.dumps(report.to_dict())
