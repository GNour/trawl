from trawl.providers.base import BaseAdapter
from trawl.providers.crawl4ai import Crawl4AIAdapter
from trawl.providers.exa import ExaAdapter
from trawl.providers.firecrawl import FirecrawlAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    "firecrawl": FirecrawlAdapter,
    "exa": ExaAdapter,
    "crawl4ai": Crawl4AIAdapter,
}
