# trawl

trawl is a local, open-source web-data router for AI agents. Bring your provider keys, expose one
MCP server, and benchmark which provider works best for your workload.

## Who It Is For

trawl is for developers building AI agents, RAG pipelines, coding agents, enrichment workflows,
monitoring tools, or research automation that needs live web data.

## Install

```bash
uv venv
uv pip install -e ".[dev]"
```

## Configure

```bash
trawl init
```

Set provider keys:

```bash
export FIRECRAWL_API_KEY="..."
export EXA_API_KEY="..."
```

`trawl init` enables both providers by default. Any enabled provider missing its key is skipped
with a warning (printed to stderr) rather than blocking the command — run `trawl providers` to see
which ones are active. If you only have one provider's key, either set the other's env var to a
placeholder or edit `trawl.toml` and set that provider's `enabled = false`.

On Windows PowerShell:

```powershell
$env:FIRECRAWL_API_KEY="..."
$env:EXA_API_KEY="..."
```

## Search

```bash
trawl search "OpenAI structured outputs JSON schema docs"
```

## Scrape

```bash
trawl scrape "https://example.com"
```

## Crawl

With a Crawl4AI server configured, crawl a seed URL and return its discovered documents:

```bash
trawl crawl "https://example.com" --max-pages 10 --provider crawl4ai
```

## Crawl4AI (self-hosted, free)

trawl can route to a [Crawl4AI](https://github.com/unclecode/crawl4ai) server you run yourself;
no API key is required by default. Local Docker and a remote VPS use the same config shape:

```toml
[providers.crawl4ai]
enabled = true
base_url = "http://localhost:11235"
mode = "crawl"

[routing]
scrape = ["crawl4ai"]
crawl = ["crawl4ai"]
```

- **Local:** use the default `base_url`, `http://localhost:11235`.
- **Remote/VPS:** set `base_url` to the public server URL. If its JWT authentication is enabled,
  set `api_key_env` to an environment variable containing the issued Bearer token.

trawl only connects to the server; it does not install, run, or secure it. See Crawl4AI's
[self-hosting guide](https://docs.crawl4ai.com/core/self-hosting/) to run a server.

## MCP

```bash
trawl mcp
```

Expose the MCP server to an agent client over stdio.

## Benchmark Your Workload

```bash
trawl bench examples/workload.json --out report.md
```

The benchmark writes a local Markdown report with deterministic metrics and a recommended static
route order.

## Current Limits

- Local-only.
- Bring-your-own provider keys.
- Firecrawl, Exa, and an optional self-hosted Crawl4AI adapter.
- No hosted service.
- No dashboard.
- No billing.
- No telemetry upload.
- No learned routing model.
- No LLM judge in the benchmark.

## Contributing Providers

Provider adapters live in `src/trawl/providers/`. Each adapter must implement the base adapter
interface, normalize results into `trawl.models`, include mocked HTTP tests, and avoid printing
secrets in errors. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Documentation

Full documentation, architecture, and decision records live in [docs/](docs/README.md).
