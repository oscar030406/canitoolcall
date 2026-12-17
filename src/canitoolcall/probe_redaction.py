"""Shared output filtering for the probe and the Action (including older CLI releases).

Keep this module standalone and standard-library only. The Action runs it directly
to filter CLI diagnostics and JSON before writing logs, artifacts or summaries.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import urllib.parse
from pathlib import Path
from typing import Any


def key_forms(key: str) -> list[str]:
    """The key as it could appear in an echoed header or body: raw, ``Bearer`` form, base64 and percent-encoded."""
    forms: set[str] = set()
    for text in (key, f"Bearer {key}", f"Basic {key}"):
        raw = text.encode("utf-8")
        forms.update((text, urllib.parse.quote(text, safe=""), urllib.parse.quote_plus(text)))
        # Tool arguments are themselves JSON text inside the report.
        forms.update(json.dumps(text, ensure_ascii=ascii_only)[1:-1] for ascii_only in (True, False))
        for enc in (base64.b64encode, base64.urlsafe_b64encode):
            b = enc(raw).decode("ascii")
            forms.update((b, b.rstrip("=")))
    return sorted(forms, key=len, reverse=True)  # longest first, so "Bearer <key>" goes before "<key>"


_KEY_TAIL_MIN = 4
"""Shortest trailing key fragment that is dropped (characters of the key itself, after any scheme word)."""


def _scheme_lead(form: str) -> int:
    """Length of a leading ``Bearer``/``Basic`` word and its separator (space, ``+`` or ``%20``), else 0."""
    for word in ("Bearer", "Basic"):
        if form.startswith(word):
            for sep in (" ", "+", "%20"):
                if form.startswith(word + sep):
                    return len(word) + len(sep)
    return 0


def _drop_key_tail(text: str, forms: list[str]) -> str:
    """Remove a trailing run that is the start of a key form: what is left when a cut lands inside the key.

    For ``Bearer <key>`` and ``Basic <key>`` forms (and their encoded spellings) the fragment must reach at least
    4 characters into the key, so text that merely ends in "Bearer" is left alone.
    """
    for form in forms:
        lead = _scheme_lead(form)
        for k in range(min(len(form) - 1, len(text)), lead + _KEY_TAIL_MIN - 1, -1):
            if text.endswith(form[:k]):
                return text[:-k] + "***"
    return text


def _scrub(text: str, forms: list[str]) -> str:
    for form in forms:
        text = text.replace(form, "***")
    return _drop_key_tail(text, forms)


def redact_report(report: dict[str, Any], key: str) -> dict[str, Any]:
    """Filter all reply strings, including malformed arguments, before serialization.

    Keep schema keys and judgments intact even when a local server accepts
    a placeholder key like "pass" or "name". Only raw arguments may carry
    field names supplied by the server.
    """
    forms = key_forms(key)

    def clean(value: Any, *, raw: bool = False) -> Any:
        if isinstance(value, str):
            return _scrub(value, forms)
        if isinstance(value, dict):
            return {_scrub(k, forms) if raw else k: clean(v, raw=raw or k == "arguments_raw") for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [clean(item, raw=raw) for item in value]
        return value

    result = report.copy()
    for field in ("model", "base_url"):
        if field in result:
            result[field] = clean(result[field])
    result["outcomes"] = []
    for row in report["outcomes"]:
        item = row.copy()
        for field in ("detail", "warnings", "observed"):
            if field in item:
                item[field] = clean(item[field])
        result["outcomes"].append(item)
    return result


def _run_action_probe(path: Path, command: list[str]) -> int:
    """Filter the two streams independently, keeping the key out of command arguments."""
    key = os.environ[os.environ.get("CTC_KEY_ENV") or "CANITOOLCALL_API_KEY"]
    proc = subprocess.run(command, capture_output=True, check=False)
    forms = key_forms(key)
    for line in proc.stderr.decode("utf-8", errors="replace").splitlines():
        print(_scrub(line, forms), file=sys.stderr)

    if not proc.stdout.strip():
        # Usage, installation and connectivity errors can prevent a report.
        if not proc.stderr.strip():
            print("Probe produced no report or diagnostic.", file=sys.stderr)
        return proc.returncode or 2
    try:
        report = redact_report(json.loads(proc.stdout), key)
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        # Never quote an invalid report or a potentially sensitive exception.
        print("Could not produce a sanitized probe report.", file=sys.stderr)
        return 2
    return proc.returncode


if __name__ == "__main__":
    sys.exit(_run_action_probe(Path(sys.argv[1]), sys.argv[2:]))
