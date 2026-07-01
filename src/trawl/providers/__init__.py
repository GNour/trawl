from trawl.providers.base import BaseAdapter
from trawl.providers.exa import ExaAdapter
from trawl.providers.firecrawl import FirecrawlAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    "firecrawl": FirecrawlAdapter,
    "exa": ExaAdapter,
}
