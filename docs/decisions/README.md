---
status: status/evergreen
type: type/doc
topics: [topic/system-design]
ai: [ai/ready]
source: "internal — trawl design sessions (2026-06-30)"
created: 2026-06-30
updated: 2026-07-01
---

# Architecture Decision Records

Each ADR captures one significant decision: the **context**, the **decision**, the
**alternatives** considered, and the **consequences**. They preserve the *why* so future-us
(and new teammates) don't relitigate settled questions.

Format: lightweight [MADR](https://adr.github.io/madr/)-style. Status is `Accepted` unless noted.

| # | Decision | Status |
|---|----------|--------|
| [0001](0001-business-model.md) | Hybrid business model — BYOK + subscription now, managed-resale later | Accepted |
| [0002](0002-v1-wedge.md) | v1 wedge is search + scrape | Accepted |
| [0003](0003-routing.md) | Policy-based routing via a pluggable strategy interface | Accepted |
| [0004](0004-surface.md) | Primary surface is API + CLI/SDK/MCP; web app is a control panel | Accepted |
| [0005](0005-data-path.md) | Local hot path + cloud control plane | Accepted |
| [0006](0006-stack.md) | Python core + Next.js dashboard | Accepted |
| [0007](0007-engine-form-factor.md) | Engine = library + CLI + `serve` (HTTP + MCP) over one core | Accepted |
| [0008](0008-key-custody.md) | Server-side envelope encryption for provider keys | Accepted |
| [0009](0009-onboarding.md) | Guided web wizard + sync-down onboarding | Accepted |
| [0010](0010-quota-routing.md) | Ordered, quota-aware routing (drain free tiers) | Accepted |
| [0011](0011-moat.md) | Moat = routing intelligence (primary) + second-brain lock-in (later) | Accepted |
| [0012](0012-telemetry.md) | Signals-not-content telemetry; privacy-max vs intelligence tiers | Accepted |
| [0013](0013-quality-signal.md) | Quality signal = offline eval harness + public benchmark | Accepted |
| [0014](0014-icp.md) | ICP = builders/developers, infra-first | Accepted |
| [0015](0015-monetization.md) | Sell intelligence + reliability; resale as overflow valve | Accepted |
| [0016](0016-open-core.md) | Open-core distribution (open plumbing, closed brain) | Accepted |
| [0017](0017-pricing-enforcement.md) | Free/Pro tiers; trawl-call metering; signed-lease enforcement | Accepted |
| [0018](0018-name.md) | Name the product **trawl** | Accepted |
| [0019](0019-brand-direction.md) | Brand direction "Signal" + Converge logo | Accepted |

---
[← Open questions](../07-open-questions.md) · [Docs index](../README.md)
