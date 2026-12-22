# Roadmap for trustworthy parser lookup and agent integration

Proposed 2026-12-17 · [Assignable backlog](../WISHLIST.md) · [Current usage](../README.md) · [Published matrix](https://redd34.github.io/canitoolcall/)

Our first users are developers debugging tool calls in local agents and the engine maintainers they turn to. A useful answer names the tested parser and version, what was replayed, which scenario broke, and what to check next. A useful integration runs again when a runtime changes.

Keep the offline corpus, engine-native parsers, isolated workers, static site, versioned data and lightweight CLI. Use one evidence model for the site, CLI, badges and MCP. Keep live server observations separate from parser conformance. The work below is proposed. See the [usage guide](../README.md#using-it) for available features.

## Evidence behind the plan

The [2026-12-16 nightly](https://github.com/redd34/canitoolcall/actions/runs/49819865605) ran at [8ed1daf](https://github.com/redd34/canitoolcall/tree/8ed1daf49eaec1e1c4510fda0f6f0e2a9b382a82) on Linux x86_64. All six reports contained the same 588 unique fixture IDs and corpus digest. The [live JSON](https://redd34.github.io/canitoolcall/matrix.json) and Pages links change with subsequent deployments. The [November triage](../results/2026-11-15/README.md) covers a different corpus and set of pins.

| Dec 16 observation | Decision |
|---|---|
| Of 3,528 fixture–engine pairs, 2,349 were scored. There were 1,441 strict passes, 394 soft passes, 514 failures, 1,179 unsupported and zero harness errors. | Show the applicable denominator. Audit failures before assigning a cause. |
| 93 failed pairs had no failed non-streaming check. The [Gemma 4 parallel example](https://redd34.github.io/canitoolcall/cells/sglang/1.0.0/gemma4.html#f-gemma4-parallel-three-calls) returned three separate weather calls without streaming and one concatenated function name in all eight streamed reconstructions. | Make the failing mode and a reproducible fixture visible. Verify the actual server path before attributing an upstream defect. |
| Of 72 family cells, 48 failed and 22 were unsupported. The two passing cells covered 12/89 and 14/52 fixtures. | Keep strict conformance. Help users inspect subsets and recovery policies. These cases cannot estimate production failure probability. |
| Of 63 listed repositories, 33 served as a reference. Among 378 model–engine rows, 124 had only direct scored evidence, 128 only shared, 6 both and 120 no score. In 83 rows the linked family status differed from the model status. | Preserve shared-format evidence, explain its limits, and link to a page with the same scope. |
| Of 282 unsupported Ollama cases, 280 cited the uncovered legacy route and two cited ignored-stop assumptions. | Refresh the pin before prioritizing the legacy route. The 280 cases are candidates, with support still to verify. |
| A probe evaluator check accepted two calls for single-call, Paris twice for Paris and Tokyo, and duplicate JSON argument keys. | Add mock regressions before promoting live checks as CI gates. The evaluator received local test inputs. No live provider was involved. |

### How to reproduce the audit

Use the matching checkout and the six reports from the same run. Workflow artifacts expire. If the originals are unavailable, date a new baseline and retain the old figures as historical observations.

1. Check unique IDs against the selected fixtures, verify each run timestamp against its matrix column and compare `fixtures_digest` with `canitoolcall.fixtures.fixtures_digest`. The audited digest was `2b2794c9d8872801342f465388cef8aa58469b3dfb5153116ccdd2f48f72aec1`.
2. Count each case once per engine. Exclude unsupported cases from scored counts and investigate any harness error separately. For streaming-only failures, require a failed realistic check and no failed `nonstream` check. Exclude the engine's synthetic strategies.
3. Join each case to its fixture by ID. For every listed repo, count the case as direct when it equals `models[0]` and shared otherwise. Keep unsupported counts separate. Compare each model's combined counts with `cells[].models[repo].counts` and its status with the family status. A single fixture can inform multiple repos.
4. Keep these categories separate from sampled model behavior. Even direct replay tests a parser configuration on a fixture. A live probe additionally exercises the model, template, sampling and serving stack.

## Delegation plan

Use IDs from [WISHLIST.md](../WISHLIST.md). Each row names its owner role, prerequisites, effort and acceptance criteria. The following six starts can proceed independently. If staffing is limited, finish the P0 chains first. Serialize edits to shared modules and use a single release coordinator.

| First assignment | Then | Handoff |
|---|---|---|
| E01 · Data | E02 → E03 → E04 | Agree the schema with site and CLI owners first. Hand over representative direct, shared, mixed, unsupported and digest-mismatch cases. |
| N01 · CI | N02 → N04 | Give the release owner a dry-run record showing successful publication and rejection of an incomplete inventory. |
| P01 · Probe | P02, then P03 → P04 | Coordinate edits to probe.py. Another owner can prepare redaction tests and artifact contracts in parallel. |
| A01 · MCP | A02 and A04 → A05 | Reserve the read-only startup interface before CLI changes in E04. A02 and A04 also depend on E04. |
| D01 · Docs | D02, I05 | Start with the dated replay, then test whether a newcomer understands scope. |
| I01 · Integration | I02 | Prepare a usable local patch. A maintainer coordinates any external pilot. |

### Copyable handoff

> Take **[ID and title]** in WISHLIST.md. Confirm dependencies **[IDs or none]** and check linked work for overlap. Work in **[paths]** against **[revision or environment]**. Deliver **[acceptance criteria from the row]**. Follow AGENTS.md and CONTRIBUTING.md. Report changes, checks and outputs, skipped cases, unresolved risks and AI assistance. Keep external messages, live calls and publication outside the assignment unless explicitly authorized.

### Release decision

**Days 1–14** focus on E01–E04, N01–N02 and P01–P04. These ten implementation items feed R03, the final P0 check. A green workflow alone is insufficient evidence of complete data. Keep strict conformance failures publishable and block incomplete or errored reports.

**Days 15–30** target the 0.4 release. Test the candidate from a clean wheel, build a site, resolve sample model links, compare CLI and MCP responses, and run Action mocks. Record the candidate SHA, checks and deferred work in R03. The maintainer releases that exact candidate in R04 after approval. Re-run R03 if the candidate changes.

Aim to include lookup-only MCP, client instructions, the registry manifest and a fresh snapshot. If any slip, name the gap in the release notes. Keep registry publication dependent on the released distribution actually supporting the tested command. Do not promote model-specific support on unverified evidence.

**Days 31–60** pilot the Action and pytest plugin with willing projects, investigate Ollama coverage and prioritize pin updates. Start manifests before cross-version comparisons. Keep each engine update separate. Review active upstream fixes as opportunities arise.

**Days 61–90** test comparable release diffs and measure repeat use. Choose the next adapter or integration from observed friction. Leave hosted MCP, editor plugins, provider observations and development columns at the decision stage until their backlog criteria are met.

## Verification by work area

Run from a checkout after `uv sync`. These are focused checks. The [contributor checks](../AGENTS.md#setup-and-the-commands-that-matter) still apply before submitting a PR.

| Area | Focused check | Evidence beyond unit tests |
|---|---|---|
| E, D, site | `uv run pytest -q tests/site tests/core/test_cli.py` | Build with `uv run canitoolcall matrix --results results/2026-11-15 --out site/_build`. Exercise old data and a digest-matching current run separately. Check model and family links. |
| N, V | `uv run pytest -q tests/core/test_runner.py tests/core/test_replay_report.py tests/test_verify_upstream_pr.py tests/core/test_compiled*.py` | Simulate missing or corrupt reports offline. For PR verification include base and head SHAs, diff, real denominator and any missing environment. |
| P, A, I | `uv run pytest -q tests/probe` | Test clean client startup and structured lookup with a local matrix. Use mock servers for protocol and redaction tests. |
| C, fixtures | `uv run canitoolcall validate` and `uv run pytest -q tests/adapters tests/core/test_fixture_generators.py` | Prepare the corresponding engine and cache before offline replay. Count executed engine tests separately from skips. Include changed IDs and causes. |
| R, snapshots | `uv run pytest -q tests/core/test_results_snapshot.py` and `uv run python scripts/check_release.py` | Follow [publishing](PUBLISHING.md) and the [release workflow](../.github/workflows/release.yml). Check the artifact version against the tag. |
| T, live pilots | See [probe usage](../README.md#probe-a-live-server) | Obtain the operator's target and approval for real requests. Record runtime, model, API and date. Review and sanitize evidence before sharing. |

## How we will measure adoption

These are proposed targets. Count an independent project once, using public workflow links or voluntary confirmations. Keep credentials, private URLs, prompts and raw responses out of the record. No telemetry.

| Review | Target | Decision |
|---|---|---|
| Day 14 | Four of five newcomers identify pin, evidence scope and a next step in under two minutes. | Fix the first point of confusion before wider promotion. |
| Day 30 | At least eight of ten agent tasks return a correct answer with evidence. Zero invented support claims or unauthorized probes. Three independent users describe a concrete decision or diagnosis. | Revisit tool instructions or result scope for any misleading answer. |
| Day 60 | Two independent projects each run an integration on two dates. | Investigate installation and CI friction before adding clients. |
| Day 90 | Three repeat integrations, five documented decisions or diagnoses and one upstream fix verified in a release. | Expand the highest-value workflow or revisit the unmet need. |

Review new regressions, stale pins, untriaged cases and blocked pilots weekly. Track a public link or voluntary confirmation, date, scenario, action taken and repeat date. Keep PR verification, upstream merge and release verification distinct.
