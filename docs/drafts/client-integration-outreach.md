# Draft: note to a client or agent framework maintainer

> **Draft, not sent.** For CanIToolCall maintainer review only. Before posting, read the target project's contribution and AI-assistance policy ([AGENTS.md](../../AGENTS.md) rule 3). Some projects prohibit AI-written issues, and others require disclosure. If the policy is unclear, a human should write and post the message. Replace `<project>` and pick one engine and model the project's users actually report.

---

**Subject:** Linking parser replay evidence from tool-call errors in `<project>`

Hi, I maintain CanIToolCall. It replays recorded model outputs through each inference engine's own tool-call parser, offline, and publishes the results as a matrix with one page per engine version, family and model.

When a local model's tool call arrives malformed, users of `<project>` see a parse error. They don't know whether the engine's parser handles that model's format. We wrote a small example that a client can call from that error path. It keeps the original error and adds:

- the newest replay for that model on that engine: status, counts, engine pin and run date
- a link to the model page, which lists the fixtures and any failing replay modes
- whether the evidence comes from this model's fixtures or only from another model with the same format
- a note when the user runs a different engine version from the one tested
- "no record" for unknown models instead of a guess

If the matrix can't be read, it returns the bare error and never blocks the client. It fetches only the matrix file.

To try it offline from a checkout:

```sh
uv sync
uv run --offline canitoolcall matrix --results results/2026-12-17
uv run --offline python examples/client_diagnostic.py deepseek-ai/DeepSeek-V3.2 \
  --engine llamacpp --engine-version a25c9865 --matrix site/_build/matrix.json
```

The example and its stdlib-only variant are in [examples/README.md](https://github.com/redd34/canitoolcall/blob/main/examples/README.md#show-evidence-from-a-clients-tool-call-error-path).

Scope: the evidence comes from offline parser replay. It says nothing about model quality, how often a model emits a given format, or how a particular server is configured. A pass does not rule out a problem in the user's setup.

Would this help your users pick the next debugging step? If it would help to see it in `<project>`, which hook would you want it in? Please reply here or open an issue at <https://github.com/redd34/canitoolcall/issues>. If it isn't useful, we'd like to know that too.
