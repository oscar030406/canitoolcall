# Run a live probe in GitHub Actions

The [composite Action](../action.yml) runs [`canitoolcall probe`](../README.md#probe-a-live-server) against an OpenAI-compatible server your job starts or can reach. It installs uv with a pinned `astral-sh/setup-uv` revision, then runs the selected CLI with `uvx`. For offline parser tests, see the [pytest plugin](../README.md#for-engine-maintainers-vendor-the-fixtures).

> **Check your Action revision.** Since 0.4.0 the Action publishes only a [probe summary](../spec/README.md#probe-summary-json), whichever CLI version it runs. The older Action at `@v0.3.0` can upload detailed reports. The moving `@v0` tag follows releases. Pin a reviewed Action commit with `uses: redd34/canitoolcall@<40-character SHA>` to select its behavior. The `version` and `package` inputs select the CLI only.

## What the Action publishes

With or without an API key, the Action captures the CLI's detailed JSON in memory. The file on disk and the optional workflow artifact contain only `schema_version`, counts by status and one row per check with `scenario_id`, `api`, `stream`, `check` and `status`. The Markdown job summary shows counts, exit code and a results table. A completed probe's raw CLI table stays out of the step log. The Action omits the model, endpoint, timestamps, replies, reasoning, tool arguments, warnings and diagnostic text from both summaries.

| `exit-code` | Meaning | `report` output |
|---|---|---|
| `0` | No failed or errored checks. Warnings do not fail a run. | Path to the new summary JSON |
| `1` | At least one check failed or errored. | Path to the new summary JSON |
| `2` | Setup, usage, connectivity, report validation or write failure. | Empty. No artifact is uploaded. |

A failed install with no report counts as setup failure even if `uvx` exits 1. On failure without a report, the Action leaves any previous file untouched. Read the step's `report` output to find this run's result. Check the step log for installation, connection or argument errors.

For details, rerun the probe locally with `--json private-report.json` and keep that file private. Use `--summary-json summary.json` with the CLI from this checkout to produce a summary for sharing. Review results before sharing them, including any paths and artifact names you chose.

## Inputs

| Input | Default | Meaning |
|---|---|---|
| `base-url` | (required) | API root of the server, e.g. `http://localhost:11434/v1` |
| `model` | (required) | model name sent in each request |
| `api-key-env` | `""` | the **name** of the environment variable that holds the API key, never the key. Set the variable from a secret in the step's `env:`. Empty uses canitoolcall's default, `CANITOOLCALL_API_KEY`; an unset variable means no key is sent. |
| `args` | `""` | extra `probe` arguments, split on whitespace with no shell quoting, e.g. `--no-stream --timeout 120` |
| `version` | the current release (`0.4.0`) | canitoolcall release installed from PyPI |
| `package` | `""` | install this instead of `canitoolcall==<version>` (passed to `uvx --from`), e.g. a checkout path or a git URL |
| `json-report` | `canitoolcall-probe.json` | Relative path for the summary in an existing directory. Each component must start with an ASCII letter, digit or underscore. Remaining characters can also include dots and hyphens. Use a `.json` suffix. No symlinks or glob patterns. |
| `artifact-name` | `canitoolcall-probe` | Name of the uploaded summary artifact. An empty string skips upload. |

Give each step a distinct `json-report` and `artifact-name`, for example `probe-qwen3.json` and `probe-qwen3`. A new validated summary replaces the previous file atomically. The Action reserves `--json` and `--summary-json` and rejects both in `args`.

## Version tags

`@v0` is a moving tag. A maintainer moves it to each new release after that release is on PyPI (see [the release procedure](PUBLISHING.md#6-update-the-github-action)). `@v0` users get the new Action, including its default `version`, at that moment. Release tags such as `@v0.3.0` are not moved. A full commit SHA is the strictest pin.

## Keys

The action never takes a key as an input. Put the key in a secret, expose it to the step under a variable name, and pass that name:

```yaml
      - uses: redd34/canitoolcall@v0
        env:
          PROVIDER_KEY: ${{ secrets.PROVIDER_KEY }}
        with:
          base-url: https://api.example.com/v1
          model: some-model
          api-key-env: PROVIDER_KEY
```

The Action rejects `--api-key-env` in `args` to keep the probe and the filter on the same credential. When setup fails before a report is available, the Action filters the configured key from CLI errors, including trimmed echoes, common header forms, URL encoding and base64. Very short placeholders can mask ordinary text. The filter cannot reliably recognise arbitrary fragments or transformations. Use a long, unique key, trusted packages and trusted servers. Job logs and workflow inputs can still reveal endpoint and model names. Keep secrets out of those inputs.

The probe sends the key only in the `Authorization` header, only to `base-url`, and does not follow redirects. It refuses to send a key over plain `http://` to a host other than localhost unless you add `--allow-insecure` to `args`. The action passes inputs to its shell steps through environment variables, never by pasting them into the script, and it wraps the probe's output in `::stop-commands::` so text quoted from the server cannot act as a workflow command. An `api-key-env` that is not a valid variable name (for example, a key pasted by mistake) fails with exit code 2 without being printed.

## Example: probe Ollama in the job

> **Untested.** This workflow has not been run. It is an illustration of starting a server inside the job: the commands come from Ollama's [Linux install docs](https://github.com/ollama/ollama/blob/v0.40.16/docs/linux.mdx) and its [OpenAI compatibility docs](https://github.com/ollama/ollama/blob/v0.40.16/docs/api/openai-compatibility.mdx) (base URL `http://localhost:11434/v1`), and `OLLAMA_VERSION` is read by [`install.sh`](https://ollama.com/install.sh). `v0.40.16` was Ollama's latest release on 2026-11-19, and `qwen3:0.6b` is listed in the [Ollama library](https://ollama.com/library/qwen3/tags). Pulling the model downloads its weights (several hundred MB) on the runner, and a CPU runner answers slowly, hence the longer timeout. Please report back if you run it.

```yaml
name: tool-calling probe

on:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  probe:
    runs-on: ubuntu-24.04
    timeout-minutes: 60
    steps:
      - name: install and start Ollama
        env:
          OLLAMA_VERSION: 0.40.16
        run: |
          curl -fsSL https://ollama.com/install.sh | sh
          for _ in $(seq 60); do curl -fsS http://localhost:11434/api/version && break; sleep 1; done
          ollama pull qwen3:0.6b

      - uses: redd34/canitoolcall@v0   # or a full commit SHA, see "Version tags" above
        with:
          base-url: http://localhost:11434/v1
          model: qwen3:0.6b
          args: --timeout 300 --concurrency 1
```

The same shape works for any server you can start in the job, such as `vllm serve` or `llama-server`, or for a server already reachable from the runner (pass `api-key-env` if it needs a key).

## The self-test

[`.github/workflows/action-selftest.yml`](../.github/workflows/action-selftest.yml) runs the action from this checkout (`uses: ./`) against the probe tests' mock OpenAI-compatible server, started on its own with [`scripts/probe_mock_server.py`](../scripts/probe_mock_server.py). The mock serves hand-written canned answers, not a model. The workflow checks that a conforming mock passes with the checkout (and, on pushes to `main` and manual runs, with the released version; pull requests skip that step because they may change the mock the release is tested against), that the key named by `api-key-env` reaches the server, that a mock that streams a tool-call delta without `index` fails with exit code `1`, that an invalid `api-key-env` fails with exit code `2`, and that an unreachable endpoint fails with exit code `2` and leaves any old report unpublished. It checks the summary fields for every successful and failing report. `tests/probe/test_github_action.py` also runs the action's shell steps locally with `bash` and checks the summary they write.

To try the mock yourself:

```sh
uv sync
uv run python scripts/probe_mock_server.py --port 8011 &
uv run canitoolcall probe --base-url http://127.0.0.1:8011/v1 --model mock-model --summary-json report.json
uv run python scripts/probe_summary.py report.json   # the Markdown the action writes to the job summary
```

## Loopback pilot

The mock pilot runs the Action shell steps twice against the same in-process test server on
`127.0.0.1`. It uses the checkout CLI, model label `mock-model` and the Chat Completions API.
The first response stream omits the tool-call index for `parallel-calls`. The second restores
it. Only that field changes between the two server configurations.

```sh
uv run --offline pytest -q tests/probe/test_github_action.py -k loopback_pilot
```

| Mock configuration | Pass | Fail | Error | Skip | Exit |
|---|---:|---:|---:|---:|---:|
| Before, missing index | 26 | 1 | 0 | 0 | 1 |
| After, index present | 27 | 0 | 0 | 0 | 0 |

The test compares every outcome by scenario, mode and check. The only changed verdict is the
streamed `parallel-calls` scenario. Both summaries must contain only the documented fields.
The local harness substitutes the checkout for the package installer and inspects the files
before upload. The [hosted self-test](../.github/workflows/action-selftest.yml) exercises the
actual installer and upload. These results cover scripted replies only. They establish no
model behavior or runtime upgrade outcome.
