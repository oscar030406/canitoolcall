# MCP Registry release check

[server.json](mcp-registry/server.json) was published to the Registry as `io.github.redd34/canitoolcall` **0.4.0** on 2026-12-22 (status `active`). `--lookup-only` needs 0.4.0 or later (0.3.0 lacks it). For use from a checkout, see [agent client setup](agent-clients.md). Nothing in the build or tests submits this listing.

## What a client should run

A client that supports [Registry runtime and package arguments](https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json) should construct the equivalent of this command **after 0.4.0 is available**.

```sh
uvx --with 'canitoolcall[mcp]==0.4.0' canitoolcall@0.4.0 mcp --lookup-only
```

The [Registry checks the PyPI project](https://modelcontextprotocol.io/registry/package-types#pypi-packages) by its bare name, `canitoolcall`. The [uvx runtime argument](https://docs.astral.sh/uv/reference/cli/#uv-tool-run--with) installs the extra at the same version. This keeps the main install small and avoids a separate wrapper package. Keep the server version, package version and extra pin together when retargeting a release.

The server reads the public matrix by default. It offers only `lookup`, `list_families` and `list_engines`. Check the resolved command before enabling a client. If the client omits either argument list, configure it manually. Dropping `--lookup-only` from the full server enables probes, including requests to localhost.

## Check a candidate locally

Use a fresh directory and the wheel built from the intended release commit. Fetch the [official schema](https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json) once for local validation. Tests use no network.

```sh
(
set -e
work=$(mktemp -d)
curl -fsS https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json -o "$work/schema.json"
uv build --out-dir "$work/dist"
uv venv "$work/venv"
wheel=$(find "$work/dist" -name '*.whl' -print -quit)
uv pip install --python "$work/venv/bin/python" "${wheel}[mcp]"
"$work/venv/bin/canitoolcall" matrix --results results/2026-12-17 --out "$work/site"
"$work/venv/bin/python" scripts/check_agent_clients.py --matrix "$work/site/matrix.json"
uv run pytest -q tests/core/test_mcp_registry.py tests/probe/test_mcp_server.py -k 'registry or lookup_only'
"$work/venv/bin/python" - "$work/schema.json" <<'PY'
import json
import sys
from importlib.metadata import distribution
from pathlib import Path
import jsonschema

server = json.loads(Path("docs/mcp-registry/server.json").read_text())
jsonschema.validate(server, json.loads(Path(sys.argv[1]).read_text()))
wheel = distribution("canitoolcall")
assert f"<!-- mcp-name: {server['name']} -->" in wheel.read_text("METADATA")
assert wheel.version == server["version"], "release wheel does not match staged Registry version"
PY
)
```

The version assertion deliberately fails on a checkout that still reports 0.3.0. Before that assertion, the installed wheel builds a site from the December 17 archive and runs ten stdio checks, including a local lookup and rejection of `probe` as an unknown tool. Local lookup links reveal the matrix directory to the client.

## Before publication

After the [PyPI release](PUBLISHING.md), inspect the exact version's PyPI metadata at `https://pypi.org/pypi/canitoolcall/0.4.0/json`. Its `info.description` must contain the README marker matching `io.github.redd34/canitoolcall`. Repeat the stdio check with the released package and the command above. Check the current [Registry publishing instructions](https://modelcontextprotocol.io/registry/quickstart) before a maintainer submits the manifest. Local schema validation cannot establish public ownership or verify a particular client's command construction.
