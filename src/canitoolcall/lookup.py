"""``canitoolcall lookup``: answer "does family X parse on engine Y?" from a ``matrix.json``.

The source is the published matrix by default, or a local file or URL given
with ``--matrix``. Only the standard library is used for HTTP, with a timeout.
The schema is ``spec/matrix.schema.json``; this reader accepts schema major
version 1 and rejects anything else.
"""

from __future__ import annotations

import http.client
import json
import re
import unicodedata
import urllib.error
import urllib.request
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

from canitoolcall.matrix import (
    ATTEMPT_OUTCOMES,
    STALE_AFTER_HOURS,
    _date,
    _evidence_basis,
    _natural_key,
    _parse_time,
    _pct,
    _utc_iso,
    freshness_status,
    newest_test_times,
)
from canitoolcall.results import Status

DEFAULT_SITE = "https://redd34.github.io/canitoolcall/"
DEFAULT_MATRIX = DEFAULT_SITE + "matrix.json"
SUPPORTED_MAJOR = 1
TIMEOUT = 15.0
MAX_BYTES = 20 * 1024 * 1024
MIN_PARTIAL = 3
"""Shortest query (after normalising) allowed to match by substring."""


class LookupFailure(Exception):
    """A user-facing failure (bad source, unknown name, unsupported schema).

    The message is passed through :func:`clean`, so text that came from a
    hostile matrix.json (a family slug, an engine name, the source) can never
    put control characters on the terminal, whichever ``raise`` built it.
    """

    def __init__(self, message: object) -> None:
        super().__init__(clean(message))


_STATUSES = frozenset(s.value for s in Status)


def clean(text: object) -> str:
    """Make a string from a (possibly hostile) matrix.json safe to print.

    Control characters (C0, DEL, C1, including ESC), format characters such as
    bidi overrides, and line/paragraph separators become visible ``\\xNN`` or
    ``\\uNNNN`` escapes.
    """
    out = []
    for ch in str(text):
        if unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp"):
            out.append(f"\\x{ord(ch):02x}" if ord(ch) < 0x100 else f"\\u{ord(ch):04x}")
        else:
            out.append(ch)
    return "".join(out)


def is_url(source: str) -> bool:
    """True for an http(s) URL (scheme matched case-insensitively). Raises ValueError on a malformed URL."""
    return urlsplit(source).scheme in ("http", "https")


def page_base(source: str) -> str:
    """What cell ``page`` paths are relative to: the URL's directory, or the local file's directory as a URI."""
    if not is_url(source):
        return Path(source).resolve().parent.as_uri().removesuffix("/") + "/"
    # Matrix fetch credentials belong to the operator, never to links returned to a caller.
    parts = urlsplit(source)
    public = parts._replace(netloc=parts.netloc.rpartition("@")[2], query="", fragment="")
    return urljoin(public.geturl(), ".")


def newest_cell(cells: Iterable[Mapping[str, Any]]) -> Mapping[str, Any]:
    """The most recently run cell: latest ``run_at``, ties broken by version (naturally sorted, then as text).

    Versions can be commit hashes (llama.cpp, Ollama), so they never decide on their own.
    """
    return max(
        cells,
        key=lambda c: (
            _parse_time(str(c["run_at"])),
            _natural_key(str(c["engine_version"])),
            str(c["engine_version"]),
        ),
    )


def load_matrix(source: str, timeout: float = TIMEOUT) -> dict[str, Any]:
    """Read and version-check a matrix.json from a path or an http(s) URL."""
    try:
        if is_url(source):
            req = urllib.request.Request(source, headers={"User-Agent": "canitoolcall-lookup"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read(MAX_BYTES + 1)
        else:
            with open(source, "rb") as fh:
                raw = fh.read(MAX_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, http.client.HTTPException) as e:
        reason = getattr(e, "reason", e)
        raise LookupFailure(f"cannot read {clean(source)}: {clean(reason)}") from e
    if len(raw) > MAX_BYTES:
        raise LookupFailure(f"{clean(source)} is larger than {MAX_BYTES} bytes")
    try:
        data = json.loads(raw)
    except ValueError as e:
        raise LookupFailure(f"{clean(source)} is not valid JSON: {clean(e)}") from e
    check_version(data, source)
    return data  # type: ignore[no-any-return]


def check_version(data: Any, source: str = "matrix.json") -> None:
    """Validate the schema version and the shape of everything ``lookup`` reads."""
    source = clean(source)
    if not isinstance(data, dict):
        raise LookupFailure(f"{source} is not a matrix.json object")
    if "schema_version" not in data:
        raise LookupFailure(
            f"{source} has no schema_version: it was built by canitoolcall < 0.3, before matrix.json was "
            "versioned. The published site is rebuilt nightly, so the default source works from the first "
            "nightly after a release containing `lookup`; until then pass --matrix with a newer matrix.json."
        )
    version = data["schema_version"]
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+", version):
        raise LookupFailure(f"{source} has an unusable schema_version ({clean(repr(version))})")
    major = int(version.split(".")[0])
    if major != SUPPORTED_MAJOR:
        raise LookupFailure(
            f"{source} has schema_version {clean(version)}, but this canitoolcall understands "
            f"major version {SUPPORTED_MAJOR}; "
            "upgrade canitoolcall"
        )
    for key in ("families", "engines", "cells"):
        if not isinstance(data.get(key), list):
            raise LookupFailure(f"{source} is malformed: {key!r} is missing or not a list")
    if not all(isinstance(f, str) for f in data["families"]):
        raise LookupFailure(f"{source} is malformed: 'families' must be strings")
    info = data.get("family_info", {})
    if not isinstance(info, dict) or not all(
        isinstance(f, dict)
        and isinstance(f.get("models", []), list)
        and all(isinstance(m, str) for m in f.get("models", []))
        for f in info.values()
    ):
        raise LookupFailure(f"{source} is malformed: invalid family_info model list")
    for e in data["engines"]:
        if not isinstance(e, dict) or not isinstance(e.get("name"), str):
            raise LookupFailure(f"{source} is malformed: an engine entry has no string name")
        if not isinstance(e.get("run_finished_at", ""), str):
            raise LookupFailure(f"{source} is malformed: an engine's run_finished_at is not a string")
    if "generated_at" in data and not isinstance(data["generated_at"], str):
        raise LookupFailure(f"{source} is malformed: generated_at is not a string")
    if "freshness" in data:
        _check_freshness(data["freshness"], source)
    for c in data["cells"]:
        _check_cell(c, source)


def _check_cell(c: Any, source: str) -> None:
    if not isinstance(c, dict):
        raise LookupFailure(f"{source} is malformed: a cell is not an object")
    for key in ("family", "engine", "engine_version", "run_at", "page"):
        if not isinstance(c.get(key), str):
            raise LookupFailure(f"{source} is malformed: a cell has no string {key!r}")
    _check_result(c, source)
    _check_page(c["page"], source)
    if "fixtures_digest_matches" in c and not isinstance(c["fixtures_digest_matches"], bool):
        raise LookupFailure(f"{source} is malformed: fixtures_digest_matches must be a boolean")
    models = c.get("models", {})
    if not isinstance(models, dict):
        raise LookupFailure(f"{source} is malformed: a cell's models is not an object")
    for m in models.values():
        if not isinstance(m, dict):
            raise LookupFailure(f"{source} is malformed: a per-model result is not an object")
        _check_result(m, source)
        if "page" in m:
            _check_page(m["page"], source)
        if "evidence" in m:
            _check_evidence(m["evidence"], m.get("counts", {}), source)


def _check_freshness(fr: Any, source: str) -> None:
    hours = fr.get("stale_after_hours") if isinstance(fr, dict) else None
    if isinstance(hours, bool) or not isinstance(hours, (int, float)) or not hours > 0:
        raise LookupFailure(f"{source} is malformed: freshness needs a positive stale_after_hours")
    engines = fr.get("engines")
    if not isinstance(engines, dict):
        raise LookupFailure(f"{source} is malformed: freshness engines is not an object")
    for rec in engines.values():
        if (
            not isinstance(rec, dict)
            or not all(isinstance(rec.get(k), (str, type(None))) for k in ("last_tested_at", "last_attempted_at"))
            or rec.get("last_attempt") not in (*ATTEMPT_OUTCOMES, None)
        ):
            raise LookupFailure(f"{source} is malformed: invalid engine freshness")


def engine_freshness(data: Mapping[str, Any], now: datetime) -> tuple[int | float, dict[str, dict[str, Any]]]:
    """``(stale_after_hours, {engine: freshness})`` with each status recomputed at ``now``.

    Last tested always comes from the runs (``engines[].run_finished_at`` and ``cells[].run_at``),
    so a matrix without ``freshness`` (before 1.4) still gets an honest age; its attempt fields stay unknown.
    """
    fr = data.get("freshness") or {}
    hours: int | float = fr.get("stale_after_hours", STALE_AFTER_HOURS)
    runs = [(e["name"], e["run_finished_at"]) for e in data["engines"] if "run_finished_at" in e]
    tested = newest_test_times([*runs, *((c["engine"], c["run_at"]) for c in data["cells"])])
    recorded: Mapping[str, Any] = fr.get("engines") or {}
    out = {}
    for name in sorted(tested.keys() | recorded.keys()):
        rec = recorded.get(name) or {}
        out[clean(name)] = {
            "status": freshness_status(tested.get(name), now, hours),
            "last_tested_at": None if name not in tested else clean(tested[name]),
            "last_attempted_at": None if rec.get("last_attempted_at") is None else clean(rec["last_attempted_at"]),
            "last_attempt": rec.get("last_attempt"),
        }
    return hours, out


def _check_page(page: Any, source: str) -> None:
    # The generator writes plain site-relative paths. Reject percent escapes as well
    # as literal traversal: both web clients and file URL readers may decode them.
    if (
        not isinstance(page, str)
        or not page.strip()
        or page != page.strip()
        or ord(page[0]) < 32  # urljoin strips leading C0 controls before resolving the path
        or any(c in page for c in "\\%:?#\r\n\t")
        or any(part.strip() in ("", ".", "..") for part in page.split("/"))
    ):
        raise LookupFailure(f"{source} has a cell or model page outside the site ({page!r})")


def _check_evidence(evidence: Any, counts: Mapping[str, int], source: str) -> None:
    if not isinstance(evidence, dict):
        raise LookupFailure(f"{source} is malformed: model evidence must be an object")
    refs = evidence.get("reference_models")
    if not isinstance(refs, list) or not refs or not all(isinstance(m, str) and m for m in refs):
        raise LookupFailure(f"{source} is malformed: missing model evidence references")
    for kind in ("direct", "shared"):
        bucket = evidence.get(kind)
        if not isinstance(bucket, dict) or not _STATUSES.issubset(bucket) or not _valid_counts(bucket):
            raise LookupFailure(f"{source} is malformed: invalid {kind} evidence counts")
    direct, shared = evidence["direct"], evidence["shared"]
    if evidence.get("basis") != _evidence_basis(direct, shared):
        raise LookupFailure(f"{source} is malformed: inconsistent model evidence basis")
    if any(direct[k] + shared[k] != counts.get(k, 0) for k in _STATUSES):
        raise LookupFailure(f"{source} is malformed: model evidence counts disagree with totals")


def _valid_counts(counts: Any) -> bool:
    return isinstance(counts, dict) and all(type(v) is int and v >= 0 for v in counts.values())


def _check_result(r: Mapping[str, Any], source: str) -> None:
    """``status``, ``pass_rate`` and ``counts`` of a cell or of one of its per-model results."""
    if not isinstance(r.get("status"), str) or r["status"] not in _STATUSES:
        raise LookupFailure(f"{source} has a cell with unknown status {clean(repr(r.get('status')))}")
    rate = r.get("pass_rate")
    if rate is not None and (isinstance(rate, bool) or not isinstance(rate, (int, float))):
        raise LookupFailure(f"{source} is malformed: pass_rate must be a number or null")
    counts = r.get("counts", {})
    if not _valid_counts(counts):
        raise LookupFailure(f"{source} is malformed: counts must map names to integers")


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def resolve_family(data: Mapping[str, Any], query: str) -> tuple[str, str]:
    """Map a slug, family name or model name to a family slug; returns ``(slug, how)``."""
    slug, how, _ = resolve(data, query)
    return slug, how


def resolve(data: Mapping[str, Any], query: str) -> tuple[str, str, str | None]:
    """Map a slug, family name or model name to ``(slug, how, model)``.

    ``model`` is the repo id when the query named exactly one model, else None.
    Matching order: exact slug; family display name; a model repo id (full or
    the part after ``org/``) from ``family_info``; then a unique slug/name/model
    substring (only for queries of at least ``MIN_PARTIAL`` characters).
    Case-insensitive throughout.
    """
    families: list[str] = list(data["families"])
    info: Mapping[str, Any] = data.get("family_info") or {}
    q = _norm(query)
    if not q:
        raise LookupFailure("empty family or model name")

    for slug in families:
        if _norm(slug) == q:
            return slug, "family slug", None
    for slug in families:
        if _norm(str(info.get(slug, {}).get("name", ""))) == q:
            return slug, "family name", None

    def is_model(m: str) -> bool:
        return q in {_norm(m), _norm(m.split("/", 1)[-1])}

    exact = _hits(families, info, is_model, models_only=True)
    if len(exact) == 1:
        models = [str(m) for m in info[exact[0]].get("models", []) if is_model(str(m))]
        return exact[0], "model name", models[0] if len(models) == 1 else None
    if len(exact) > 1:
        raise _ambiguous(query, exact)

    loose = _hits(families, info, lambda s: q in _norm(s)) if len(q) >= MIN_PARTIAL else []
    if len(loose) == 1:
        return loose[0], "partial match", None
    if len(loose) > 1:
        raise _ambiguous(query, loose)
    note = f" (partial matches need at least {MIN_PARTIAL} characters)" if len(q) < MIN_PARTIAL else ""
    if not info:
        note += " (this matrix.json has no model list, so only family slugs and names were matched)"
    raise LookupFailure(clean(f"unknown family or model {query!r}; families: {', '.join(families)}{note}"))


def _hits(families: list[str], info: Mapping[str, Any], match: Any, models_only: bool = False) -> list[str]:
    out: list[str] = []
    for slug in families:
        meta = info.get(slug, {})
        names = [str(m) for m in meta.get("models", [])]
        if not models_only:
            names += [slug, str(meta.get("name", ""))]
        if any(match(n) for n in names):
            out.append(slug)
    return out


def _ambiguous(query: str, slugs: list[str]) -> LookupFailure:
    return LookupFailure(clean(f"{query!r} matches several families ({', '.join(slugs)}); use a family slug"))


def lookup(
    data: Mapping[str, Any],
    query: str,
    engine: str | None = None,
    base_url: str = DEFAULT_SITE,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Answer the question; every string in the result is made print-safe. Raises :class:`LookupFailure`.

    When the query named one model and a cell has per-model results for it, that cell reports the
    model's results (``scope`` "model"); otherwise the whole family's (``scope`` "family").
    A legacy per-model row may have only a family link (``page_scope`` "family").
    Missing evidence means the direct/shared split is unknown.
    Each row's ``freshness`` is judged at ``now`` (default: the current time).
    """
    family, how, model = resolve(data, query)
    checked = now or datetime.now(timezone.utc)
    hours, freshness = engine_freshness(data, checked)
    engines = sorted({str(e["name"]) for e in data["engines"]})
    if engine is not None and engine.lower() not in {e.lower() for e in engines}:
        f = next((v for k, v in freshness.items() if k.lower() == engine.lower()), None)
        if f is not None:
            when = f["last_attempted_at"] or "an unknown time"
            raise LookupFailure(
                clean(f"{engine!r} has no evidence in this matrix (latest attempt at {when}: {f['last_attempt']})")
            )
        raise LookupFailure(clean(f"unknown engine {engine!r}; engines in this matrix: {', '.join(engines)}"))
    cells = [
        c
        for c in data["cells"]
        if c["family"] == family and (engine is None or str(c["engine"]).lower() == engine.lower())
    ]
    if not cells:
        raise LookupFailure(f"the matrix has no cell for {family} on {engine or 'any engine'}")
    # One row per engine: its most recently run version.
    by_engine: dict[str, list[Mapping[str, Any]]] = {}
    for c in cells:
        by_engine.setdefault(str(c["engine"]), []).append(c)
    rows = []
    for name in sorted(by_engine):
        c = newest_cell(by_engine[name])
        verified = c.get("fixtures_digest_matches")
        r = c.get("models", {}).get(model) if model is not None and verified is not False else None
        page = r.get("page") if r else None
        evidence = r.get("evidence") if r else None
        rows.append(
            {
                "engine": clean(c["engine"]),
                "engine_version": clean(c["engine_version"]),
                "scope": "family" if r is None else "model",
                "status": (r or c)["status"],
                "pass_rate": (r or c).get("pass_rate"),
                "counts": {clean(k): v for k, v in (r or c).get("counts", {}).items()},
                "run_at": clean(c["run_at"]),
                "fixtures_digest_matches": verified,
                "evidence": None
                if evidence is None
                else {
                    "basis": evidence["basis"],
                    "reference_models": [clean(ref) for ref in evidence["reference_models"]],
                    "direct": {clean(k): v for k, v in evidence["direct"].items()},
                    "shared": {clean(k): v for k, v in evidence["shared"].items()},
                },
                "page_scope": "model" if page else "family",
                "url": clean(urljoin(base_url, page or c["page"])),
                "freshness": freshness.get(clean(c["engine"])),
            }
        )
    return {
        "query": clean(query),
        "family": clean(family),
        "matched_by": how,
        "model": None if model is None else clean(model),
        "schema_version": clean(data["schema_version"]),
        "generated_at": None if data.get("generated_at") is None else clean(data["generated_at"]),
        "freshness_checked_at": _utc_iso(checked),
        "stale_after_hours": hours,
        "cells": rows,
        "unavailable_engines": {k: v for k, v in freshness.items() if v["status"] == "unavailable" and engine is None},
    }


def format_table(result: Mapping[str, Any]) -> str:
    """A short human table for :func:`lookup` output."""
    lines = [clean(f"{result['family']} (matched {result['query']!r} by {result['matched_by']})")]
    model = result.get("model")
    if model is not None:
        lines.append(clean(f"Model query for {model}"))
    rows = []
    for c in result["cells"]:
        basis = (c.get("evidence") or {}).get("basis", "unknown")
        counts = " ".join(f"{k}={v}" for k, v in c["counts"].items() if v)
        rows.append(
            (
                clean(f"{c['engine']} {c['engine_version']}"),
                clean(_date(c["run_at"])),
                clean((c.get("freshness") or {}).get("status", "unknown")),
                "family" if c["scope"] == "family" else clean(basis),
                clean(c["status"]),
                _pct(c["pass_rate"]),
                clean(counts or "-"),
                clean(c["url"]),
            )
        )
    head = ("ENGINE", "RUN DATE", "FRESHNESS", "EVIDENCE", "STATUS", "STRICT", "COUNTS", "PAGE")
    widths = [max(len(r[i]) for r in [head, *rows]) for i in range(len(head) - 1)]
    for r in [head, *rows]:
        lines.append("  ".join(r[i].ljust(w) for i, w in enumerate(widths)) + "  " + r[-1])
    lines.extend(_freshness_notes(result))
    if model is not None:
        bases = {r[3] for r in rows}
        if "family" in bases:
            lines.append("A family row covers the whole family. It gives no verdict for this model.")
        if any(c.get("fixtures_digest_matches") is False for c in result["cells"]):
            lines.append("Unverified fixtures prevent model attribution for the affected runs.")
        if "shared" in bases:
            lines.append("Shared rows have scored cases only from other reference models using the same format.")
        if "mixed" in bases:
            lines.append("Mixed rows combine direct cases with cases from other reference models.")
        if "unscored" in bases:
            lines.append("Unscored rows have no completed parser verdicts.")
        if "unknown" in bases:
            lines.append("Unknown evidence means the matrix does not distinguish direct from shared cases.")
        if any(c["scope"] == "model" and c.get("page_scope") == "family" for c in result["cells"]):
            lines.append("Model rows without a model page link to the family page.")
    return "\n".join(lines)


def _freshness_notes(result: Mapping[str, Any]) -> list[str]:
    """Say when evidence is old or the latest attempt did not refresh it."""
    hours = result.get("stale_after_hours", STALE_AFTER_HOURS)
    notes = []
    stale = [
        f"{c['engine']} {_date(c['freshness']['last_tested_at'])}"
        for c in result["cells"]
        if (c.get("freshness") or {}).get("status") == "stale"
    ]
    if stale:
        notes.append(
            f"Stale evidence, last tested more than {hours:g} hours before {_date(result['freshness_checked_at'])}: "
            f"{', '.join(stale)}. Check before citing."
        )
    for c in result["cells"]:
        f = c.get("freshness") or {}
        name = c["engine"]
        if f.get("last_attempt") in ("failed", "withheld"):
            notes.append(
                f"{name}: the latest attempt ({_date(f['last_attempted_at'] or '')}) was {f['last_attempt']}; "
                "these results are from the earlier run."
            )
    for name, f in result.get("unavailable_engines", {}).items():
        attempt = f["last_attempt"] or "unknown"
        notes.append(f"{name}: no evidence in this matrix (latest attempt: {attempt}).")
    return [clean(n) for n in notes]
