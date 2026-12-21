# Diagnose a tool-call problem from a local client

[diagnose.py](diagnose.py) reads the same JSON as [`canitoolcall lookup`](../README.md#faq). It needs a model ID, an engine and an explicit matrix source. It never calls an inference server.

From a checkout with dependencies installed (`uv sync`), build a site from the November snapshot and open the diagnostic offline.

```sh
uv run --offline canitoolcall matrix --results results/2026-11-15
uv run --offline python examples/diagnose.py deepseek-ai/DeepSeek-V3.2 \
  --engine ollama --matrix site/_build/matrix.json
```

With the current corpus, the snapshot's fixtures differ and lookup links to the **family** page. Its passing cases cannot establish support for DeepSeek-V3.2. Keep the HTML pages beside the matrix for working offline links. Local links include filesystem paths, so review them before sharing.

For current results, explicitly request the [published matrix](https://redd34.github.io/canitoolcall/matrix.json). Only the matrix is fetched. The model, engine and any local summary stay on your machine.

```sh
uv run python examples/diagnose.py deepseek-ai/DeepSeek-V3.2 --engine ollama --published
```

Check the pin and date. For example, the [December 16, 2026 replay](https://github.com/redd34/canitoolcall/actions/runs/49819865605) recorded 17 unsupported fixtures for this model on Ollama `7af39318`. None yielded a parser verdict. A model page identifies which fixtures used that model directly and which used a different model with the same format. For failures, compare the failing mode and parser settings with your deployment.

To compare a previous local probe, append `--summary summary.json` to either diagnostic command. Use the output of `probe --summary-json summary.json`. The client rejects detailed reports, shows counts and lists failed or errored checks. Verify the probed model and engine version separately because the summary omits both. A live failure alone cannot identify a parser bug.

Exit code 0 means the diagnostic ran, even for a failing replay. Unknown models, family-only queries and invalid inputs return 2.

## Show evidence from a client's tool-call error path

[client_diagnostic.py](client_diagnostic.py) is for agent frameworks and chat clients. When a tool call from a local model arrives malformed or fails to parse, call `diagnose()` from that error path with the engine, the engine version if known, and the model's repository ID. It returns the original error followed by the newest replay for that model and engine, plus structured data (`outcome`, the lookup cell, `version_matches`). It never raises. It never contacts the inference server.

```python
from client_diagnostic import diagnose

found = diagnose(
    str(err), engine="vllm", engine_version="0.34.0", model="Qwen/Qwen3-8B", matrix="site/_build/matrix.json"
)
show_user(found.text)  # found.outcome and found.data are for logs or a richer UI
```

| `outcome` | What the text says |
|---|---|
| `fail`, `soft_pass`, `pass`, `error` | Status and counts, the engine pin and run date, and a link to the model page. `fail` points to the page, which lists the failing fixtures. Shared-only evidence names the reference models it came from and says it is not this model. |
| `unsupported` | No scored replay. The linked page records the reason. |
| `family_only` | The run could not be attributed to models, so there is no verdict for this model. |
| `unknown_model`, `unknown_engine`, `no_replay` | The matrix has nothing for this query. Family names and partial matches are treated as unknown, not guessed. |
| `unavailable` | The matrix could not be read. The text is the bare original error. |

When the engine version is given, the text says whether it matches the tested pin. It ignores a leading `v` and a local `+build` label, and accepts an abbreviated commit hash. Pass a repository ID such as `Qwen/Qwen3-8B`; a local alias such as an Ollama tag is reported as unknown. The lookup JSON carries no fixture IDs or unsupported reasons, so the text links the page that lists them. The matrix is loaded once per source and process with a 3-second timeout.

Try it offline with the December snapshot:

```sh
uv run --offline canitoolcall matrix --results results/2026-12-17
uv run --offline python examples/client_diagnostic.py deepseek-ai/DeepSeek-V3.2 \
  --engine llamacpp --engine-version a25c9865 --matrix site/_build/matrix.json
uv run --offline python examples/client_diagnostic.py deepseek-ai/DeepSeek-V3.1-Terminus \
  --engine ollama --matrix site/_build/matrix.json
uv run --offline python examples/client_diagnostic.py deepseek-ai/DeepSeek-V3.2 \
  --engine mlx_lm --engine-version 0.31.0 --matrix site/_build/matrix.json --json
```

The first shows a failing result with direct evidence, the second a pass that comes only from another model's fixtures, and the third an unsupported result for an older mlx-lm than the one tested. `--published` uses the public matrix instead. Only the matrix is fetched.

### Without a dependency

A client that will not add `canitoolcall` can read `matrix.json` with the standard library. This follows the [matrix contract](../spec/README.md#matrixjson). Unlike the library, it does not validate page paths or escape control characters in matrix text, so do both before showing the output.

```python
import json
import urllib.request
from urllib.parse import urljoin


def replay(matrix_url: str, engine: str, model: str) -> dict | None:
    with urllib.request.urlopen(matrix_url, timeout=3) as resp:
        data = json.load(resp)
    if not data["schema_version"].startswith("1."):
        return None  # unknown major version: ignore rather than misread
    families = [f for f, info in data.get("family_info", {}).items() if model in info.get("models", [])]
    cells = [c for c in data["cells"] if c["engine"] == engine and c["family"] in families]
    if len(families) != 1 or not cells:
        return None  # unknown model, or no replay on this engine
    cell = max(cells, key=lambda c: c["run_at"])  # newest version of the engine
    row = cell.get("models", {}).get(model)  # None: family result only, no verdict for this model
    page = (row or {}).get("page", cell["page"])
    return {
        "engine_version": cell["engine_version"],
        "run_at": cell["run_at"],
        "model_row": row,
        "url": urljoin(matrix_url, page),
    }
```

`model_row` holds `status`, `counts` and `evidence.basis` (`direct`, `shared`, `mixed` or `unscored`). On the December snapshot, this function returned the same status, counts, basis and page as `diagnose()` for the three commands above.

### Inside LangChain (untested)

LangChain puts tool calls whose arguments fail to parse in [`AIMessage.invalid_tool_calls`](https://reference.langchain.com/python/langchain-core/messages/ai/AIMessage). Each entry is an [`InvalidToolCall`](https://reference.langchain.com/python/langchain-core/messages/tool/InvalidToolCall) with an `error` string (typed `str | None`). We have not run this snippet. LangChain is not a dependency of this repository.

```python
response = model_with_tools.invoke(prompt)  # a chat model pointed at your local server
for bad in response.invalid_tool_calls:
    found = diagnose(
        bad["error"] or "Malformed tool call",
        engine="vllm",
        engine_version="0.34.0",
        model="Qwen/Qwen3-8B",
        matrix="site/_build/matrix.json",
    )
    print(found.text)
```

`invalid_tool_calls` only lists calls that the server extracted but whose arguments did not parse. If the server's parser never recognized a call, the client receives plain text, and `invalid_tool_calls` stays empty. Run the diagnostic when a tool was expected but none arrived as well.

[A draft note to client maintainers](../docs/drafts/client-integration-outreach.md) is awaiting review. It has not been sent.

## Outreach draft for maintainer review

> Would a link to the matching parser replay help users debug missing tool calls in your client? [This example](https://github.com/redd34/canitoolcall/tree/main/examples) shows the engine version, run date and fixture evidence alongside a local probe summary. Could you try it with one known failure and tell us whether the link helps you choose the next check?
