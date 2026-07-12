---
title: "Implementation plans"
tags:
  - type/project
  - status/in-progress
  - topic/backend
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-12
---

# Implementation plans

Detailed, sequenced build plans for trawl, written one **vertical slice** at a time (the v1 is
too large for a single monolithic plan).

## Slices

| #    | Plan                                  | Status                                                                           |                                                      |
| ---- | ------------------------------------- | -------------------------------------------------------------------------------- | ---------------------------------------------------- |
| 0001 | [[plans/0001-slice-1-core-cli-mcp]]   | Slice 1 — Core Engine + CLI + MCP (local-only)]]                                 | Ready to execute                                     |
| 0002 | [[plans/0002-slice-2-providers-http]] | Slice 2 — More Providers + HTTP REST serve]]                                     | Ready to execute (after Slice 1)                     |
| 0003 | [[plans/0003-slice-3-control-plane]]  | Slice 3 — Control Plane I (auth, keys, sync)]]                                   | Implemented; pending merge                            |
| 0004 | [[plans/0004-slice-4-login-sync]]     | Slice 4 — `trawl login` + sync-down]]                                            | Ready to execute (after Slice 3)                     |
| 0005 | [[plans/0005-slice-5-quota-usage]]    | Slice 5 — Quota tracker + QuotaAwareStrategy + usage reporting]]                 | Ready to execute (after Slices 1, 3, 4)              |
| 0006 | [[plans/0006-slice-6-eval-benchmark]] | Slice 6 — Eval harness + public benchmark + QualityStrategy (hero)]]             | Ready to execute (after Slice 2; pairs with Slice 3) |
| 0007 | [[plans/0007-slice-7-leases-billing]] | Slice 7 — Signed leases + Free/Pro enforcement + Stripe billing]]                | Ready to execute (after Slices 3, 4, 5)              |
| 0008 | [[plans/0008-slice-8-dashboard]]      | Slice 8 — Next.js dashboard (setup wizard, order + quota caps, usage, billing)]] | Ready to execute (after Slices 3, 5, 7)              |

> **Slice 1 — "One provider, end to end, local-only":** the core engine (adapter interface +
> normalization + executor + `PriorityStrategy`) with a *single* provider adapter (Tavily),
> exposed through the **CLI** and the **MCP server**, config from a local file (no cloud yet).
> Proves the load-bearing architecture and gives a working `trawl search` + MCP tool on day one.

See [[04-v1-scope|v1 Scope]] and [[03-architecture|Architecture]]. Plans land here as
`NNNN-slice-name.md`.

---
[[docs/README|Docs index]]
