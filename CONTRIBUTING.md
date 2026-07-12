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

The original MVP 1 surface does not add cloud dependencies to the local engine. Slice 3 now adds
the development control plane under `src/trawl_cloud/`; keep its dependency direction one-way:
`trawl_cloud` may import `trawl`, but the local `trawl` package must not import `trawl_cloud`.
Login/sync-down, telemetry, billing, leases, and the dashboard remain later slices.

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

### Control plane

Install cloud dependencies and run the focused suite with:

```bash
uv pip install -e ".[dev,cloud]"
pytest tests/cloud -v
```

Start a local control plane with a generated `TRAWL_CLOUD_MASTER_KEY` as shown in the README.
Never commit that key, log provider plaintext, or return plaintext credentials from list endpoints;
only authenticated `/v1/sync` is permitted to decrypt keys for the local client.

## Code Style

```bash
ruff check .
ruff format .
```
