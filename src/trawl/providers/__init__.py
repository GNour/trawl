from trawl.providers.base import BaseAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {}
