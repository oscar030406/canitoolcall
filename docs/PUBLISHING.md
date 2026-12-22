# Publishing a release

This is the release procedure to follow. [`RELEASE_CHECKLIST.md`](../RELEASE_CHECKLIST.md) is the historical hand-off for the first release, v0.1.0. Only its section 7, the draft upstream bug reports, is still kept up to date.

A maintainer does every step by hand, in this order:

1. [Prepare the release commit](#1-prepare-the-release-commit): version, changelog, release notes.
2. [Candidate rehearsal](#candidate-rehearsal) on that one commit.
3. [Merge and tag](#3-merge-and-tag).
4. [Run the release workflow and verify PyPI](#4-run-the-release-workflow-and-verify-pypi).
5. [Create the GitHub release](#5-create-the-github-release).
6. [Update the GitHub Action](#6-update-the-github-action): re-run the self-test, then move `v0`.
7. [Check Pages](#7-check-pages).
8. [Submit to the MCP Registry](#8-submit-to-the-mcp-registry), only after PyPI is verified.
9. [After the release](#9-after-the-release).

What can be undone, and what cannot, is in [Rollback](#rollback). The one-time repository and PyPI settings are in [One-time setup](#one-time-setup).

The commands below use two shell variables. Set them first. The examples are for 0.4.0:

```sh
VERSION=0.4.0   # the release
PREV=0.3.0      # the release before it
```

## 1. Prepare the release commit

Start a release branch from an up-to-date `main`:

```sh
git switch main && git pull --ff-only
git switch -c "release/v$VERSION"
```

Then make one commit, `release: $VERSION`, with these changes:

- **Version.** The package version is dynamic. Hatch reads it from `__version__` in [`src/canitoolcall/__init__.py`](../src/canitoolcall/__init__.py) (`dynamic = ["version", "readme"]` and `[tool.hatch.version]` in `pyproject.toml`). Set `__version__ = "0.4.0"`. Don't edit `pyproject.toml`.
- **Action default.** In [`action.yml`](../action.yml), set the `version` input's `default` to the same value. `tests/probe/test_github_action.py::test_action_default_version_is_the_package_version` fails if they differ.
- **Registry metadata.** [`docs/mcp-registry/server.json`](mcp-registry/server.json) must name `$VERSION` in three places: `version`, `packages[0].version` and the `canitoolcall[mcp]==` pin in `runtimeArguments`. The tests check that the three agree with each other, not with `__version__`. Check that yourself:

  ```sh
  python3 -c "import json; s = json.load(open('docs/mcp-registry/server.json')); print(s['version'], s['packages'][0]['version'], s['packages'][0]['runtimeArguments'][0]['value'])"
  ```

- **Text that names the previous release.** List it and update each line that describes the current release:

  ```sh
  git grep -n -F "$PREV" -- ':!CHANGELOG.md' ':!docs/release-notes' ':!results' ':!fixtures' ':!uv.lock' ':!RELEASE_CHECKLIST.md' ':!tests'
  ```

  On 2026-12-21 this listed `action.yml`, `docs/github-action.md`, `docs/mcp-registry.md`, `README.md`, `AGENTS.md`, `WISHLIST.md`, `llms.txt` and `src/canitoolcall/__init__.py`. `README.md`, `AGENTS.md`, `llms.txt` and `docs/mcp-registry.md` say that the 0.3.0 release lacks `--lookup-only`, which stops being true with 0.4.0.
- **Changelog.** In [`CHANGELOG.md`](../CHANGELOG.md), rename `## [Unreleased]` to `## [0.4.0] - YYYY-MM-DD`, and put a new, empty `## [Unreleased]` above it. Under the new heading, add a short summary paragraph that ends with a "Release notes:" link to the new file, as the 0.2.0 and 0.3.0 entries do.
- **Release notes.** Write `docs/release-notes/v$VERSION.md`, starting with `# CanIToolCall v0.4.0`. This file becomes the body of the GitHub release in step 5, so use absolute `https://github.com/redd34/canitoolcall/...` links, as [`v0.3.0.md`](release-notes/v0.3.0.md) does. Link the changelog section as `CHANGELOG.md#040---YYYY-MM-DD`.

Run the checks that CI and the release workflow run, then commit:

```sh
uv run python scripts/check_release.py   # prints "no release placeholders left"
uv run ruff check src tests scripts && uv run ruff format --check src tests scripts && uv run mypy
uv run canitoolcall validate
uv run pytest -q
git add -u && git add "docs/release-notes/v$VERSION.md"
git commit -m "release: $VERSION"
```

Don't bump to a `.dev0` version after the release (see [step 9](#9-after-the-release)).

## Candidate rehearsal

Run `bash scripts/check_candidate.sh` on the release commit from step 1, with no uncommitted changes to tracked files (the script refuses otherwise).
It exports the current Git commit into a temporary directory, runs the local suite including
the [loopback Action pilot](github-action.md#loopback-pilot), checks the December snapshot,
builds the packages, and runs Twine's strict check. It lints `examples/` as well as the
directories CI lints. It tests a core wheel installation outside
the checkout before installing the MCP extra. The November case must fall back to family
evidence. The December case must pass the [ten stdio checks](agent-clients.md#ten-checks).
Use `UV_OFFLINE=1` when dependencies and Twine are cached. No publication step runs.
It ends with `Candidate checks passed for <SHA>`.

Record the printed SHA, package version, test counts, skips and CI links in the release review.
The snapshot-specific assertions assume the December fixture digest. If it changes, refresh
the reference data and review the expected cases before using this rehearsal for another release.

Also run the Registry [metadata and wheel check](mcp-registry.md#check-a-candidate-locally) on the same commit. It downloads the Registry schema once, so it needs the network. Its last assertion compares the wheel version with `server.json`, so it fails on any commit that does not carry the release version.

For 0.4, hold publication until all P0 checks pass on the same versioned commit. Confirm the
CLI version and Action default agree. Record any deferred triage, operator testing or client
evaluation explicitly. A successful rehearsal of a development
checkout carrying the previous version cannot qualify the 0.4 release.

## 3. Merge and tag

Open a pull request from `release/v$VERSION` and merge it once the required checks pass (`lint + types`, `build + twine check` and `pytest (py3.12, ubuntu-24.04)`).

The `action-selftest` run on the merge commit is expected to fail at the step "passing server, default (released) version". On pushes to `main` that step installs the `version` default from PyPI, which has no `$VERSION` yet. This happened for 0.3.0 (run 44389605648: "there is no version of canitoolcall==0.3.0"). You re-run it in step 6.

Check that the merge commit has the tree you rehearsed:

```sh
git switch main && git pull --ff-only
git diff --stat <rehearsed SHA> HEAD   # must print nothing
```

If it prints anything, `main` moved: rehearse `HEAD` again before tagging. Then tag it with an annotated tag and push only the tag:

```sh
git tag -a "v$VERSION" -m "CanIToolCall v$VERSION"
git push origin "v$VERSION"
git ls-remote --tags origin "v$VERSION"
```

Pushing a tag starts no workflow. `release.yml` only runs when dispatched, and `ci` and `action-selftest` run on pull requests and on pushes to `main`.

## 4. Run the release workflow and verify PyPI

Dispatch [`release.yml`](../.github/workflows/release.yml) on the tag, then follow the run:

```sh
gh workflow run release.yml --repo redd34/canitoolcall --ref "v$VERSION"
gh run list --repo redd34/canitoolcall --workflow release.yml --limit 1
gh run watch <run id> --repo redd34/canitoolcall
```

The web route is **Actions → release → Run workflow**, with the tag picked in "Use workflow from".

The workflow does this:

- **`test + build`** runs only when the ref is a `refs/tags/v*` tag. It runs `uv sync` with `UV_LOCKED=1`, then `scripts/check_release.py`, `ruff check` and `ruff format --check` on `src tests scripts`, `mypy`, `canitoolcall validate`, `pytest`, and `uv build`. It fails unless `dist/canitoolcall-<tag without v>.tar.gz` exists, which is how a tag that does not match `__version__` is caught. Then it runs `twine check --strict` and installs the wheel into a clean Python 3.12 environment to run `--version`, `validate`, `engines` and `matrix --results results/2026-11-15`. It uploads `dist/` as an artifact.
- **`publish to PyPI`** runs in the `pypi` environment, which needs an approval from `redd34` and only accepts `v*` tags. Approve it on the run page (**Review deployments**). It uploads `dist/` with `pypa/gh-action-pypi-publish` through trusted publishing (OIDC), so no token is stored anywhere.

When the run has succeeded, check the published files and metadata:

```sh
curl -fsS "https://pypi.org/pypi/canitoolcall/$VERSION/json" | python3 -c '
import json, sys
d = json.load(sys.stdin)
print(d["info"]["version"], sorted(u["filename"] for u in d["urls"]))
print("mcp-name marker:", "<!-- mcp-name: io.github.redd34/canitoolcall -->" in d["info"]["description"])
'
uvx --refresh "canitoolcall@$VERSION" --version
uvx "canitoolcall@$VERSION" validate
uvx "canitoolcall@$VERSION" probe --help
uvx --with "canitoolcall[mcp]==$VERSION" "canitoolcall@$VERSION" mcp --help   # lists --lookup-only
```

Expect the version, one `.tar.gz` and one `-py3-none-any.whl`, and `mcp-name marker: True`. Then open <https://pypi.org/project/canitoolcall/> and check that the README renders and its links point at GitHub.

## 5. Create the GitHub release

```sh
gh release create "v$VERSION" --repo redd34/canitoolcall --verify-tag \
  --title "CanIToolCall v$VERSION" --notes-file "docs/release-notes/v$VERSION.md"
gh release view "v$VERSION" --repo redd34/canitoolcall
```

Attach nothing. PyPI has the packages. The new release becomes "Latest".

## 6. Update the GitHub Action

First re-run the self-test that failed in step 3. It now installs `$VERSION` from PyPI:

```sh
gh run list --repo redd34/canitoolcall --workflow action-selftest.yml --branch main --limit 1
gh run rerun <run id> --repo redd34/canitoolcall --failed
```

Then move the major tag. Users who write `uses: redd34/canitoolcall@v0` get whatever `action.yml` the `v0` tag points at, and that file's `version` default decides which CLI they install. **Moving `v0` is the moment Action changes reach `@v0` users.** Until then they keep running the previous release's Action and CLI. Users who pin `@v$VERSION` or a commit SHA are not affected by `v0`. For 0.4.0, this is when `@v0` users get the summary-only report upload (see the changelog).

Move it only after step 4, because the moved Action installs `canitoolcall==$VERSION` from PyPI:

```sh
git fetch origin --tags --force
git tag -fa v0 -m "Moving major tag for the GitHub Action (latest 0.x release: v$VERSION)" "v$VERSION^{commit}"
git push --force origin refs/tags/v0
git ls-remote --tags origin v0 "v$VERSION"   # v0^{} and v$VERSION^{} must show the same SHA
```

`^{commit}` makes `v0` point at the commit, as the existing tag does, not at the `v$VERSION` tag object. Anyone who fetched the old `v0` needs `git fetch --tags --force` to see the move.

## 7. Check Pages

A release does not deploy the site. [`nightly.yml`](../.github/workflows/nightly.yml) runs every day at 03:17 UTC and on manual dispatch. It replays every engine, validates the reports, builds the site from `main` with `canitoolcall matrix`, and deploys to Pages only from `refs/heads/main`, and only when every report is valid and the site built. So the site shows `main`'s code from the first nightly after the merge.

To publish sooner, dispatch it:

```sh
gh workflow run nightly.yml --repo redd34/canitoolcall --ref main
```

Then check that the run's `deploy to GitHub Pages` job succeeded, that <https://redd34.github.io/canitoolcall/> loads, and that the published matrix reports the new version:

```sh
curl -fsS https://redd34.github.io/canitoolcall/matrix.json | python3 -c 'import json, sys; d = json.load(sys.stdin); print(d["canitoolcall_version"], d["schema_version"])'
uvx "canitoolcall@$VERSION" lookup google/gemma-4-31B-it --engine sglang   # reads the published matrix
```

If a nightly stops, see [Troubleshoot a stopped nightly](#troubleshoot-a-stopped-nightly).

## 8. Submit to the MCP Registry

Only do this after step 4 shows the package and its README marker on PyPI. The Registry checks the PyPI package for the `mcp-name` marker, and a Registry version cannot be changed after submission.

Repeat the ten stdio checks with the released package rather than a local wheel, from a checkout of the tag:

```sh
(
set -e
work=$(mktemp -d)
uv venv --python 3.12 "$work/venv"
uv pip install --python "$work/venv/bin/python" "canitoolcall[mcp]==$VERSION"
"$work/venv/bin/canitoolcall" matrix --results results/2026-12-17 --out "$work/site"
"$work/venv/bin/python" scripts/check_agent_clients.py --matrix "$work/site/matrix.json"
)
```

Then submit with the Registry's `mcp-publisher` CLI, logged in with GitHub as `redd34` (the `io.github.redd34/` namespace needs that account). These commands come from the Registry [quickstart](https://modelcontextprotocol.io/registry/quickstart) as read on 2026-12-21 and have not been run for this project. The Registry is in preview, so check the quickstart again first.

```sh
brew install mcp-publisher            # or a release binary; see the quickstart
mcp-publisher login github
cd docs/mcp-registry && mcp-publisher validate && mcp-publisher publish
curl -fsS "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.redd34/canitoolcall"
```

The last command must list the server at `$VERSION`. More background is in [MCP Registry release check](mcp-registry.md).

## 9. After the release

- Leave `__version__` and the `action.yml` default at `$VERSION` on `main` until the next release commit. Don't bump to a `.dev0` version. A test requires the two to match. On pushes to `main` that touch the paths `action-selftest` watches (`action.yml`, the probe sources and others), it installs that version from PyPI, so a `.dev0` default would fail.
- `CHANGELOG.md` already has an empty `## [Unreleased]` for the next changes.
- Update `WISHLIST.md` to say what shipped.
- After committing a new snapshot, run `uv run python scripts/coverage_facts.py`. It rewrites [`docs/coverage-facts.json`](coverage-facts.json) and the generated results tables in `README.md` and the snapshot's `README.md` (copy the `generated:snapshot-table` markers from the previous snapshot's README first). It then lists each hand-written count, date, pin or link that no longer matches, with its file and line, for you to fix. `--check` changes nothing, and `tests/core/test_coverage_facts.py` runs the same check. Older snapshot READMEs and release notes are historical and are left as written.

## Rollback

| What | Can be undone | How |
|---|---|---|
| Release commit and branch, before the tag is pushed | Yes | Fix on the branch and rehearse again. |
| Tag, before anything reached PyPI | Yes | First check that `https://pypi.org/pypi/canitoolcall/$VERSION/json` returns 404. Then `git push origin ":refs/tags/v$VERSION"` and `git tag -d "v$VERSION"`, fix on `main`, and tag again. |
| Release workflow that failed before upload | Yes | Fix and dispatch again. If only the `publish` job failed and PyPI has no file for `$VERSION`, `gh run rerun <run id> --failed` re-runs it with the same build. |
| A version on PyPI | Only partly | A file name can never be uploaded again, even after deletion, so a version can't be replaced. Yank it on PyPI (project **Manage → Releases**, the version's **Options → Yank**, with a reason). Resolvers then skip it unless it is pinned exactly with `==`. Fix forward with a patch release, as 0.1.1 did for 0.1.0. Don't move or delete the `v$VERSION` tag after upload: it records what PyPI got. |
| GitHub release | Yes | `gh release edit "v$VERSION" ...` or `gh release delete "v$VERSION" --yes` (this keeps the tag). |
| `v0` Action tag | Yes, for future runs | Point it back at the previous release: `git tag -fa v0 -m "Moving major tag for the GitHub Action (latest 0.x release: v$PREV)" "v$PREV^{commit}"` and `git push --force origin refs/tags/v0`. Jobs that ran in between used the new Action. A yanked version still installs for `@v0`, because the Action pins `canitoolcall==<version>` exactly, so move `v0` back if you yank. |
| Pages | Yes | A failed nightly never deploys, so the previous site stays. To remove a bad deployment, revert the cause on `main` and dispatch `nightly.yml`. |
| MCP Registry entry | Only partly | A version's metadata cannot be changed after publication and is never fully removed. `mcp-publisher status --status deleted --message "<reason>" io.github.redd34/canitoolcall $VERSION` hides it, and `--status active` restores it (Registry [FAQ](https://modelcontextprotocol.io/registry/faq)). A correction needs a new version. Here that also means a new PyPI release, because `server.json` pins the package version. |

## One-time setup

This was done for v0.1.0 and still holds. Checked with `gh api` on 2026-12-21 except where noted.

- **PyPI trusted publisher** (not visible from GitHub; releases v0.1.0 to v0.3.0 were published through it):

  | Field | Value |
  |---|---|
  | PyPI project name | `canitoolcall` |
  | Owner | `redd34` |
  | Repository | `canitoolcall` |
  | Workflow | `release.yml` |
  | Environment | `pypi` |

- **Environment `pypi`:** required reviewer `redd34`, deployments only from tags matching `v*`.
- **Environment `github-pages`:** created by the first deploy. Pages **Source** is **GitHub Actions**.
- **Branch protection on `main`:** requires `lint + types`, `build + twine check` and `pytest (py3.12, ubuntu-24.04)`.
- **Private vulnerability reporting** is enabled, which `SECURITY.md` relies on (not checked again here).
- `scripts/check_release.py` refuses a release while the owner, Code of Conduct contact or security policy placeholders remain. They were filled in for v0.1.0, and the release workflow still runs the check.

## Troubleshoot a stopped nightly

The [nightly workflow](../.github/workflows/nightly.yml) keeps available
`results-*` artifacts for 90 days, including reports from failed replays.
Check the job summaries for the failed stage and the corresponding log for
details. A failed engine job, incomplete reports or a failed site build
prevents Pages deployment. The public matrix, badges and timestamps stay
at the last successful deployment. Parser failures count as results.

Each engine job also runs that engine's `@pytest.mark.engine` tests after the
replay. The job summary gives executed, passed, failed and skipped counts, and
the artifact holds them in `engine-tests/<engine>.json`. The step fails if a
test fails or if no test executed, which means the selection or the skip logic
is broken (read the skip reasons in the summary). During the rollout only the
`transformers` failure stops publication; for the other engines the step is
marked failed but the job continues. Reproduce locally with
`HF_HUB_OFFLINE=1 uv run pytest -q --engine <engine>` after the engine's setup
script.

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

### Freshness and failed attempts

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
