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

`trawl init` enables both providers by default. Every enabled provider needs its key set — trawl
fails fast on the first missing one, even for commands (like `trawl bench` on an empty workload)
that don't end up calling that provider at all. If you only have one provider's key, either set a
placeholder for the other or edit `trawl.toml` and set that provider's `enabled = false`.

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
- Firecrawl and Exa only.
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
