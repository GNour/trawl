---
title: "06 · Testing strategy"
tags:
  - type/doc
  - status/in-progress
  - topic/backend
  - topic/system-design
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# 06 · Testing strategy

The engine is a pure library, so the bulk of value is covered by **fast, offline** unit /
contract tests. Network is mocked everywhere except a single end-to-end happy path.

- **Adapter contract tests** — one shared suite every adapter must pass (recorded provider
  response → valid normalized output). VCR-style fixtures: fast, offline, deterministic. The
  safety net that makes "add a provider" low-risk — critical for community-contributed adapters.
- **Router / quota / quality unit tests** — pure functions: given policy + quota state (+
  benchmark defaults), assert the exact ordered plan (over-quota skipped, fallback order,
  window reset). No network.
- **Executor tests** — simulate failures / timeouts / 429s; assert correct fallback, structured
  errors, and that a usage event is always emitted.
- **Surface smoke tests** — CLI, SDK, HTTP, and **MCP tool call** all hit the same engine and
  return normalized output (one fake adapter behind all four).
- **Control-plane tests** — config/key encryption round-trip, sync endpoint correctness,
  usage/signal ingestion aggregation, lease issuance + decrement.
- **Eval harness tests** — scoring pipeline determinism on fixed fixtures; benchmark output
  shape.
- **One end-to-end happy path** — `login → sync → search` against a sandbox / fake provider.

## Note on quota consistency

Across multiple machines the count is **eventually consistent**, so in rare cases a user may
spill a handful of calls past a free cap. Accepted trade-off for free-tier optimization — it
keeps the cloud off the critical path. See [[03-architecture#Error handling & resilience|Architecture → error handling]].

---
[[05-roadmap|← Roadmap]] · [[docs/README|Index]] · [[07-open-questions|Next: Open questions →]]
