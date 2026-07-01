class PriorityRouter:
    def __init__(self, order: list[str]):
        self.order = order

    def plan(
        self,
        capability: str,
        enabled: list[str],
        capabilities: dict[str, set[str]],
        forced: str | None = None,
    ) -> list[str]:
        eligible = [name for name in enabled if capability in capabilities.get(name, set())]
        if forced:
            return [forced] if forced in eligible else []

        ordered = [name for name in self.order if name in eligible]
        remaining = [name for name in eligible if name not in ordered]
        return ordered + remaining
