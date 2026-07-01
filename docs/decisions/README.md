---
title: "Architecture Decision Records"
tags:
  - type/doc
  - status/evergreen
  - topic/system-design
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-02
---

# Architecture Decision Records

Each ADR captures one significant decision: the **context**, the **decision**, the
**alternatives** considered, and the **consequences**. They preserve the *why* so future-us
(and new teammates) don't relitigate settled questions.

Format: lightweight [MADR](https://adr.github.io/madr/)-style. Status is `Accepted` unless noted.

| # | Decision | Status |
|---|----------|--------|
| [[decisions/0001-business-model|0001]] | Hybrid business model — BYOK + subscription now, managed-resale later | Accepted |
| [[decisions/0002-v1-wedge|0002]] | v1 wedge is search + scrape | Accepted |
| [[decisions/0003-routing|0003]] | Policy-based routing via a pluggable strategy interface | Accepted |
| [[decisions/0004-surface|0004]] | Primary surface is API + CLI/SDK/MCP; web app is a control panel | Accepted |
| [[decisions/0005-data-path|0005]] | Local hot path + cloud control plane | Accepted |
| [[decisions/0006-stack|0006]] | Python core + Next.js dashboard | Accepted |
| [[decisions/0007-engine-form-factor|0007]] | Engine = library + CLI + `serve` (HTTP + MCP) over one core | Accepted |
| [[decisions/0008-key-custody|0008]] | Server-side envelope encryption for provider keys | Accepted |
| [[decisions/0009-onboarding|0009]] | Guided web wizard + sync-down onboarding | Accepted |
| [[decisions/0010-quota-routing|0010]] | Ordered, quota-aware routing (drain free tiers) | Accepted |
| [[decisions/0011-moat|0011]] | Moat = routing intelligence (primary) + second-brain lock-in (later) | Accepted |
| [[decisions/0012-telemetry|0012]] | Signals-not-content telemetry; privacy-max vs intelligence tiers | Accepted |
| [[decisions/0013-quality-signal|0013]] | Quality signal = offline eval harness + public benchmark | Accepted |
| [[decisions/0014-icp|0014]] | ICP = builders/developers, infra-first | Accepted |
| [[decisions/0015-monetization|0015]] | Sell intelligence + reliability; resale as overflow valve | Accepted |
| [[decisions/0016-open-core|0016]] | Open-core distribution (open plumbing, closed brain) | Accepted |
| [[decisions/0017-pricing-enforcement|0017]] | Free/Pro tiers; trawl-call metering; signed-lease enforcement | Accepted |
| [[decisions/0018-name|0018]] | Name the product **trawl** | Accepted |
| [[decisions/0019-brand-direction|0019]] | Brand direction "Signal" + Converge logo | Accepted |
| [[decisions/0020-crawl4ai-adapter|0020]] | Add a self-hosted Crawl4AI adapter and un-defer crawl, scoped to it | Accepted |

---
[[07-open-questions|← Open questions]] · [[docs/README|Docs index]]
