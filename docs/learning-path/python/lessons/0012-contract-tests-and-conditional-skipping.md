---
title: "Lesson 0012 - Contract Tests And Conditional Skipping"
tags:
  - type/note
  - status/evergreen
  - topic/python
  - topic/tooling
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Lesson 0012 - Contract Tests And Conditional Skipping

## What Is The Concept?

Two small testing patterns introduced alongside the provider adapters:

- A **contract test** (`tests/test_adapter_contract.py`) that doesn't test one specific class —
  it loops over *every* adapter in `ADAPTER_REGISTRY` and checks they all follow the same rules.
- `pytest.mark.skipif`, which skips a test (reporting it as skipped, not failed) when some
  condition isn't met — here, when a live provider API key isn't set in the environment.

## Why Do We Need It In `trawl`?

As more providers get added later, a contract test catches "adapter #6 forgot to set
`capabilities`" automatically, without writing a new test for every new adapter. And the live
provider tests (`test_live_providers.py`) are genuinely useful — they prove the mocked unit tests
actually match reality — but they cost real API credits and require real keys, so they must never
block a contributor who doesn't have Firecrawl/Exa accounts, and never silently run (and spend
money) in CI without someone deciding to provide keys.

## What Syntax Did We Use?

```python
def test_registered_adapters_define_name_and_capabilities():
    for name, adapter_cls in ADAPTER_REGISTRY.items():
        assert adapter_cls.name == name
        assert adapter_cls.capabilities
        assert adapter_cls.capabilities <= {SEARCH, SCRAPE}
```

- `ADAPTER_REGISTRY.items()` — iterates `(key, value)` pairs of a dict. This test's assertions
  apply to *every* registered adapter class, present or future, without hard-coding "firecrawl" or
  "exa" by name.
- `adapter_cls.capabilities <= {SEARCH, SCRAPE}` — set comparison; `<=` on sets means "is a subset
  of." Every adapter's capabilities must be drawn only from the known set, never something else.

```python
@pytest.mark.skipif(not os.environ.get("FIRECRAWL_API_KEY"), reason="FIRECRAWL_API_KEY not set")
def test_live_firecrawl_search():
    response = FirecrawlAdapter(os.environ["FIRECRAWL_API_KEY"]).search(...)
    assert response.provider == "firecrawl"
```

- `@pytest.mark.skipif(condition, reason=...)` — if `condition` is true at collection time, pytest
  reports this test as **SKIPPED** (not failed, not passed) and never runs its body. The `reason`
  shows up in verbose test output, so it's clear *why* it didn't run.
- `not os.environ.get("FIRECRAWL_API_KEY")` — `os.environ.get` returns `None` (falsy) if the
  variable isn't set, so this reads as "skip unless the key is actually present."

## What Mistake Should We Avoid?

- Hard-coding a contract test to name every current adapter (`assert FirecrawlAdapter.name ==
  "firecrawl"` twice, once per class) instead of iterating the registry. That works today but
  silently stops covering new adapters unless someone remembers to add another line by hand.
- Making a live test fail (rather than skip) when a key is missing. A hard failure would block
  every contributor without provider accounts from ever seeing a fully-green test suite — the
  entire reason `skipif` exists here instead of a plain `assert`.

## How Can I Practice It?

- Run `pytest tests/providers/test_live_providers.py -v` with no env vars set and read the
  `SKIPPED` output, including the `reason` text.
- Set `FIRECRAWL_API_KEY` to a real key temporarily and rerun — watch the same test actually
  execute a real network call instead of skipping.
- Write (on paper, no need to run it) what the contract test would need to check if a future
  adapter added a *new* capability beyond `search`/`scrape` — would the current subset check even
  notice?

---
[[learning-path/python/lessons/README|Lessons]]
