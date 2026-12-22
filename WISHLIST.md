# CanIToolCall work backlog

Updated 2026-12-22. Use the [roadmap](docs/ROADMAP.md) for the evidence behind the priorities, release gates and pilot targets. This file is the task list for humans and coding agents. IDs are stable and separate from GitHub issue numbers.

[Evidence](#evidence-and-lookup) · [CI](#publication-and-reproducibility) · [Probe](#live-probe-and-report-handling) · [Agents](#agents-and-distribution) · [Release](#release-documentation-and-triage) · [Adoption](#adoption-and-repeat-use) · [Engines](#engine-work-and-upstream-fixes) · [Recipes](#runtime-recipes) · [Decisions](#decisions-before-implementation)

## Wave 5 review and release handoff

[Wave 4](https://github.com/redd34/canitoolcall/pull/85) merged. Use its minimal reports for shared diagnostics. The next review covers discovery, client access and release checks in one PR.

| Item | Owner | What to verify |
|---|---|---|
| R01 · [Six-engine snapshot](results/2026-12-17/README.md) | Release | Compare the uncompressed checksums and validate the complete nightly against its fixture digest. |
| E08 · Model search | Site | Try a shared-only result and an unsupported result. Reload a scenario link, follow the fixture and try the directory with JavaScript off. |
| A02 · [Registry metadata](docs/mcp-registry.md) | Packaging | Check the ownership marker and lookup-only arguments. The staged version must match the final wheel before submission. |
| A05 · [Agent clients](docs/agent-clients.md) | Integrations | Repeat the ten local checks and verify that removing the registration leaves other tools intact. |
| I03 · [Loopback pilot](docs/github-action.md#loopback-pilot) | CI | Compare the before and after summaries. Keep this pilot on mocks only. |
| R03 · [Candidate rehearsal](docs/PUBLISHING.md#candidate-rehearsal) | Release | Test one committed SHA and record any P0 blockers. Recheck the exact versioned candidate before publishing. |

[0.4.0](docs/release-notes/v0.4.0.md) was published on 2026-12-21 (R04) and verified on PyPI. The Registry entry (A03) was published on 2026-12-22. Next: the December failure triage (R02), which the release deferred.

## How to delegate

1. Pick a row. **After** lists prerequisite IDs. A dash means no code dependency. Check linked issues and PRs for existing work, especially [#66](https://github.com/redd34/canitoolcall/pull/66). Assign one person to the ID in your tracker. A suggested role is not an assignment.
2. Give the assignee the row, [contribution guide](CONTRIBUTING.md) and [agent guide](AGENTS.md). Include an agreed engine, version or test environment when needed. Keep unrelated changes in separate PRs. Split large items by adapter or interface.
3. Ask for the deliverable in **Done when**, checks run, exact revisions, remaining gaps and any AI assistance. For replays include fixture IDs, supported and unsupported counts, and any harness errors. Use the [verification guide](docs/ROADMAP.md#verification-by-work-area).
4. Close the row with a PR or evidence link. If blocked, record the missing input. Never invent a result or change an expected parse to get a pass.

A row marked *landed* links the PR that delivered it. Reopen it with the gap named if a **Done when** clause turns out to be unmet.

**P0** blocks the proposed 0.4 release. **P1** is the next product or adoption work. **P2** is follow-up work. **Hold** needs a decision before implementation. Sizes estimate effort for one contributor with setup available. S is a few hours, M roughly a day, L several days. Live runs require a named, authorized endpoint. Maintainers handle publication and external outreach. Preparing a patch or draft does not include sending it.

**First parallel assignments** — E01 (data), N01 (CI), P01 (probe), A01 (MCP), D01 (documentation) and I01 (engine integration). Coordinate shared files before starting additional work.

## Evidence and lookup

Start in [fixtures.py](src/canitoolcall/fixtures.py), [matrix.py](src/canitoolcall/matrix.py), [matrix schema](spec/matrix.schema.json), [lookup.py](src/canitoolcall/lookup.py) and the [site templates](site/templates/).

| ID | Work item | Priority | Role | Size | After | Done when |
|---|---|---|---|---|---|---|
| E01 | Distinguish direct and shared evidence · landed in [#71](https://github.com/redd34/canitoolcall/pull/71) | P0 | Data | M | — | Add compatible, versioned fields for reference IDs and counts by evidence basis. Test direct, shared, mixed, unscored and missing metadata. Keep existing aggregate semantics. Devstral Small 2 on Ollama must show zero direct scored cases in the audited run. |
| E02 | Guard historical attribution · landed in [#78](https://github.com/redd34/canitoolcall/pull/78) | P0 | Data | M | E01 | Compare the run digest with the correct selected corpus. Suppress unverified model attribution on mismatch and signal it in HTML and JSON. Test old snapshots, partial selections and changed fixtures with reused IDs. |
| E03 | Generate model evidence pages · landed in [#83](https://github.com/redd34/canitoolcall/pull/83) | P0 | Site | L | E02 | Generate a stable model destination per engine and pin with date, scope, direct and shared counts, reasons and matching fixture links. Keep family URLs working. DeepSeek-V3.2 on Ollama must not inherit the family pass. |
| E04 | Align CLI and MCP answers · landed in [#83](https://github.com/redd34/canitoolcall/pull/83) | P0 | CLI | M | E03 | Return the same scope, evidence basis, counts, version, date and matching URL in CLI JSON and MCP. Explain shared or unknown evidence in text. Test old schema fallback, shared-only passes and every generated link against its row. |
| E05 | Explain missing coverage · landed in [#90](https://github.com/redd34/canitoolcall/pull/90) | P1 | Adapters | M | E01 | Define reason codes for missing parser, unmapped adapter route, unavailable assets and unsupported replay assumptions. Preserve the raw reason and unknown fallback. Test a real example of each across reports and lookup. |
| E06 | Resolve common engine and model names · landed in [#96](https://github.com/redd34/canitoolcall/pull/96) | P1 | CLI | M | E04 | Accept llama.cpp and mlx-lm aliases. Show candidates for ambiguous model names and refuse guesses about runtime tags or quantizations. Cover CLI and MCP. |
| E07 | Expose scenario and mode breakdowns · landed in [#83](https://github.com/redd34/canitoolcall/pull/83) | P1 | Data | L | E02 | Group fixture checks by scenario, non-streaming, realistic streaming and cross-mode checks. Separate recovery cases, synthetic stress and skipped strategies. Test denominators and preserve the strict verdict. |
| E08 | Build the model-first landing page · landed in [#86](https://github.com/redd34/canitoolcall/pull/86) | P1 | Site | L | E04, E07 | Offer model and engine search, scenario selection, tested pin, coverage, relevant failure, copyable command and shareable link. Preserve the full grid, keyboard access and usable HTML without JavaScript. |
| E09 | Make badges and embeds scope-aware · landed in [#88](https://github.com/redd34/canitoolcall/pull/88) | P1 | Site | M | E03 | Show tested coverage and basis alongside an embeddable result. Provide a model-specific snippet pointing to the matching page. Preserve existing badge URLs, document changes and test unsupported and mixed rows. |
| E10 | Publish a lightweight static index | P2 | Data | M | E04, N03 | Provide versioned model and engine indexes with links to immutable details. Test compatibility with existing matrix readers, bounded downloads and safe relative paths. |

## Publication and reproducibility

Start in [nightly.yml](.github/workflows/nightly.yml), [runner.py](src/canitoolcall/runner.py), [replay_report.py](scripts/replay_report.py) and the [verification scripts](scripts/).

| ID | Work item | Priority | Role | Size | After | Done when |
|---|---|---|---|---|---|---|
| N01 | Validate a nightly before promotion · landed in [#73](https://github.com/redd34/canitoolcall/pull/73) | P0 | CI | L | — | Check the expected engine list, explicit optional skips, unique and complete fixture IDs, matching digests and zero harness errors. Simulate missing, duplicate, errored and mismatched reports. Accept genuine parser failures. |
| N02 | Preserve the last complete site · landed in [#77](https://github.com/redd34/canitoolcall/pull/77) | P0 | CI | M | N01 | Wire validation before deployment. A partial run retains diagnostics and reports the failed stage in the job summary without replacing the last good site, badges or timestamps. Exercise both outcomes in a dry run. |
| N03 | Give each replay a durable identity · landed in [#91](https://github.com/redd34/canitoolcall/pull/91) | P1 | Data | L | N01 | Store suite SHA, engine revision, release or development track, environment and dependency fingerprint, fixture and family digests, selected IDs, check policy and strategies. Retain separate runs sharing a package version and read old reports safely. |
| N04 | Run engine tests in warm jobs · landed in [#95](https://github.com/redd34/canitoolcall/pull/95) | P1 | CI | M | N02 | Run matching engine-marked pytest cases after setup and prefetch, offline. Record executed and skipped counts and detect an unexpected zero. Exercise one targeted adapter change before broad rollout. |
| N05 | Unify upstream comparison rules · landed in [#81](https://github.com/redd34/canitoolcall/pull/81) | P1 | Verification | M | — | Both verifiers validate against the expected selection, surface changed support and reject harness errors as evidence of a fix. Test omissions on both sides, error-to-pass, coverage changes, real fixes and regressions. |
| N06 | Isolate Python PR verification · landed in [#92](https://github.com/redd34/canitoolcall/pull/92) and [#103](https://github.com/redd34/canitoolcall/pull/103) | P1 | Verification | L | N05 | Apply overlays in disposable workspaces. Distinguish deleted files from download failures, retain base and head SHAs, label hybrid builds and verify the installed engine is unchanged after cancellation. |
| N07 | Compare release runs | P2 | Data | L | N03, N05 | Compare only compatible runs by fixture ID. Show added and lost coverage, changed scenarios, policy or configuration differences and explicit reasons for incomparable results. Keep historical links stable. |
| N08 | Separate aggregation from rendering | P2 | Data | M | E07, N03 | Extract shared aggregation and serialization from site rendering. Test equivalence of statuses, counts, schema, links and badges on identical inputs. Preserve stdlib-only worker imports. |
| N09 | Surface freshness and failed attempts · code landed in [#101](https://github.com/redd34/canitoolcall/pull/101); the nightly does not record failed attempts yet | P1 | CI | M | N02, N03 | Expose last attempted and last successfully tested times separately, plus stale or unavailable status for each engine. A failed attempt never refreshes old evidence. |

## Live probe and report handling

Start in [probe.py](src/canitoolcall/probe.py), [checks.py](src/canitoolcall/checks.py), [mcp_server.py](src/canitoolcall/mcp_server.py), [action.yml](action.yml) and [probe tests](tests/probe/). Use mocks in tests.

| ID | Work item | Priority | Role | Size | After | Done when |
|---|---|---|---|---|---|---|
| P01 | Align strict JSON decoding · landed in [#72](https://github.com/redd34/canitoolcall/pull/72) | P0 | Probe | M | — | Reuse strict argument decoding across replay and probe. Reject duplicate keys including nested duplicates, non-finite numbers, malformed JSON and non-object arguments. Preserve valid empty objects. Test both APIs and modes. |
| P02 | Tighten built-in scenario expectations · landed in [#79](https://github.com/redd34/canitoolcall/pull/79) | P0 | Probe | M | P01 | Require exact call counts where specified. Catch two calls in single-call and Paris twice instead of Paris and Tokyo. Test legitimate reorderings where allowed. Label stream comparison as structural and distinguish value mismatches from transport errors. |
| P03 | Sanitize reports consistently · landed in [#80](https://github.com/redd34/canitoolcall/pull/80) | P0 | Security | M | — | Share final report redaction across CLI text and JSON, MCP and Action summaries. Test echoed dummy keys, encoded forms, errors and success payloads. Preserve MCP target restrictions and avoid logging secrets. |
| P04 | Make shareable reports minimal · landed in [#85](https://github.com/redd34/canitoolcall/pull/85) | P0 | CI | M | P03 | Provide a documented summary with scenario IDs, outcomes and counts. Exclude endpoint paths, raw replies, reasoning, arguments and free-form error text from shared artifacts by default. Keep detailed local output opt-in and test the Action upload path. |
| P05 | Verify a real follow-up sequence · landed in [#93](https://github.com/redd34/canitoolcall/pull/93) | P1 | Probe | L | P02 | Check unique call IDs and correlate a follow-up with the ID actually received. Use inert scripted results, execute no model-requested tools, document request counts and test both API shapes. |
| P06 | Add Responses support to MCP probe · landed in [#100](https://github.com/redd34/canitoolcall/pull/100) | P2 | MCP | M | A01, P04 | Add explicit API selection with Chat Completions as default. Test request budgets, cancellation, refusals, redaction and parity with CLI outcomes for each supported mode. |
| P07 | Separate probe responsibilities | P2 | Probe | L | P04, P05, P06 | Extract transport, protocol decoding, scenario judgment and reporting behind stable imports. Run existing protocol, deadline, redaction and Action tests unchanged where behavior is unchanged. |

## Agents and distribution

Start in [MCP server](src/canitoolcall/mcp_server.py), [CLI](src/canitoolcall/cli.py), [package metadata](pyproject.toml) and [llms.txt](llms.txt).

| ID | Work item | Priority | Role | Size | After | Done when |
|---|---|---|---|---|---|---|
| A01 | Add lookup-only MCP startup · landed in [#76](https://github.com/redd34/canitoolcall/pull/76) | P1 | MCP | M | — | Omit probe registration entirely in an explicit read-only mode. Test initialization, three read tools, direct rejection of probe calls and compatibility with existing operator-configured startup. Document the mode only when available. |
| A02 | Prepare registry metadata · landed in [#86](https://github.com/redd34/canitoolcall/pull/86) | P1 | Packaging | M | A01, E04 | Prepare server.json and matching PyPI README ownership marker for `io.github.redd34/canitoolcall`. Validate against the [registry rules](https://modelcontextprotocol.io/registry/package-types). Demonstrate a clean install with the optional MCP dependency and lookup-only startup. Evaluate a wrapper package only if needed. |
| A03 | Publish and verify registry entry · 0.4.0 published and listed 2026-12-22 | P1 | Maintainer | S | A02, R04 | After explicit registry approval, publish the matching manifest for the released version. Verify public search, exact client install, tool list and one cited lookup. Record version and rollback instructions. |
| A04 | Write a portable diagnostic skill · landed in [#85](https://github.com/redd34/canitoolcall/pull/85) | P1 | Agents | M | E04, A01 | Supply SKILL.md with triggers for local tool failures, version matching, scope, one cited example and safe next steps. Include a static JSON fallback. Never guess an endpoint, send credentials or post a report. |
| A05 | Test Codex and Claude Code setup · landed in [#86](https://github.com/redd34/canitoolcall/pull/86) | P1 | Agents | M | A04 | Document tested installation, removal and prompts in both clients. Run ten cases including unknown model, version mismatch, shared evidence, unsupported path and a refused probe. Record client versions, results and gaps. |
| A06 | Improve agent discovery | P1 | Docs | S | A05, R04 | Point README, PyPI description, llms.txt, site and repository metadata to released install instructions. Check links from a fresh checkout and verify no unreleased command is advertised. |

## Release, documentation and triage

Use the [November snapshot](results/2026-11-15/README.md), [publishing guide](docs/PUBLISHING.md) and [release workflow](.github/workflows/release.yml). Keep historical results tied to their original inputs.

| ID | Work item | Priority | Role | Size | After | Done when |
|---|---|---|---|---|---|---|
| D01 | Write the Gemma 4 streaming walkthrough · landed in [#75](https://github.com/redd34/canitoolcall/pull/75) | P1 | Docs | S | — | Show the exact Gemma parallel fixture, tested pin, raw output, non-streaming and streaming results, single-case command and next diagnostic check. Link the dated run and distinguish observation from confirmed cause. |
| D02 | Draft two troubleshooting pages · landed in [#82](https://github.com/redd34/canitoolcall/pull/82) | P1 | Docs | M | D01 | Document malformed arguments and lost calls after reasoning using sourced cases or user reports. Include affected configuration, evidence scope and one reproduction each. Leave missing evidence explicit. |
| D03 | Generate coverage facts from a run · landed in [#97](https://github.com/redd34/canitoolcall/pull/97) | P1 | Tooling | M | N03 | Generate dated counts, engine pins and snapshot links for docs and site metadata from one manifest. Fail a drift test on stale counts. Preserve historical release notes. |
| D04 | Consolidate release instructions · landed in [#89](https://github.com/redd34/canitoolcall/pull/89) | P1 | Release | S | — | Make [publishing](docs/PUBLISHING.md) the current procedure. Label historical material in [the original checklist](RELEASE_CHECKLIST.md). Cover tag, wheel, Action pin, Pages, registry if applicable and rollback. |
| D05 | Resolve historical SGLang triage [#24](https://github.com/redd34/canitoolcall/issues/24) · landed in [#102](https://github.com/redd34/canitoolcall/pull/102) | P1 | Triage | M | — | Classify the 14 remaining November cases in `sglang-other` with summaries and repro commands. Regenerate triage byte for byte and run snapshot tests. Keep separate from newer pins. |
| D06 | Resolve remaining historical cases | P2 | Triage | M | D05 | Review November’s seven llama.cpp and six Ollama untriaged cases, one engine per PR. Record evidence, unresolved questions and regenerated output without reclassifying newer runs. |
| R01 | Capture a six-engine snapshot · landed in [#86](https://github.com/redd34/canitoolcall/pull/86) | P1 | Release | M | N02, E04 | Archive the complete reports from one accepted run with exact source, fixture digest, platforms, pins and reproduction commands. Verify the files against originals. Do not mix nights. |
| R02 | Refresh triage and release notes | P1 | Triage | L | R01 | Review changed failures and separate confirmed bugs, policy differences, harness issues and pending work. Link repros, test every failing case is accounted for once, and update dated README and changelog facts. |
| R03 | Validate the 0.4 release candidate · rehearsal script in [#86](https://github.com/redd34/canitoolcall/pull/86); candidate run recorded in [#106](https://github.com/redd34/canitoolcall/pull/106) | P0 | Release | M | E04, N02, P02, P04 | Run the [release checks](docs/ROADMAP.md#release-decision) on one candidate. Verify clean wheel install, bundled data, site, CLI, MCP, Action mocks and backward-compatible readers. Record any deferred P1s and hold release on open P0s. |
| R04 | Publish 0.4 and verify · 0.4.0 published 2026-12-21 ([release](https://github.com/redd34/canitoolcall/releases/tag/v0.4.0)); PyPI, `v0` and Pages verified | P1 | Maintainer | S | R03 | With approval, release the tested SHA. Verify tag, PyPI version, Action version, public lookup and Pages. If registry launch is included, merge A02 before R03 and publish A03 only after PyPI. |

## Adoption and repeat use

Prepare examples locally first. Arrange pilots with willing operators. Collect only public links or voluntary, reviewed feedback. The [pilot targets](docs/ROADMAP.md#how-we-will-measure-adoption) are goals.

| ID | Work item | Priority | Role | Size | After | Done when |
|---|---|---|---|---|---|---|
| I01 | Prepare a pytest integration [#28](https://github.com/redd34/canitoolcall/issues/28) · landed in [#74](https://github.com/redd34/canitoolcall/pull/74) | P1 | Integration | M | — | Prepare, without submitting upstream, a patch for one real engine and family using the [plugin](src/canitoolcall/pytest_plugin.py). Demonstrate passing and failing cases, deterministic streaming, fixture IDs and runtime cost. |
| I02 | Pilot the pytest patch | P1 | Maintainer | M | I01 | An independent maintainer runs the patch twice on separate revisions. Record setup friction, cases selected, results and decision to keep or drop it. |
| I03 | Pilot the GitHub Action · loopback rehearsal on mocks in [#86](https://github.com/redd34/canitoolcall/pull/86); the pilot with a runtime owner is open | P1 | Integration | M | P04 | With a willing runtime owner, run the [Action](docs/github-action.md) before and after an upgrade. Start advisory, use a named endpoint and sanitized artifacts. Record runtime, model, API, pin and two outcomes. |
| I04 | Design regression-only CI | P2 | CI | L | I03, N07 | Let teams choose required scenarios and compare compatible baselines. Test known failures, newly broken scenarios, lost coverage, flaky generations and infrastructure errors separately. |
| I05 | Test first-use comprehension | P1 | Research | M | E04, D01 | Observe five volunteers finding an answer. Record time and whether each identifies the pin, scope and next step. Document friction and propose the first fix. Repeat after E08. |
| I06 | Add optional mismatch reporting · landed in [#98](https://github.com/redd34/canitoolcall/pull/98) | P1 | Site | M | E03, P04 | Provide a user-reviewed issue draft with public case ID, scope, pin and date. Include no private URL or raw output. No automatic submission or telemetry. |
| I07 | Prepare a client integration example · landed in [#94](https://github.com/redd34/canitoolcall/pull/94) | P1 | Integration | M | E04 | Demonstrate one agent framework or local client consuming JSON and linking evidence in a diagnostic. Handle unsupported and unknown models. Prepare a reviewable example and draft outreach for maintainer review. |
| I08 | Track repeat adoption | P1 | Maintainer | S | — | Keep a dated record of consenting pilots, public integration links, repeated runs, documented decisions and verified releases. Review weekly and record continue, change or stop decisions at days 30, 60 and 90. |
| I09 | Prepare release outreach | P1 | Docs | S | D01, R03 | Draft one short technical announcement and one maintainer example linking the tested command, evidence and feedback route. Check upstream contribution policies and leave posting to a maintainer. |

## Engine work and upstream fixes

For each pin update check the current upstream release, change one engine per PR, update setup, adapter and documentation, and compare the same corpus before and after. Record exact source, status changes and causes. The baseline pins are in the [README](README.md#families-and-engines).

| ID | Work item | Priority | Role | Size | After | Done when |
|---|---|---|---|---|---|---|
| C01 | Refresh the Ollama pin | P1 | Go | M | — | Rebuild the Go harness, replay the corpus, explain the diff and inventory the remaining legacy template cases at the new pin. |
| C02 | Cover the Ollama legacy route [#8](https://github.com/redd34/canitoolcall/issues/8) | P1 | Go | L | C01 | Identify how the pin selects its native template parser, replay eligible cases through that code and document unsupported leftovers. Preserve built-in parser results and test route selection. |
| C03 | Refresh the llama.cpp pin | P1 | C++ | L | — | Rebuild harness and vocab-only assets. Explain the full diff and check converter compatibility with Ollama before merging. Coordinate shared assets with C01. |
| C04 | Refresh the vLLM pin · landed in [#104](https://github.com/redd34/canitoolcall/pull/104) | P1 | Python | M | — | Verify parser names, detokenization and serving entry points. Record the full replay diff, changed dependencies and tests. |
| C05 | Wire Nemotron on mlx-lm · landed in [#99](https://github.com/redd34/canitoolcall/pull/99) | P1 | Python | M | — | Check actual parser selection for the pinned templates and replay all 33 [Nemotron fixtures](docs/formats/nemotron.md). Document observed behavior or a concrete unsupported reason. |
| C06 | Review MiniMax M3 [#4](https://github.com/redd34/canitoolcall/issues/4) | P1 | Fixtures | M | — | Review existing [PR #66](https://github.com/redd34/canitoolcall/pull/66) before starting new work. Verify M3 and M3.1-Flash provenance, regeneration, format boundaries, license, parser mapping and supported replays. |
| C07 | Check MiniMax on llama.cpp | P2 | C++ | M | C03 | Test the available MiniMax formats with the engine’s parser, record results by sub-format and document any missing asset or mapping. |
| C08 | Check MiniMax on Ollama | P2 | Go | M | C01 | Confirm which native route applies per available sub-format and replay it. Link remaining legacy gaps to C02. |
| C09 | Source a Llama 4 template [#6](https://github.com/redd34/canitoolcall/issues/6) | P2 | Fixtures | M | C03 | Establish an authoritative, redistributable template and pinned provenance. Verify llama.cpp replay or leave the unsupported reason in place with the blocker. |
| C10 | Finish ignored-stop handling [#9](https://github.com/redd34/canitoolcall/issues/9) | P1 | Spec | M | — | Audit what remains after [#38](https://github.com/redd34/canitoolcall/pull/38). Test finish metadata, ignored-stop scope and truthful skips on each relevant path. Keep unsupported cases out of scoring. |
| C11 | Validate native Windows | P2 | QA | M | — | On a real Windows host run core tests, engine discovery and a replay using a native engine environment. Record Python, paths, skips and remaining POSIX requirements. |
| C12 | Add a vLLM Rust frontend engine [#84](https://github.com/redd34/canitoolcall/issues/84) | P1 | Rust | L | — | Review the contributor's `vllm_rust` adapter PR. It runs the `vllm-rs` binary from the released wheel with recorded token IDs and no model. Linux only is accepted. Check the adapter contract, nightly setup on Ubuntu and the replay counts against the Python frontend. |
| V01 | Verify vLLM PR 58829 [#16](https://github.com/redd34/canitoolcall/issues/16) | P1 | Verification | M | — | Check the PR state, replay the llama family and prepare a report with both SHAs, OS, counts, unsupported split, changed IDs and limitations. Reject errored comparisons. |
| V02 | Exercise llama.cpp verification [#22](https://github.com/redd34/canitoolcall/issues/22) | P1 | C++ | L | — | Use the [compiled verifier](docs/compiled-verification.md) on a real parser PR and matching vocab-only assets. Record base and head, actual denominator and proof the pinned setup was preserved. |
| V03 | Recheck the Ollama regression [#37](https://github.com/redd34/canitoolcall/issues/37) | P1 | Go | M | — | Check PR 18663 at the latest relevant revision against GLM, including the missing-last-close case. Record changes and any remaining regression. |
| V04 | Verify a fix in a released engine | P1 | Verification | M | — | Pick a tracked report with a released fix candidate. Replay the identical case before and after, separate PR, merge and release status, and document configuration and remaining gaps. Record an unconfirmed outcome honestly. |

## Runtime recipes

Each row is independently assignable and needs a willing operator. Follow the [probe guide](README.md#probe-a-live-server). Capture exact runtime version, model, API, command, date and sanitized outcome. Document failures as observed. No automated tests against real providers. Use a separate page per runtime.

| ID | Work item | Priority | Role | Size | After | Done when |
|---|---|---|---|---|---|---|
| T01 | LM Studio recipe | P1 | Operator | S | — | Verify the OpenAI-compatible listener and a model ID from that installation. |
| T02 | mlx-lm recipe | P1 | Operator | S | — | Document hardware and server invocation and distinguish it from offline mlx-lm replay. |
| T03 | llama-cpp-python recipe | P2 | Operator | S | — | Include the chat format, template and server package version. |
| T04 | KoboldCpp recipe | P2 | Operator | S | — | Verify the actual API path and limitations of streaming and tool choice. |
| T05 | Jan recipe | P2 | Operator | S | — | Verify the local server configuration and how to find its exposed model ID. |
| T06 | TabbyAPI recipe | P2 | Operator | S | — | Verify the chosen model and tool format without exposing credentials. |
| T07 | Validate one hosted recipe | P2 | Operator | S | — | With explicit endpoint and cost authorization, check one [documented provider](docs/probing-providers.md) command and prepare a sanitized observation. [#26](https://github.com/redd34/canitoolcall/issues/26) is closed. |

## Decisions before implementation

| ID | Work item | Priority | Role | Size | After | Done when |
|---|---|---|---|---|---|---|
| H01 | Pilot upstream main builds [#25](https://github.com/redd34/canitoolcall/issues/25) | Hold | CI | L | N03, N04 | Review the [design](docs/DESIGN-main-branch-columns.md). If approved, start with one manually dispatched, isolated SHA build and uploaded measurements. Keep release columns unchanged pending review. |
| H02 | Decide on provider observations | Hold | Maintainer | M | P04, T07 | Revisit the [proposal](docs/DESIGN-provider-matrix.md) only with willing contributors. Decide on consent, redaction, comparability and review capacity. Keep any pilot separate from parser scores. [#27](https://github.com/redd34/canitoolcall/issues/27) is closed. |
| H03 | Assess hosted MCP demand | Hold | Maintainer | S | A05, I08 | Document multiple independent clients blocked by stdio before proposing a read-only service. Estimate cost and maintenance, and keep live probes local. |
| H04 | Assess editor plugin demand | Hold | Maintainer | S | I07, I08 | Identify a repeated workflow that the skill, MCP and static lookup cannot serve. Decide whether to prototype one client integration or defer. |

## Other ways to help

[Report a surprising result](https://github.com/redd34/canitoolcall/issues/new/choose) with a public fixture ID or sanitized example, suggest a missing model with a format source, or tell us which cell informed a decision. You can also [star or watch the repository](https://github.com/redd34/canitoolcall) to follow releases.
