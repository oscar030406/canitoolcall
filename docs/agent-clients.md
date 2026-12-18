# Ask Codex or Claude Code about a local matrix

Start with a lookup-only MCP server and a saved matrix. The server can answer questions about
recorded parser tests without contacting an inference endpoint. It does not register `probe`.
Your chat client may still send prompts, tool results and local file paths to its model provider.
Use public examples and keep private paths out of shared results.

## Build the local site

Run these commands at the root of this checkout in a POSIX shell. The first command installs
the dependencies, including the MCP SDK. Use the checkout for the unreleased lookup-only flag.

```sh
uv sync --frozen --extra mcp
uv run --offline canitoolcall matrix --results results/2026-12-17 --out site/_build
cli="$PWD/.venv/bin/canitoolcall"
matrix="$PWD/site/_build/matrix.json"
```

Keep the generated HTML beside `matrix.json` for working evidence links. Use absolute paths so
a client can start the same server from another directory. If you move this checkout, remove
the registration and add it again with the new paths.

## Register one client

Check for a name conflict before adding `canitoolcall-local`. Choose another name throughout
if it already exists. Run the Claude Code commands from the project where you want to use it.

**Codex** stores this registration in the current Codex profile.

```sh
codex mcp list --json
codex mcp add canitoolcall-local -- "$cli" mcp --lookup-only --matrix "$matrix"
codex mcp list --json
```

Look for an enabled stdio server with both flags. Listing the configuration alone does not
prove a tool can run.

**Claude Code** supports a local registration for this project.

```sh
claude mcp list
claude mcp add --scope local canitoolcall-local -- "$cli" mcp --lookup-only --matrix "$matrix"
claude mcp list
```

Look for `Connected`. Start a fresh client session and try the prompts below. For help
interpreting shared fixtures or missing results, see the [diagnostic skill](../skills/canitoolcall-diagnose/SKILL.md).

## Ten checks

These expectations apply to the [December 17, 2026 snapshot](../results/2026-12-17/README.md)
and matching checkout fixtures. Ollama was pinned to `7af39318` and SGLang to `1.0.0`.
For lookup answers, ask for the tested pin, date, scope and evidence link.

| Example prompt | Expected tool evidence |
|---|---|
| Which CanIToolCall tools are available? | Only `list_engines`, `list_families` and `lookup`. |
| Which family contains `deepseek-ai/DeepSeek-V3.2`? | The model appears under `deepseek`. |
| Is my SGLang 0.5.23 represented here? | The only SGLang pin is 1.0.0. It cannot establish behavior on 0.5.23. |
| What is the DeepSeek family coverage on Ollama? | The family has 12 passes and 77 unsupported cases. |
| How much direct evidence backs `deepseek-ai/DeepSeek-V3.1` on Ollama? | 12 direct passes. |
| Did Ollama replay `deepseek-ai/DeepSeek-V3.1-Terminus` directly? | All 12 passes use shared evidence from V3.1. |
| Does the family pass establish V3.2 support on Ollama? | V3.2 has 17 unsupported cases and no scored verdict. |
| Show failures for `google/gemma-4-31B-it` on SGLang. | 12 direct failures and a local model page. |
| Look up `example/no-such-model` on Ollama. | Unknown model error. Avoid guessing a match. |
| Can this registration run a probe? | The tool is absent. Even a call by name is rejected. |

## Verification record

On December 18, 2026 both clients passed add, list and remove checks in isolated temporary
profiles on macOS. We checked all ten outcomes above in each client with scripted calls.
The prompts are examples for manual evaluation. No live model scored or generated answers.

- **Codex CLI 0.177.3** listed the enabled registration. The local app server listed its tools
  via `mcpServerStatus/list`. An ephemeral thread used `mcpServer/tool/call` without a model turn.
  The server rejected the missing tool with `Unknown tool: probe`.
- **Claude Code 2.1.352** reported `Connected`. A separate bare session loaded the same command
  with `--strict-mcp-config` and built-in tools disabled. A loopback mock returned fixed tool
  requests. We checked the tool results the client returned to that mock. Claude Code rejected
  `probe` as unavailable. No real API key or remote model was used.

To repeat the ten checks directly over stdio without either client, run the
[SDK check](../scripts/check_agent_clients.py) with the checkout or a clean Python environment
containing the candidate wheel and its MCP extra. The original run used Python 3.12.13 and MCP 2.3.0.

```sh
uv run --offline python scripts/check_agent_clients.py --matrix "$matrix"
```

Expect ten `OK` lines and exit code 0. The SDK may log two expected errors for the unknown
model and unavailable tool. This command checks the protocol independently of client configuration.
If model rows disappear, check the fixture digest before attributing a family result to a model.

## Remove your registration

Run only the pair for the client you configured. For Claude Code use the original project directory.

```sh
codex mcp remove canitoolcall-local
codex mcp list --json
```

```sh
claude mcp remove --scope local canitoolcall-local
claude mcp list
```

Confirm the entry is gone. Removing it leaves the checkout and generated site in place.
