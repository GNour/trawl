---
status: status/todo
type: type/project
topics: [topic/backend, topic/ai, topic/open-source]
ai: [ai/ready]
source: "derived from docs/plans and docs/report/open-source-mvp-product-spec.md"
created: 2026-07-01
updated: 2026-07-01
---

# MVP 1 Implementation Plans

MVP 1 is the lean open-source version of `trawl`: a local developer tool for routing AI-agent
search and scrape calls across provider APIs, exposing the same core through CLI and MCP, and
letting developers benchmark their own workloads.

This directory is intentionally separate from the larger platform plans in `docs/plans/`. The
source plans remain useful references, but MVP 1 cuts cloud, billing, dashboard, telemetry upload,
signed leases, hosted sync, and learned routing.

## Source Inputs

- Product spec: [Open-Source MVP Product Spec](../../report/open-source-mvp-product-spec.md)
- Existing base plan: [Slice 1 - Core Engine + CLI + MCP](../0001-slice-1-core-cli-mcp.md)
- Existing provider plan: [Slice 2 - More Providers + HTTP REST serve](../0002-slice-2-providers-http.md)
- Existing benchmark plan: [Slice 6 - Eval Harness + Public Benchmark + QualityStrategy](../0006-slice-6-eval-benchmark.md)

## Plan Set

| # | Plan | Purpose | Source Plans Used |
|---|---|---|---|
| 0001 | [Core Engine + CLI + MCP](0001-core-engine-cli-mcp.md) | Build the local package, models, config, routing, executor, CLI, and MCP server. | Slice 1 |
| 0002 | [Two Provider Adapters](0002-two-provider-adapters.md) | Add Firecrawl and Exa adapters with mocked unit tests and optional live tests. | Slice 2, trimmed |
| 0003 | [Local Workload Benchmark](0003-local-workload-benchmark.md) | Add `trawl bench`, deterministic scoring, JSON results, and Markdown report rendering. | Slice 6, trimmed |
| 0004 | [Open-Source Launch Readiness](0004-open-source-launch-readiness.md) | Add examples, README, contribution notes, launch checklist, and validation gates. | Slices 1, 2, 6 plus product spec |

## Execution Order

Run the plans in order. Each plan assumes the previous plan is implemented and green.

1. `0001-core-engine-cli-mcp.md`
2. `0002-two-provider-adapters.md`
3. `0003-local-workload-benchmark.md`
4. `0004-open-source-launch-readiness.md`

## Explicitly Deferred

The following existing plans are not part of MVP 1:

- [Slice 3 - Control Plane I](../0003-slice-3-control-plane.md)
- [Slice 4 - `trawl login` + sync-down](../0004-slice-4-login-sync.md)
- [Slice 5 - Quota tracker + usage reporting](../0005-slice-5-quota-usage.md)
- [Slice 7 - Signed leases + billing](../0007-slice-7-leases-billing.md)
- [Slice 8 - Next.js dashboard](../0008-slice-8-dashboard.md)

Do not implement those slices until the validation gates in the MVP spec are met and the product
direction is explicitly updated.

## MVP 1 Definition Of Done

MVP 1 is ready when:

- `trawl init` creates a local config.
- `trawl providers` shows provider capability and key status without printing secrets.
- `trawl search` and `trawl scrape` work through the same engine.
- Firecrawl and Exa are available as real provider adapters.
- routing filters disabled and unsupported providers.
- fallback works when the first provider fails.
- `trawl mcp` exposes working `search` and `scrape` tools over stdio.
- `trawl bench examples/workload.json --out report.md` writes a local Markdown report.
- unit tests run without real provider keys.
- live provider tests are documented and opt-in.
- README gets a new developer to first successful local use in under 10 minutes.

---
[Plans index](../README.md) - [MVP product spec](../../report/open-source-mvp-product-spec.md)
