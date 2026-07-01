---
title: "Lesson 0005 - Exceptions And Custom Errors"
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

# Lesson 0005 - Exceptions And Custom Errors

## What Is The Concept?

Python lets you define your own exception types by subclassing `Exception` (or any exception).
`trawl` builds a small hierarchy: `TrawlError` is the common base, with `ConfigError`,
`ProviderError`, and `AllProvidersFailed` as specific subclasses. Since Python exceptions are just
classes, they can carry their own data (`ProviderError.provider`, `.capability`, `.status_code`) in
addition to the string message every exception has.

## Why Do We Need It In `trawl`?

Without custom exceptions, a caller catching errors from `trawl` would have to catch generic types
like `ValueError` or `ConnectionError` and guess what went wrong from the message text. With
`TrawlError` as a common base:

- `except TrawlError:` catches *any* expected trawl failure in one line.
- `except ProviderError as e: print(e.provider, e.status_code)` gets structured detail instead of
  string-parsing an error message.
- A generic `except Exception` still catches real bugs (a typo, a `None` where a value was
  expected) separately from *expected* failure modes trawl already knows how to describe.

`ProviderError` also actively **redacts secrets**. A provider's raw HTTP error text might contain
the rejected API key. `_safe_message` scans for markers (`sk-`, `key_`, `secret`) and swaps the
entire message for a generic one rather than risk that key ending up in a log file or terminal.

## What Syntax Did We Use?

```python
class TrawlError(Exception):
    """Base error for expected trawl failures."""


def _safe_message(message: str) -> str:
    redacted = message
    for marker in ("sk-", "key_", "secret"):
        if marker in redacted.lower():
            return "provider returned an authentication or request error"
    return redacted


class ProviderError(TrawlError):
    def __init__(
        self,
        provider: str,
        capability: str,
        message: str,
        status_code: int | None = None,
    ):
        self.provider = provider
        self.capability = capability
        self.status_code = status_code
        self.safe_message = _safe_message(message)
        super().__init__(f"{provider} {capability} failed: {self.safe_message}")
```

- `class ProviderError(TrawlError):` — inheritance; `ProviderError` *is a* `TrawlError`, which
  *is an* `Exception`. Catching any ancestor catches this too.
- Overriding `__init__` to accept extra structured fields, then calling `super().__init__(msg)` so
  the built-in `str(exception)` still produces a sensible message — this is what
  `test_provider_error_masks_secret_values` checks via `str(err)`.
- `_safe_message` is a **module-level function**, not a method — it doesn't need access to `self`,
  so it isn't one. Not everything related to a class has to live inside the class.

## What Mistake Should We Avoid?

- Putting the real error text straight into the exception message without checking it first. It's
  tempting to just do `super().__init__(message)` — but that's exactly how a leaked API key ends up
  in a stack trace someone pastes into a public bug report.
- Catching bare `except Exception` everywhere "to be safe." That also hides real bugs (typos,
  `AttributeError` from a mistake) as if they were expected failures. Catch specific `TrawlError`
  subclasses for expected failure paths; let unexpected exceptions propagate.

## How Can I Practice It?

- Write a tiny script that raises `ProviderError("exa", "search", "401 Unauthorized: key sk-abc123")`
  and prints `str(err)` — confirm the key never appears in the output.
- Write `try: ... except TrawlError: ...` around code that might raise `ConfigError` *or*
  `ProviderError`, and confirm one `except` clause catches both, without listing each subclass.

---
[[learning-path/python/lessons/README|Lessons]]
