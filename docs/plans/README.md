---
status: status/in-progress
type: type/project
topics: [topic/backend]
ai: [ai/ready]
source: "internal — trawl design sessions (2026-06-30)"
created: 2026-06-30
updated: 2026-06-30
---

# Implementation plans

Detailed, sequenced build plans for trawl, written one **vertical slice** at a time (the v1 is
too large for a single monolithic plan).

## Slices

| # | Plan | Status |
|---|------|--------|
| 0001 | [Slice 1 — Core Engine + CLI + MCP (local-only)](0001-slice-1-core-cli-mcp.md) | Ready to execute |
| 0002 | [Slice 2 — More Providers + HTTP REST serve](0002-slice-2-providers-http.md) | Ready to execute (after Slice 1) |
| 0003 | [Slice 3 — Control Plane I (auth, keys, sync)](0003-slice-3-control-plane.md) | Ready to execute (after Slice 2) |
| 0004 | [Slice 4 — `trawl login` + sync-down](0004-slice-4-login-sync.md) | Ready to execute (after Slice 3) |
| 0005 | [Slice 5 — Quota tracker + QuotaAwareStrategy + usage reporting](0005-slice-5-quota-usage.md) | Ready to execute (after Slices 1, 3, 4) |
| 0006 | [Slice 6 — Eval harness + public benchmark + QualityStrategy (hero)](0006-slice-6-eval-benchmark.md) | Ready to execute (after Slice 2; pairs with Slice 3) |
| 0007 | [Slice 7 — Signed leases + Free/Pro enforcement + Stripe billing](0007-slice-7-leases-billing.md) | Ready to execute (after Slices 3, 4, 5) |
| 0008 | [Slice 8 — Next.js dashboard (setup wizard, order + quota caps, usage, billing)](0008-slice-8-dashboard.md) | Ready to execute (after Slices 3, 5, 7) |

> **Slice 1 — "One provider, end to end, local-only":** the core engine (adapter interface +
> normalization + executor + `PriorityStrategy`) with a *single* provider adapter (Tavily),
> exposed through the **CLI** and the **MCP server**, config from a local file (no cloud yet).
> Proves the load-bearing architecture and gives a working `trawl search` + MCP tool on day one.

See [v1 Scope](../04-v1-scope.md) and [Architecture](../03-architecture.md). Plans land here as
`NNNN-slice-name.md`.

---
[Docs index](../README.md)
