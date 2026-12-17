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

## Outreach draft for maintainer review

> Would a link to the matching parser replay help users debug missing tool calls in your client? [This example](https://github.com/redd34/canitoolcall/tree/main/examples) shows the engine version, run date and fixture evidence alongside a local probe summary. Could you try it with one known failure and tell us whether the link helps you choose the next check?
