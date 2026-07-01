---
title: "07 · Open questions / TBD"
tags:
  - type/question
  - status/todo
  - topic/system-design
  - ai/needs-cleanup
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# 07 · Open questions / TBD

Things deliberately left open. None block v1 architecture.

- **Exact pricing tiers & free-tier limits** — the numbers (trawl-calls/month on Free, Pro
  price, lease sizes). Does not affect architecture. See [[04-v1-scope#Pricing|Pricing]].
- **Local result-store technology** — for the Phase 3 [[05-roadmap|second brain]]; v1 only
  stores usage events / derived signals, not results.
- **Which providers support OAuth "connect"** — determines Phase 2 onboarding scope.
- **Benchmark category taxonomy** — the initial set of query categories (finance, software,
  news, web, …) and golden-set sizing for the [[01-strategy#How the routing intelligence learns (the quality signal)|eval harness]].
- **Repo directory + external names** — the package/module is `trawl` throughout the implemented
  MVP 1 code (`src/trawl/`, `pip install -e .`, `pyproject.toml` name). The top-level project
  directory is still named `crawlme/` on disk — rename it manually outside an active session
  (`mv crawlme trawl` / `git mv` isn't needed — Git tracks contents, not the root dir name).
  **Confirmed 2026-07-01: `trawl` is not available.** PyPI already has an unrelated package named
  `trawl` (a "Python port of Ruby Rake" build tool, v0.2.1). GitHub already has at least two
  active, starred repos named exactly `trawl` — one (182 stars) is a self-hosted scraping engine,
  conceptually close enough to this project to cause real confusion if published under the same
  name. **This now blocks publishing (PyPI) and public launch (GitHub) under the name `trawl` as
  currently used throughout `pyproject.toml` and `src/trawl/`** — a rename decision is needed
  before release, not just a directory rename.
- **License choice** — Apache-2.0 vs MIT for the open-core plumbing. See
  [[01-strategy#Distribution — open-core|open-core]].

---
[[06-testing|← Testing]] · [[docs/README|Index]] · [[decisions/README|Decisions →]]
