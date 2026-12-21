# Publishing checklist (human steps)

The step-by-step list to follow is [`RELEASE_CHECKLIST.md`](../RELEASE_CHECKLIST.md). It also has the announcement plan and the draft upstream bug reports; this page gives background on each step.

Nothing is pushed or published from the development machine. The repository, the PyPI project and the Pages site are all created by a maintainer, by hand, following the steps below. Do them in order.

## 1. Before the first push

- [ ] Check that the names are still free:
  - PyPI: `https://pypi.org/pypi/canitoolcall/json` returns 404.
  - GitHub: the repository `redd34/canitoolcall` does not exist yet (`https://api.github.com/repos/redd34/canitoolcall` returns 404).
- [ ] Decide which identity publishes the project. Every commit so far is authored with the repository-local `git config user.email`; if that should be a personal address, set it and rewrite the (still local) history before the first push, for example `git rebase -r --root --exec 'git commit --amend --no-edit --reset-author'`. Check whether an employer agreement covers the project.
- [x] Choose the GitHub owner: the repository is `https://github.com/redd34/canitoolcall` (the personal account `redd34`, no org). The owner is filled in everywhere: the clone and matrix URLs in `README.md`, the `fancy-pypi-readme` substitution in `pyproject.toml` (it makes the README's relative links absolute on PyPI), `[project.urls]` (`Homepage`, `Issues`, `Changelog`, `Matrix`) and the private vulnerability reporting link in `SECURITY.md`.
- [ ] Replace the contact method in `CODE_OF_CONDUCT.md` (search for `CONTACT METHOD`).
  - `python scripts/check_release.py` must then report no placeholders; the release workflow runs it too.
- [ ] Run the full local check, and confirm the build is clean:

  ```sh
  uv run ruff check src tests scripts && uv run ruff format --check src tests scripts && uv run mypy && uv run pytest
  uv run canitoolcall validate
  uv build && uvx twine check --strict dist/*
  ```

- [ ] Audit the fixtures before release. Every fixture must have provenance. Re-run every `scripts/fixtures/*/build.py`, and check that `git diff` stays clean.
- [ ] Make sure only dated snapshots under `results/YYYY-MM-DD/` are committed (other results files and `/site/_build/` are gitignored), and that `.engines/` and `.venvs/` are ignored too.

## 2. GitHub repository

- [ ] Create the repository (public) and push `main`.
- [ ] Under **Settings → Pages**, set **Source** to **GitHub Actions**.
- [ ] Under **Settings → Code security**, enable **Private vulnerability reporting**, which `SECURITY.md` relies on.
- [ ] Under **Settings → Environments**:
  - The `github-pages` environment is created automatically on the first deploy.
  - Create an environment named `pypi`, and add required reviewers so a release needs an approval.
- [ ] Protect `main`: require the `ci` checks to pass before merging.
- [ ] Run **Actions → nightly → Run workflow** once by hand. Check that:
  - each engine job uploads a report (only `mlx_lm.sh` exiting 3 can supply a platform skip instead);
  - the site job summary confirms validation and the site builds;
  - the Pages URL works.

  Then put that URL into `README.md` in place of the matrix link placeholder.

### Troubleshoot a stopped nightly

The [nightly workflow](../.github/workflows/nightly.yml) keeps available
`results-*` artifacts for 90 days, including reports from failed replays.
Check the job summaries for the failed stage and the corresponding log for
details. A failed engine job, incomplete reports or a failed site build
prevents Pages deployment. The public matrix, badges and timestamps stay
at the last successful deployment. Parser failures count as results.

For an offline dry run, unpack one run's report files into an empty
`nightly-results/` and check out the same revision. Run the following in
Bash. Add `--skip mlx_lm` to the validator only if that run supplied
`mlx_lm.setup-exit` containing `3`.

```sh
out=$(mktemp -d)
uv run python scripts/validate_nightly.py --results nightly-results &&
  uv run canitoolcall matrix --results nightly-results --out "$out"
```

Repeat with a required engine report left out of the local copy. Validation
must fail before rendering, leaving the previous build in `$out` untouched.

#### Freshness and failed attempts

The site and `matrix.json` (1.4) show when each engine was last tested and
mark it `stale` once that is more than 72 hours before the build, or
`unavailable` without evidence. `lookup` recomputes the status against the
current time, so a site that stopped deploying still reads as stale.

Recording *last attempted* needs the nightly to publish something on a
failed night. The tools for that exist but the workflow does not use them
yet, because it changes the deployment gate and needs a maintainer's
decision. The proposal: the site job always runs `validate_nightly.py
--attempt-out attempt.json`. On a complete night it builds from the new
reports with `--attempts attempt.json`. On any other night it fetches the
results files the live site was built from with `scripts/carry_forward.py`,
which refuses anything that is not byte for byte the published run, rebuilds
from them with the attempt record, deploys that, and still fails the run.
New results are never published from an incomplete night, and the last
tested times cannot move.

Dry run of both paths, offline, from the repository root (`nightly-results/`
as above):

```sh
out=$(mktemp -d); prev=$(mktemp -d)
# Complete night: every report validates and is published.
uv run python scripts/validate_nightly.py --results nightly-results --attempt-out "$out/attempt.json" &&
  uv run canitoolcall matrix --results nightly-results --attempts "$out/attempt.json" --out "$out/site"
# Incomplete night (a report removed from nightly-results): validation fails, but still writes the attempt.
uv run python scripts/validate_nightly.py --results nightly-results --attempt-out "$out/attempt.json" ||
  { uv run python scripts/carry_forward.py --site "$out/site" --out "$prev/results" &&
    uv run canitoolcall matrix --results "$prev/results" --attempts "$out/attempt.json" --out "$prev/site"; }
```

In the second build, `freshness.engines` keeps every `last_tested_at` from
the first and shows the newer `last_attempted_at` with `failed` or `withheld`.

## 3. PyPI (trusted publishing, no API token)

- [ ] On PyPI, go to **Your account → Publishing → Add a new pending publisher** and fill in:

  | Field | Value |
  |---|---|
  | PyPI project name | `canitoolcall` |
  | Owner | the GitHub org or user |
  | Repository | `canitoolcall` |
  | Workflow | `release.yml` |
  | Environment | `pypi` |

- [ ] Set `__version__` in `src/canitoolcall/__init__.py`, for example `0.1.0`, and the `version` input's default in `action.yml` to the same value (a test checks they match), and commit.
- [ ] Tag and push: `git tag v0.1.0 && git push origin v0.1.0`.
- [ ] Go to **Actions → release → Run workflow**, choose the tag `v0.1.0` in "Use workflow from", and approve the `pypi` environment. The workflow refuses to run on anything but a `v*` tag, and fails if the tag does not match the built version.
- [ ] Check the release from a clean machine: `uvx canitoolcall --version` and `uvx canitoolcall probe --help`.
- [ ] Move the GitHub Action's major tag to the release so `uses: redd34/canitoolcall@v0` picks it up: `git tag -f v0 v0.1.0 && git push -f origin v0` (only after PyPI has the release, because the action installs it from there).

## 4. After release

- [ ] Announce the matrix to engine maintainers, and offer the pytest plugin for their CI (see the README).
- [ ] Before filing any upstream issue, turn the untriaged candidates in `docs/DESIGN.md` §6 into fixtures and verify them.

## Candidate rehearsal

Run `bash scripts/check_candidate.sh` from a checkout with the intended changes committed.
It exports the current Git commit into a temporary directory, runs the local suite including
the [loopback Action pilot](github-action.md#loopback-pilot), checks the December snapshot,
builds the packages, and runs Twine's strict check. It tests a core wheel installation outside
the checkout before installing the MCP extra. The November case must fall back to family
evidence. The December case must pass the [ten stdio checks](agent-clients.md#ten-checks).
Use `UV_OFFLINE=1` when dependencies and Twine are cached. No publication step runs.

Record the printed SHA, package version, test counts, skips and CI links in the release review.
The snapshot-specific assertions assume the December fixture digest. If it changes, refresh
the reference data and review the expected cases before using this rehearsal for another release.

For 0.4, hold publication until all P0 checks pass on the same versioned commit. Confirm the
CLI version and Action default agree. Record any deferred triage, operator testing or client
evaluation explicitly. If distributing through the Registry, run its [metadata and wheel
check](mcp-registry.md) against the proposed version. A successful rehearsal of a development
checkout carrying the previous version cannot qualify the 0.4 release.
