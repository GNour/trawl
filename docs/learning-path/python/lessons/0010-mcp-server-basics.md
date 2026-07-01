---
title: "Lesson 0010 - MCP Server Basics"
tags:
  - type/note
  - status/evergreen
  - topic/python
  - topic/ai
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Lesson 0010 - MCP Server Basics

## What Is The Concept?

MCP (Model Context Protocol) is a standard way to expose tools to an AI agent. `trawl.mcp_server`
uses `FastMCP` (from the `mcp` package) to expose `search` and `scrape` as callable tools an agent
client can discover and invoke over stdio — the same two operations the CLI exposes, described in
a shape agents understand.

## Why Do We Need It In `trawl`?

trawl's whole pitch is "the same routing engine, usable from a terminal *or* from inside an AI
agent." The MCP server is how the second half works: run `trawl mcp`, point an MCP-aware agent
client at the process's stdio, and it can call `search`/`scrape` as tools — without the agent
needing to know anything about providers, fallback, or config.

## What Syntax Did We Use?

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("trawl")


@mcp.tool()
def search(query: str, max_results: int = 5) -> dict:
    return _engine().search(query, max_results=max_results).model_dump()


@mcp.tool()
def scrape(url: str) -> dict:
    return _engine().scrape(url).model_dump()


def run_stdio():
    mcp.run()
```

- `@mcp.tool()` registers the function as an MCP tool *and* leaves the function itself completely
  usable as a normal Python function — confirmed directly:
  `from trawl.mcp_server import search; search("query")` still works outside of any MCP client.
- `.model_dump()` (no `_json`, unlike the CLI's `.model_dump_json()`) returns a plain Python `dict`
  rather than a JSON string — the MCP protocol layer handles serialization itself, so the tool
  function just needs to return a plain data structure.
- `mcp.run()` starts the actual stdio server loop; it's only called from `run_stdio()`, itself only
  called from the CLI's `mcp` command — so simply importing `trawl.mcp_server` (e.g. in a test)
  never starts a server or blocks.

## What Mistake Should We Avoid?

- Duplicating the `Engine` call logic between `cli.py` and `mcp_server.py` in a way that could
  drift apart. Both call `_engine().search(...)` / `_engine().scrape(...)` the same way — the only
  difference is how the result gets serialized for each surface (JSON string for the terminal,
  dict for the protocol).
- Assuming `@mcp.tool()` always leaves the function directly callable — that happened to be true
  for this version of the `mcp` package (verified by actually calling `search(...)` outside of
  MCP), but it's a detail of `FastMCP`'s implementation, not a guarantee of the decorator pattern in
  general. Worth re-checking if the `mcp` package version changes.

## How Can I Practice It?

- In a scratch script: `from trawl.mcp_server import mcp; import asyncio;
  print(asyncio.run(mcp.list_tools()))` — see the actual tool metadata (name, description, input
  schema) that an agent client would receive.
- Explain, in your own words, why `mcp_server.py`'s tools return `.model_dump()` (a dict) while
  `cli.py`'s commands print `.model_dump_json()` (a string) for what is otherwise the same
  underlying `Engine` call.

---
[[learning-path/python/lessons/README|Lessons]]
