---
title: "Open-Source MVP Product Spec"
tags:
  - type/project
  - status/todo
  - topic/backend
  - topic/ai
  - topic/open-source
  - ai/ready
  - ai/opinion
source: trawl MVP planning session
created: 2026-07-01
updated: 2026-07-01
---

# Open-Source MVP Product Spec

Date: 2026-07-01

Product: `trawl`

Status: proposed validation MVP

## Purpose

Build a small open-source developer tool that proves the core trawl promise before the larger
platform is built:

> One local tool for AI-agent web data, with provider fallback and benchmark-backed routing.

This MVP is not the full v1 described in the main docs. It is the smallest useful product a
developer can install, run locally, and use in a real agent workflow.

## Target Developer

The first user is a developer building an AI agent, RAG pipeline, coding agent, enrichment
workflow, monitoring tool, or research automation that needs live web data.

They likely have one or more of these problems:

- They already use Firecrawl, Exa, Tavily, Serper, Browserbase, Apify, Playwright, or custom
  scraping.
- They do not know which provider is best for each query type.
- They have brittle fallback logic in application code.
- They want a local MCP server their agent can call.
- They want to test providers against their own workload before committing to one.

This MVP should not optimize for hobby users who only want free-tier aggregation or enterprises
that need dashboards, audit logs, teams, procurement, or cloud key custody.

## Core Promise

For a developer, trawl should answer one practical question:

> "Can I get better web-data reliability by routing across providers instead of committing to one?"

The MVP proves that with:

- local execution,
- bring-your-own provider keys,
- one normalized search API,
- one normalized scrape/fetch API,
- simple provider fallback,
- MCP support,
- and a benchmark command that runs the developer's own workload across providers.

## MVP Scope

### In

- Python package installable from source.
- CLI entrypoint: `trawl`.
- Local config file.
- BYOK provider credentials via environment variables or local config references.
- Two launch providers.
- Normalized `search` command.
- Normalized `scrape` command.
- Simple fallback routing.
- Basic MCP server exposing search and scrape tools.
- Benchmark command that runs a workload across providers and writes a local report.
- Unit tests for adapters, routing, config loading, normalization, and benchmark scoring.
- README with install, config, CLI, MCP, and benchmark examples.

### Out

- Cloud control plane.
- Dashboard.
- Billing.
- Stripe.
- Signed allowance leases.
- User accounts.
- Hosted API.
- Telemetry upload.
- Cloud key custody.
- Quota enforcement.
- Learned routing model.
- LLM-in-the-hot-path routing.
- Crawl.
- Scheduled deep research.
- Second brain.
- Team features.
- Provider resale.

These are future platform features. Adding them before developer usage is proven will slow down
validation.

## Launch Providers

Start with two providers only:

1. Firecrawl
2. Exa or Tavily

The recommended first pair is **Firecrawl + Exa**:

- Firecrawl is strong for scrape/fetch/content extraction workflows.
- Exa is strong for AI-native search and semantic discovery workflows.
- The pair makes routing differences visible without needing four integrations.

If Tavily is easier to integrate or more useful for early users, Tavily can replace Exa. Do not
support Firecrawl, Exa, Tavily, and Serper at MVP launch unless two-provider usage has already
been validated.

## User Workflows

### 1. Install

Developer installs trawl from the open-source repository:

```bash
pipx install .
```

or, during development:

```bash
uv tool install .
```

The exact installer can change during implementation. The product requirement is that a developer
can install and run `trawl` locally without a cloud account.

### 2. Configure Providers

Developer creates a local config:

```bash
trawl init
```

The command writes a minimal config file and prints the required environment variables.

Example config:

```toml
[providers.firecrawl]
enabled = true
api_key_env = "FIRECRAWL_API_KEY"

[providers.exa]
enabled = true
api_key_env = "EXA_API_KEY"

[routing]
search = ["exa", "firecrawl"]
scrape = ["firecrawl", "exa"]
```

No raw keys are required in the config file for the MVP.

### 3. Search

Developer runs:

```bash
trawl search "best vector databases for agent memory"
```

Expected behavior:

- Load local config.
- Select providers that support `search`.
- Try providers in configured order.
- Normalize successful results into one JSON shape.
- Print JSON by default.
- Return a non-zero exit code only when all eligible providers fail.

### 4. Scrape

Developer runs:

```bash
trawl scrape "https://example.com/post"
```

Expected behavior:

- Load local config.
- Select providers that support `scrape`.
- Try providers in configured order.
- Normalize the extracted content into one JSON shape.
- Preserve source URL, title if available, text/markdown content if available, provider name,
  latency, and error metadata.

### 5. Use MCP

Developer runs:

```bash
trawl mcp
```

The MCP server exposes two tools:

- `search`
- `scrape`

The MCP tools call the same engine as the CLI. There must be no separate MCP-only implementation.

### 6. Benchmark A Workload

Developer creates a workload file:

```json
{
  "items": [
    {
      "id": "docs-search-1",
      "capability": "search",
      "input": "OpenAI structured outputs JSON schema docs"
    },
    {
      "id": "scrape-1",
      "capability": "scrape",
      "input": "https://example.com/article"
    }
  ]
}
```

Then runs:

```bash
trawl bench workload.json --out report.md
```

Expected behavior:

- Run each workload item against every enabled provider that supports the capability.
- Record success/failure, latency, response size, provider errors, and basic content/result
  availability.
- Produce a local Markdown report.
- Recommend a route order per capability based on observed results.

The MVP benchmark does not need an LLM judge. It should start with deterministic, explainable
metrics.

## CLI Commands

### `trawl init`

Creates a starter config file.

Requirements:

- Does not overwrite an existing config unless `--force` is provided.
- Prints missing provider environment variables.
- Produces a config that can be edited by hand.

### `trawl providers`

Lists configured providers and their capabilities.

Requirements:

- Shows enabled/disabled state.
- Shows whether the required API key environment variable is present.
- Does not print secret values.

### `trawl search <query>`

Runs normalized web search.

Useful options:

- `--provider <name>` to force one provider.
- `--max-results <n>` to limit result count.
- `--json` for explicit JSON output.

### `trawl scrape <url>`

Runs normalized page extraction.

Useful options:

- `--provider <name>` to force one provider.
- `--json` for explicit JSON output.

### `trawl mcp`

Starts the local MCP server over stdio.

Requirements:

- Uses the same config and engine as the CLI.
- Exposes only MVP-stable tools.

### `trawl bench <workload-file>`

Runs the local benchmark.

Useful options:

- `--out <path>` for Markdown output.
- `--json-out <path>` for raw benchmark results.
- `--provider <name>` repeatable filter for selected providers.

## MCP Tools

### `search`

Input:

```json
{
  "query": "string",
  "max_results": 5
}
```

Output:

```json
{
  "provider": "exa",
  "results": [
    {
      "title": "string",
      "url": "string",
      "snippet": "string"
    }
  ],
  "latency_ms": 123,
  "fallbacks_attempted": []
}
```

### `scrape`

Input:

```json
{
  "url": "https://example.com"
}
```

Output:

```json
{
  "provider": "firecrawl",
  "url": "https://example.com",
  "title": "string",
  "content": "string",
  "content_format": "markdown",
  "latency_ms": 456,
  "fallbacks_attempted": []
}
```

## Routing Behavior

MVP routing is deliberately simple.

The router receives:

- requested capability,
- enabled providers,
- provider capabilities,
- configured route order,
- optional forced provider.

It returns an ordered provider plan.

Rules:

1. If a provider is forced, use only that provider.
2. Exclude disabled providers.
3. Exclude providers that do not support the requested capability.
4. Use configured order when present.
5. Append remaining eligible providers after configured providers.
6. The executor tries providers in order until one succeeds.
7. If every provider fails, return a clear aggregate error.

No learned model is required for the MVP. The benchmark report can recommend improved static
route orders, but it does not auto-train a model.

## Normalized Data Models

### Search Result

Fields:

- `title`
- `url`
- `snippet`
- `provider`
- `raw`

`raw` is included for debugging and provider-specific escape hatches, but core users should be
able to rely on normalized fields.

### Scrape Result

Fields:

- `url`
- `title`
- `content`
- `content_format`
- `provider`
- `raw`

### Run Metadata

Fields:

- `provider`
- `capability`
- `latency_ms`
- `attempts`
- `fallbacks_attempted`
- `error`

## Benchmark Behavior

The benchmark is the MVP's proof mechanism.

### Workload File

The workload file should be plain JSON so developers can generate it easily.

Required fields per item:

- `id`
- `capability`
- `input`

Optional fields:

- `expected_domains`
- `must_include`
- `notes`

### Metrics

Initial deterministic metrics:

- success or failure,
- latency,
- number of returned results,
- non-empty content,
- expected domain hit,
- required phrase hit,
- provider error type.

These metrics are imperfect, but they are transparent. The MVP should avoid pretending the
benchmark proves semantic answer quality before that system exists.

### Report

The Markdown report should include:

- workload summary,
- provider-by-provider results,
- failures,
- latency table,
- recommended route order,
- config snippet the developer can paste into `trawl.toml`,
- limitations.

## Repository And Package Shape

Recommended shape:

```text
src/trawl/
  __init__.py
  cli.py
  config.py
  engine.py
  models.py
  routing.py
  executor.py
  mcp.py
  bench.py
  providers/
    __init__.py
    base.py
    firecrawl.py
    exa.py
tests/
  test_config.py
  test_routing.py
  test_executor.py
  test_models.py
  test_bench.py
  providers/
    test_firecrawl.py
    test_exa.py
examples/
  trawl.toml
  workload.json
  benchmark-report.md
README.md
LICENSE
pyproject.toml
```

The exact file names can change during implementation, but the boundaries should stay:

- adapters know provider APIs,
- router only orders providers,
- executor handles fallback,
- engine coordinates config, routing, adapters, and normalization,
- CLI and MCP are thin surfaces over the same engine,
- benchmark uses the same engine and adapters.

## Error Handling

Provider failures are normal behavior, not exceptional product states.

Requirements:

- A single provider failure should trigger fallback when another eligible provider exists.
- Error messages should include provider name, capability, and safe error summary.
- Secret values must never appear in errors.
- Aggregate failure should list attempted providers.
- CLI should exit non-zero when all providers fail.
- MCP tool errors should be structured enough for an agent to understand retry/fallback failure.

## Security And Privacy

MVP posture:

- All calls execute locally from the developer's machine.
- trawl does not receive raw queries, results, telemetry, or provider keys.
- Provider keys stay in environment variables or local developer-controlled config.
- Benchmark reports are local files.
- Logs must not print provider keys.

This privacy posture is a product advantage and should be stated clearly in the README.

## Testing Requirements

Minimum test coverage:

- Config loading from a temporary config file.
- Missing key detection without printing secrets.
- Capability filtering in routing.
- Configured provider ordering.
- Forced provider behavior.
- Fallback after provider error.
- Aggregate error when all providers fail.
- Search result normalization.
- Scrape result normalization.
- Benchmark report generation from fake providers.
- CLI smoke tests with mocked providers.
- MCP tool calls against mocked engine.

External provider integration tests should be optional and gated behind real API key environment
variables.

## Documentation Requirements

The README must include:

- one-sentence product promise,
- who it is for,
- install command,
- provider setup,
- first search command,
- first scrape command,
- MCP setup snippet,
- benchmark workload example,
- benchmark report example,
- current limitations,
- contribution guide for provider adapters.

The docs should be honest about limitations. Do not claim learned routing, universal provider
coverage, production SLA, or best-provider intelligence until the benchmark data supports it.

## Open-Source Positioning

Suggested README positioning:

> trawl is a local, open-source web-data router for AI agents. Bring your provider keys, expose
> one MCP server, and benchmark which provider works best for your workload.

Avoid positioning:

- "The best web-data provider."
- "Universal web-data platform."
- "Autonomous research system."
- "OpenRouter for web data" as the only explanation.

The stronger frame is concrete:

> Run your own provider bake-off, then route search and scrape calls through one local tool.

## Plans Required To Achieve This MVP

The current `docs/plans/` directory was written for the larger platform v1. The open-source MVP
should reuse the local-first parts and deliberately defer the cloud/platform slices.

### Required Execution Path

| Order | Existing Plan | Use For This MVP | Required Adjustment |
|---:|---|---|---|
| 1 | [[plans/0001-slice-1-core-cli-mcp|Slice 1 - Core Engine + CLI + MCP]] | Base implementation: Python package, canonical models, adapter interface, local config, router, executor, CLI, MCP server, tests, README. | Keep it local-only. Treat this as the core MVP foundation. If Slice 1 uses Tavily as the first provider, that is acceptable, but align the final two-provider pair with early-user needs. |
| 2 | [[plans/0002-slice-2-providers-http|Slice 2 - More Providers + HTTP REST serve]] | Provider expansion, especially Firecrawl and either Exa or Tavily. | Implement only the second MVP provider. Defer Serper and the HTTP REST server unless early users specifically need them. |
| 3 | [[plans/0006-slice-6-eval-benchmark|Slice 6 - Eval Harness + Public Benchmark + QualityStrategy]] | Benchmark command and report concept. | Extract only the local deterministic workload benchmark. Defer LLM judging, closed/cloud benchmark pipeline, public benchmark publishing, and `QualityStrategy`. |

### MVP-Specific Plan Needed

The existing plans are useful but oversized for this new direction. Create one new execution plan
before implementation:

```text
docs/plans/0009-open-source-mvp.md
```

That plan should be a trimmed implementation plan that composes the required pieces from Slices 1,
2, and 6:

1. Local project/package scaffold.
2. Canonical search, scrape, and metadata models.
3. Adapter interface and two real provider adapters.
4. Static routing and fallback executor.
5. Local config loader and `trawl init`.
6. CLI commands: `providers`, `search`, `scrape`, `mcp`, `bench`.
7. MCP tools over the same engine.
8. Deterministic local benchmark runner.
9. Markdown benchmark report renderer.
10. README, examples, and contribution notes.
11. Unit and mocked integration tests.

The plan should not copy cloud, billing, telemetry, dashboard, or signed-lease work from the
larger v1 plans.

### Deferred Existing Plans

| Existing Plan | MVP Decision | Why |
|---|---|---|
| [[plans/0003-slice-3-control-plane|Slice 3 - Control Plane I]] | Defer | The OSS MVP has no accounts, cloud key custody, sync API, or hosted service. |
| [[plans/0004-slice-4-login-sync|Slice 4 - `trawl login` + sync-down]] | Defer | The MVP uses local config and environment variables only. |
| [[plans/0005-slice-5-quota-usage|Slice 5 - Quota tracker + usage reporting]] | Mostly defer | Usage reporting is cloud/platform work. A local quota tracker can be revisited only if early users explicitly need free-tier management. |
| [[plans/0007-slice-7-leases-billing|Slice 7 - Signed leases + billing]] | Defer | Paid enforcement is premature until developers prove repeated usage and willingness to pay. |
| [[plans/0008-slice-8-dashboard|Slice 8 - Next.js dashboard]] | Defer | The MVP should be CLI/MCP-first. A dashboard would slow validation and change the product surface. |

### Implementation Rule

The open-source MVP is complete when the new trimmed plan passes its own definition of done. Do
not execute Slices 3-8 as part of this MVP unless a validation gate in this spec is met and the
product direction is explicitly updated.

## Launch Checklist

The MVP is launchable when:

- `trawl init` creates a usable config.
- `trawl providers` validates key presence without exposing secrets.
- `trawl search` works with at least two providers.
- `trawl scrape` works with at least one provider, preferably two.
- fallback behavior is tested.
- `trawl mcp` exposes working `search` and `scrape` tools.
- `trawl bench examples/workload.json --out report.md` writes a useful report.
- README lets a new developer run the first successful command in under 10 minutes.
- CI runs unit tests.
- provider integration tests are documented but optional.

## Validation Gates

Do not expand the MVP into the full platform until these are true:

1. At least 10 developers have been interviewed about real web-data workflows.
2. At least 5 developers provide workload examples.
3. At least 3 developers install trawl locally.
4. At least 2 developers use it in a workflow they already had.
5. At least 2 developers run `trawl bench` on their own workload.
6. At least 1 developer asks for production hardening, team usage, analytics, or cloud features.

Signals that should stop expansion:

- Users only want a free unified SDK.
- Users do not provide workloads.
- Users cannot tell whether one provider result is better than another.
- Users will not connect two provider keys.
- Users ask for many more providers before using the first two.

## Future Expansion

Only after validation:

### Provider Expansion

Add Tavily, Serper, Browserbase, Apify, and community adapters after the adapter interface has
survived real use.

### Quality Routing

Use benchmark outputs to generate better route defaults. Later, add semantic/LLM-based scoring
offline, not in the request hot path.

### Hosted Control Plane

Build cloud sync, key custody, dashboard, accounts, and usage analytics only after repeated local
usage proves that developers want operational support.

### Monetization

Start with services or design-partner revenue around workload benchmark reports before SaaS
billing. Do not implement signed allowance leases until paid value is proven.

## Non-Negotiable Product Discipline

This MVP exists to learn, not to impress.

If a feature does not help a developer install trawl, connect provider keys, route search/scrape
calls, run MCP, or benchmark a real workload, it does not belong in the open-source MVP.
