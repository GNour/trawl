# Implementation plans

Detailed, sequenced build plans for trawl, written one **vertical slice** at a time (the v1 is
too large for a single monolithic plan).

Planned first slice:

> **Slice 1 — "One provider, end to end, local-only":** the core engine (adapter interface +
> normalization + executor + `PriorityStrategy`) with a *single* provider adapter, exposed
> through the **CLI** and the **MCP server**, config from a local file (no cloud yet). Proves
> the load-bearing architecture and gives a working `trawl search` + MCP tool on day one.

See [v1 Scope](../04-v1-scope.md) and [Architecture](../03-architecture.md). Plans land here as
`NNNN-slice-name.md`.

---
[Docs index](../README.md)
