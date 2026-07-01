---
title: "Lesson 0011 - HTTP Adapters With httpx And respx"
tags:
  - type/note
  - status/evergreen
  - topic/python
  - topic/backend
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Lesson 0011 - HTTP Adapters With httpx And respx

## What Is The Concept?

`FirecrawlAdapter` and `ExaAdapter` are the first code in `trawl` that actually calls the network,
using `httpx` (a modern HTTP client). Testing them without a real network call — or a real, billed
API key — uses `respx`, a library that intercepts `httpx` requests inside a test and returns a
fake response you control.

## Why Do We Need It In `trawl`?

Both adapters do the same four things: build a request, send it, check the status code, and
reshape the provider's JSON into `trawl`'s canonical models (`SearchResult`/`Document`). Testing
that reshaping logic is the actual goal — it should not depend on Firecrawl's or Exa's servers
being up, fast, or free to call every time the test suite runs.

## What Syntax Did We Use?

```python
import httpx

response = httpx.post(
    f"{self.base_url}/search",
    headers=self._headers(),
    json={"query": query, "limit": max_results},
    timeout=30,
)
if response.status_code >= 400:
    raise ProviderError("firecrawl", "search", response.text, response.status_code)
data = response.json().get("data", [])
```

```python
import respx


@respx.mock
def test_firecrawl_search_normalizes_results():
    respx.post("https://api.firecrawl.dev/v1/search").mock(
        return_value=httpx.Response(200, json={"data": [...]})
    )
    response = FirecrawlAdapter("key").search("agent search", max_results=2)
    assert response.results[0].title == "A"
```

- `httpx.post(url, headers=..., json=..., timeout=...)` — `json=` automatically serializes the
  dict and sets the `Content-Type` header; `timeout=` is a hard ceiling so a hung provider can't
  hang `trawl` forever.
- `@respx.mock` intercepts every `httpx` call made inside the decorated test. `respx.post(url).mock
  (return_value=...)` says "when something POSTs to this exact URL, return this fake response
  instead of hitting the network." No real HTTP traffic happens.
- Both adapters build results with a defensive `item.get("title") or item.get("url", "")` chain —
  provider JSON isn't guaranteed to have every field, so we fall back rather than raise `KeyError`
  on a slightly-different response shape.
- Note the *filter* on both list comprehensions: `for item in data if item.get("url")` — an item
  with no URL at all is silently skipped rather than producing a `SearchResult` with an empty URL.

## What Mistake Should We Avoid?

- Writing a "unit test" that actually calls the real provider API. That's an **integration test**
  wearing a unit test's clothes — slow, flaky (network, rate limits), and it costs real API credits
  every time you run your test suite, including in CI on every commit. Mock the HTTP boundary
  instead, and keep a *separate*, explicitly-opt-in live test for the real thing (next lesson).
- Trusting a provider's response shape blindly (`item["title"]` instead of `item.get("title")`).
  A provider changing its response format shouldn't turn into an unhandled `KeyError` deep inside
  an adapter — it should either degrade gracefully or surface as a clear `ProviderError`.

## How Can I Practice It?

- Temporarily change the mocked response in `test_firecrawl_search_normalizes_results` to omit
  `"url"` from one item, rerun the test, and confirm that item is silently dropped from
  `response.results` rather than crashing.
- Write a new mocked test for a response shape neither adapter currently handles well (e.g. Exa
  returning `results: []`) and confirm the adapter degrades sensibly.

---
[[learning-path/python/lessons/README|Lessons]]
