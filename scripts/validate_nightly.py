"""Check a nightly artifact directory against this checkout before building the site.

    uv run python scripts/validate_nightly.py --results results
    uv run python scripts/validate_nightly.py --results results --skip mlx_lm

Use --skip mlx_lm only when its setup explicitly reported an unavailable
platform (exit 3). Never infer a skip from a missing artifact. Point --results
at a fresh directory containing one night's reports. This check is read-only.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import jsonschema

from canitoolcall.adapters import ENGINES
from canitoolcall.fixtures import fixtures_digest, load_fixtures, spec_dir
from canitoolcall.matrix import read_results_text, results_files
from canitoolcall.results import RunResults, Status

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
OPTIONAL = {"mlx_lm"}


def validate_nightly(results: Path, skipped: list[str]) -> str:
    """Return a summary or raise ValueError when the reports cannot be promoted."""
    if len(set(skipped)) != len(skipped):
        raise ValueError("duplicate engine skip")
    if invalid := set(skipped) - OPTIONAL:
        raise ValueError(f"cannot skip: {', '.join(sorted(invalid))}")
    expected = ENGINES.keys() - set(skipped)
    fixtures = load_fixtures([FIXTURES])
    inventory = {fx.id: fx.family for fx in fixtures}
    if not inventory or len(inventory) != len(fixtures):
        raise ValueError("checkout fixture inventory is empty or has duplicate IDs")
    digest = fixtures_digest(fixtures)
    schema = json.loads((spec_dir() / "results.schema.json").read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    seen: set[str] = set()
    failures = 0
    for path in results_files(results):
        try:
            data = json.loads(read_results_text(path))
            validator.validate(data)
            run = RunResults.from_dict(data)
        except jsonschema.ValidationError as exc:
            raise ValueError(f"{path.name}: invalid results at {exc.json_path}: {exc.message}") from exc
        except (KeyError, TypeError, ValueError, EOFError) as exc:
            raise ValueError(f"{path.name}: cannot load report: {exc}") from exc

        engine = run.engine.name
        if engine in skipped:
            raise ValueError(f"{path.name}: report for skipped engine {engine}")
        if engine not in expected:
            raise ValueError(f"{path.name}: unexpected engine {engine}")
        if engine in seen:
            raise ValueError(f"{path.name}: duplicate report for {engine}")
        seen.add(engine)
        ids = Counter(case.fixture_id for case in run.cases)
        for fid, count in ids.items():
            if count != 1:
                raise ValueError(f"{engine}: duplicate fixture {fid}")
        if unexpected := ids.keys() - inventory.keys():
            raise ValueError(f"{engine}: unexpected fixture {min(unexpected)}")
        if missing := inventory.keys() - ids.keys():
            raise ValueError(f"{engine}: missing {len(missing)} fixture(s), including {min(missing)}")
        if run.run.fixtures_digest != digest:
            raise ValueError(f"{engine}: fixture digest differs from checkout ({digest})")
        for case in run.cases:
            if case.family != inventory[case.fixture_id]:
                raise ValueError(f"{engine}: wrong family for {case.fixture_id}")
            # A failing check can outrank an error in the case status.
            if (
                case.harness_error is not None
                or case.status is Status.ERROR
                or any(check.status is Status.ERROR for check in case.checks)
            ):
                raise ValueError(f"{engine}: harness error on {case.fixture_id}")
        if run.summary() != data["summary"]:
            raise ValueError(f"{engine}: summary differs from cases")
        failures += data["summary"]["totals"]["fail"]

    if missing_engines := expected - seen:
        raise ValueError(f"missing report(s): {', '.join(sorted(missing_engines))}")
    return (
        f"Validated {len(seen)} engine reports, {len(inventory)} fixtures each, digest {digest}, "
        f"{failures} parser failures, 0 harness errors, skipped: {', '.join(skipped) or 'none'}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", type=Path, required=True, help="directory containing the nightly reports")
    parser.add_argument("--skip", action="append", default=[], metavar="ENGINE", help="explicit platform skip (mlx_lm)")
    args = parser.parse_args(argv)
    try:
        print(validate_nightly(args.results, args.skip))
    except (OSError, ValueError) as exc:
        print(f"Nightly validation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
