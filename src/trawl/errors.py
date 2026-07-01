class TrawlError(Exception):
    """Base error for expected trawl failures."""


def _safe_message(message: str) -> str:
    redacted = message
    for marker in ("sk-", "key_", "secret"):
        if marker in redacted.lower():
            return "provider returned an authentication or request error"
    return redacted


class ConfigError(TrawlError):
    pass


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


class AllProvidersFailed(TrawlError):
    def __init__(self, capability: str, attempts: list[str]):
        self.capability = capability
        self.attempts = attempts
        super().__init__(f"{capability} failed for all attempted providers: {', '.join(attempts)}")
