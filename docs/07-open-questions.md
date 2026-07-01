---
status: status/todo
type: type/question
topics: [topic/system-design]
ai: [ai/needs-cleanup]
source: "internal — trawl design sessions (2026-06-30)"
created: 2026-06-30
updated: 2026-07-01
---

# 07 · Open questions / TBD

Things deliberately left open. None block v1 architecture.

- **Exact pricing tiers & free-tier limits** — the numbers (trawl-calls/month on Free, Pro
  price, lease sizes). Does not affect architecture. See [Pricing](04-v1-scope.md#pricing).
- **Local result-store technology** — for the Phase 3 [second brain](05-roadmap.md); v1 only
  stores usage events / derived signals, not results.
- **Which providers support OAuth "connect"** — determines Phase 2 onboarding scope.
- **Benchmark category taxonomy** — the initial set of query categories (finance, software,
  news, web, …) and golden-set sizing for the [eval harness](01-strategy.md#how-the-routing-intelligence-learns-the-quality-signal).
- **Repo directory + external names** — the package/module is already `trawl` throughout the
  plans (`src/trawl/`, `pipx install trawl`). The only remnant is the top-level project
  directory, still named `crawlme/` on disk — rename it manually outside an active session
  (`mv crawlme trawl` / `git mv` isn't needed — Git tracks contents, not the root dir name).
  Still to confirm: **PyPI** package name and **GitHub** repo name availability for `trawl`.
- **License choice** — Apache-2.0 vs MIT for the open-core plumbing. See
  [open-core](01-strategy.md#distribution--open-core).

---
[← Testing](06-testing.md) · [Index](README.md) · [Decisions →](decisions/README.md)
