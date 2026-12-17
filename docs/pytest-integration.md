# Testing a parser change with the pytest plugin

A local trial on 2026-12-17 ran five Gemma 4 fixtures against the [Transformers v5.27.1 source tree](https://github.com/huggingface/transformers/tree/7c10499824af65dad91c0f7e0122ab6282d5994c). All five passed strictly in each of three runs. A separate sixth fixture caught a real difference between streaming and non-streaming. This is a small regression check for a parser change. The full family includes other known failures.

The demo patch stays in a local Transformers checkout, as requested in [#28](https://github.com/redd34/canitoolcall/issues/28). No upstream PR or issue was opened. The CLI commands below let anyone verify the same cases without the patch.

## What the test covers

The [pytest plugin](../src/canitoolcall/pytest_plugin.py) supplies `canitoolcall_fixture` and `canitoolcall_family`, with each fixture ID in the pytest node name. The local module checks that Transformers resolves to the checkout's `src` directory. A module-scoped [TransformersAdapter](../src/canitoolcall/adapters/transformers.py) reuses the tokenizer across cases.

1. Build `ReplayInput.from_fixture(fixture, family)` and require recorded token IDs. Pass the fixture's tools to `adapter.parse`, which calls `tokenizer.parse_response`. Run `assert_conforms(fixture, result)` with strict defaults.
2. Split the same IDs with `split(ids, ChunkStrategy.parse(strategy))`. For each split, `adapter.parse_stream` drives Transformers' own `ResponseParser`. Check its output with both `assert_conforms` and `assert_equivalent(result, streamed)`.
3. Use `token` for the one-token steps emitted by `transformers serve`. Also exercise `rand:1:8` for a deterministic stress test with seed 1 and groups of one to eight IDs. The local test asserts both paths. Only the realistic stream affects the public matrix verdict.

## Reproduce the parser results without the demo patch

Start in [CanIToolCall at 8ed1daf](https://github.com/redd34/canitoolcall/tree/8ed1daf49eaec1e1c4510fda0f6f0e2a9b382a82) with Python 3.12 and uv. Use a separate environment so the engine dependencies stay out of the core development environment.

```sh
DEMO="$(mktemp -d)/env"
UV_PROJECT_ENVIRONMENT="$DEMO" uv sync --frozen --extra transformers
```

The trial used the cached tokenizer and chat and response templates from [google/gemma-4-31B-it at 842da379](https://huggingface.co/google/gemma-4-31B-it/tree/842da3794eaa0b77d5f08bae87a17459d91ff475). If you need to warm this cache, run the following once with Hub access. No model weights, PyTorch, GPU or running server are needed.

```sh
"$DEMO/bin/python" -c 'from transformers import AutoTokenizer; AutoTokenizer.from_pretrained("google/gemma-4-31B-it", revision="842da3794eaa0b77d5f08bae87a17459d91ff475")'
```

Run these checks from the same shell. The first command returned 5 passes. The second is a **negative control** and intentionally exits 1. Both runs had zero unsupported cases and zero harness errors.

```sh
"$DEMO/bin/canitoolcall" run --engine transformers --python "$DEMO/bin/python" \
  --family gemma4 --strategy token --strategy rand:1:8 \
  --id gemma4/no-call --id gemma4/single-call \
  --id gemma4/nested-objects-and-arrays --id gemma4/unicode-emoji \
  --id gemma4/parallel-three-calls --env HF_HUB_OFFLINE=1 --out "$DEMO/green"

"$DEMO/bin/canitoolcall" run --engine transformers --python "$DEMO/bin/python" \
  --family gemma4 --strategy token --id gemma4/sglang-text-around-call \
  --env HF_HUB_OFFLINE=1 --out "$DEMO/red"
```

The [negative fixture](../fixtures/gemma4/engine-tests.jsonl#L14) places text on both sides of a tool call. Non-streaming returned `"after"`. Token streaming preserved `"Some text before  after"`, the expected content including both spaces. The CLI reported `expected_match` and `stream_equals_nonstream` failures. The fixture's `sglang` prefix identifies its origin. Transformers was the parser under test.

## Re-run the local pytest trial

For a maintainer with the separate demo patch applied, use the same environment as above. Set `TRANSFORMERS` to the pinned engine checkout. The explicit node IDs make a missing fixture a collection error. The file is opt-in so normal pytest discovery leaves it alone.

```sh
uv pip install --python "$DEMO/bin/python" pytest-xdist==3.9.0 pytest-env==1.11.1
export PATH="$DEMO/bin:$PATH"
cd "$TRANSFORMERS"
export PYTHONPATH="$PWD/src" HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
python -m pytest -q --canitoolcall-family gemma4 \
  'tests/utils/canitoolcall_conformance.py::test_parse[gemma4/no-call]' \
  'tests/utils/canitoolcall_conformance.py::test_parse[gemma4/single-call]' \
  'tests/utils/canitoolcall_conformance.py::test_parse[gemma4/nested-objects-and-arrays]' \
  'tests/utils/canitoolcall_conformance.py::test_parse[gemma4/unicode-emoji]' \
  'tests/utils/canitoolcall_conformance.py::test_parse[gemma4/parallel-three-calls]'
```

To see the assertion diff independently, run the following command. It fails on the non-streaming assertion before the streaming checks run. The separate CLI replay above confirms the streamed result.

```sh
python -m pytest -q --tb=short --canitoolcall-family gemma4 \
  'tests/utils/canitoolcall_conformance.py::test_parse[gemma4/sglang-text-around-call]'
```

## Cost and proposed pilot

Measured on macOS 15.7.4 arm64, Python 3.12.13, pytest 9.1.1 and tokenizers 0.23.3. Each row starts a fresh process with cached assets and performs five non-streaming parses and ten streamed parses. Wall time includes imports and collection, measured with `/usr/bin/time -p`. It excludes installation and cache warming.

| Run | Pytest time | Wall time | Passed |
| --- | ---: | ---: | ---: |
| 1 | 2.06 s | 5.23 s | 5/5 |
| 2 | 1.52 s | 2.75 s | 5/5 |
| 3 | 1.57 s | 2.84 s | 5/5 |

**Maintainer pitch.** Try these five cases as an opt-in check on two revisions that touch chat parsing. They cover plain text, a single call, nested arguments, Unicode and three ordered calls. Each failure identifies the fixture and prints a diff. The local median was 2.84 seconds per invocation. Measure the first cache fill and the warm run on your own CI runner before deciding whether to keep the check.
