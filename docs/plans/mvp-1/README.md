---
title: "MVP 1 Implementation Plans"
tags:
  - type/project
  - status/evergreen
  - topic/backend
  - topic/ai
  - topic/open-source
  - ai/ready
source: derived from docs/plans and docs/report/open-source-mvp-product-spec.md
created: 2026-07-01
updated: 2026-07-02
---

# MVP 1 Implementation Plans

> **Status: implemented.** All four plans below have been built, tested, and verified end to end
> (clean-venv install, `trawl init`, `trawl bench`). See the
> [[learning-path/python/00-progress|Python learning path]] for the full build log, including two
> real bugs found and fixed and one design trade-off resolved along the way.

> [!info] This directory is a frozen snapshot of what MVP 1 shipped
> The Definition of Done below (and the "exactly the MVP providers" gate in
> [[plans/mvp-1/0002-two-provider-adapters|0002]]) describes MVP 1 as verified, not trawl's
> current state. A third provider and a new `crawl` capability were added afterward — see
> [[decisions/0020-crawl4ai-adapter|ADR-0020]] and [[plans/mvp-1.1/README|mvp-1.1]].

MVP 1 is the lean open-source version of `trawl`: a local developer tool for routing AI-agent
search and scrape calls across provider APIs, exposing the same core through CLI and MCP, and
letting developers benchmark their own workloads.

This directory is intentionally separate from the larger platform plans in `docs/plans/`. The
source plans remain useful references, but MVP 1 cuts cloud, billing, dashboard, telemetry upload,
signed leases, hosted sync, and learned routing.

## Source Inputs

- Product spec: [[report/open-source-mvp-product-spec|Open-Source MVP Product Spec]]
- Existing base plan: [[plans/0001-slice-1-core-cli-mcp|Slice 1 - Core Engine + CLI + MCP]]
- Existing provider plan: [[plans/0002-slice-2-providers-http|Slice 2 - More Providers + HTTP REST serve]]
- Existing benchmark plan: [[plans/0006-slice-6-eval-benchmark|Slice 6 - Eval Harness + Public Benchmark + QualityStrategy]]

## Plan Set

| # | Plan | Purpose | Source Plans Used |
|---|---|---|---|
| 0001 | [[plans/mvp-1/0001-core-engine-cli-mcp|Core Engine + CLI + MCP]] | Build the local package, models, config, routing, executor, CLI, and MCP server. | Slice 1 |
| 0002 | [[plans/mvp-1/0002-two-provider-adapters|Two Provider Adapters]] | Add Firecrawl and Exa adapters with mocked unit tests and optional live tests. | Slice 2, trimmed |
| 0003 | [[plans/mvp-1/0003-local-workload-benchmark|Local Workload Benchmark]] | Add `trawl bench`, deterministic scoring, JSON results, and Markdown report rendering. | Slice 6, trimmed |
| 0004 | [[plans/mvp-1/0004-open-source-launch-readiness|Open-Source Launch Readiness]] | Add examples, README, contribution notes, launch checklist, and validation gates. | Slices 1, 2, 6 plus product spec |

## Execution Order

Run the plans in order. Each plan assumes the previous plan is implemented and green.

1. `0001-core-engine-cli-mcp.md`
2. `0002-two-provider-adapters.md`
3. `0003-local-workload-benchmark.md`
4. `0004-open-source-launch-readiness.md`

## Explicitly Deferred

The following existing plans are not part of MVP 1:

- [[plans/0003-slice-3-control-plane|Slice 3 - Control Plane I]]
- [[plans/0004-slice-4-login-sync|Slice 4 - `trawl login` + sync-down]]
- [[plans/0005-slice-5-quota-usage|Slice 5 - Quota tracker + usage reporting]]
- [[plans/0007-slice-7-leases-billing|Slice 7 - Signed leases + billing]]
- [[plans/0008-slice-8-dashboard|Slice 8 - Next.js dashboard]]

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
[[plans/README|Plans index]] - [[report/open-source-mvp-product-spec|MVP product spec]]
