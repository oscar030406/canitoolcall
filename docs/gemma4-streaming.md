# When three Gemma 4 tool calls become one on SGLang 1.0.0

For [`gemma4/parallel-three-calls`](https://github.com/redd34/canitoolcall/blob/8ed1daf49eaec1e1c4510fda0f6f0e2a9b382a82/fixtures/gemma4/parallel.jsonl#L2), the non-streaming parser returned three weather calls in order. All eight streaming strategies reconstructed **one call** with an unknown function name and invalid JSON arguments.

The [December 16, 2026 nightly](https://github.com/redd34/canitoolcall/actions/runs/49819865605) ran on Linux x86_64 at CanIToolCall `8ed1daf`. A single-case replay on macOS arm64 on December 17 produced the same parser configuration, observations and checks. Both used SGLang `1.0.0` with the `gemma4` tool and reasoning parsers, thinking disabled, `tool_choice=auto` and `skip_special_tokens=false`.

## What the parser received

The [fixture generator](../scripts/fixtures/gemma4/build.py) rendered an assistant turn with the [official Google Gemma 4 31B IT template](https://huggingface.co/google/gemma-4-31B-it/blob/842da3794eaa0b77d5f08bae87a17459d91ff475/chat_template.jinja). Replay used the stored token IDs and the `google/gemma-4-31B-it` tokenizer at that same revision. The [Gemma format](formats/gemma4.md) puts adjacent calls on one line. Here is the exact `raw_output` field.

```text
<|tool_call>call:get_weather{city:<|"|>Paris<|"|>}<tool_call|><|tool_call>call:get_weather{city:<|"|>London<|"|>}<tool_call|><|tool_call>call:get_weather{city:<|"|>Tokyo<|"|>,unit:<|"|>c<|"|>}<tool_call|>
```

This offline test exercises parser behavior on a fixed input. It cannot establish what a model would generate or what a deployed server would send.

## What the client reconstructed

Without streaming, `observed.nonstream.tool_calls` matched the expected calls.

```json
[
  {"name": "get_weather", "arguments_raw": "{\"city\": \"Paris\"}"},
  {"name": "get_weather", "arguments_raw": "{\"city\": \"London\"}"},
  {"name": "get_weather", "arguments_raw": "{\"city\": \"Tokyo\", \"unit\": \"c\"}"}
]
```

With one token per step, `observed.streams.token.tool_calls` contained this single entry.

```json
[
  {"name": "get_weatherget_weatherget_weather", "arguments_raw": "{\"city\": \"Paris\"}{\"city\": \"London\"}{\"city\": \"Tokyo\", \"unit\": \"c\"}"}
]
```

The other seven strategies (`one`, `special`, and `rand:1:8` through `rand:5:8`) produced exactly the same entry. That explains why `split_invariance` **passed** while `stream_equals_nonstream` **failed**. Every split agreed on the wrong result. The three adjacent JSON objects also failed `arguments_json`, so a client cannot decode them as one argument object.

## Reproduce one case

From a checkout of [the tested revision](https://github.com/redd34/canitoolcall/tree/8ed1daf49eaec1e1c4510fda0f6f0e2a9b382a82), use Bash and uv. Setup needs network access for dependencies and the pinned tokenizer, configuration and template files. It downloads no model weights.

```sh
uv sync --frozen
bash scripts/engines/sglang.sh
.venvs/sglang/bin/python - <<'PYTHON'
from scripts.engines.prefetch_hf import ALLOW, fetch
fetch("google/gemma-4-31B-it", "842da3794eaa0b77d5f08bae87a17459d91ff475", ALLOW)
PYTHON
```

Run the replay offline. The separate output directory keeps this one-case report out of a full matrix build.

```sh
uv run --offline --frozen canitoolcall run --engine sglang \
  --id gemma4/parallel-three-calls --env HF_HUB_OFFLINE=1 \
  --observed all --out results/gemma4-parallel
```

Expect exit code `1` with one failed case and zero errors. Inspect the reconstructed calls in the saved report.

```sh
uv run --offline --frozen python - <<'PYTHON'
import json
from pathlib import Path

report = json.loads(Path("results/gemma4-parallel/sglang-1.0.0.json").read_text())
case, = report["cases"]
print(case["fixture_id"], report["summary"]["totals"])
observed = case["observed"]
for mode, result in {"nonstream": observed["nonstream"], **observed["streams"]}.items():
    print(mode, result["tool_calls"])
PYTHON
```

## Where to look next

Compare each raw `choices[].delta.tool_calls[]` event before [the adapter accumulates it](../src/canitoolcall/adapters/sglang.py#L220-L233) with the events from a matching server request that produced three calls. Track each call’s `index`, function name and argument fragments. The [client-style accumulator](../src/canitoolcall/results.py#L144-L162) concatenates fragments by index and treats a missing index as zero.

If the events already reuse or omit an index, trace the detector and serving code that emitted them. If the events keep three distinct indices, inspect the client’s merge logic. The saved report contains the final reconstruction, so the point where the calls merged remains unconfirmed.
