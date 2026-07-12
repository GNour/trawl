# Contributing to trawl

> [!note]
> The "MVP 1" scope below describes what shipped and was verified as MVP 1. It is not a current
> ceiling: a third provider and a `crawl` capability were added afterward under explicit approval
> — see [ADR-0020](docs/decisions/0020-crawl4ai-adapter.md) and
> [docs/plans/mvp-1.1/](docs/plans/mvp-1.1/README.md).

## Scope

MVP 1 accepts changes that improve the local open-source developer tool:

- provider adapters,
- normalized models,
- routing and fallback,
- CLI and MCP surfaces,
- local benchmarks,
- tests and examples.

MVP 1 does not accept cloud control plane, billing, dashboard, telemetry upload, signed leases, or
hosted-service work.

## Provider Adapter Checklist

- Add the adapter under `src/trawl/providers/`.
- Register it in `ADAPTER_REGISTRY`.
- Declare `name` and `capabilities`.
- Normalize search results into `SearchResponse`.
- Normalize scrape results into `Document`.
- Raise `ProviderError` with safe messages.
- Add mocked HTTP tests.
- Add optional live tests gated by environment variables.
- For self-hosted, keyless providers, leave `api_key_env` unset in the example config and use
  `base_url` for the server location rather than a hardcoded class attribute. Test them with
  `respx` as plain HTTP clients, just as for hosted providers.

## Testing

Run:

```bash
pytest -v
```

Live provider tests require provider API key environment variables and must skip cleanly when keys
are absent.

## Code Style

```bash
ruff check .
ruff format .
```
