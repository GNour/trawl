import os

import pytest

from trawl.providers.crawl4ai import Crawl4AIAdapter
from trawl.providers.exa import ExaAdapter
from trawl.providers.firecrawl import FirecrawlAdapter


@pytest.mark.skipif(not os.environ.get("FIRECRAWL_API_KEY"), reason="FIRECRAWL_API_KEY not set")
def test_live_firecrawl_search():
    response = FirecrawlAdapter(os.environ["FIRECRAWL_API_KEY"]).search(
        "OpenAI structured outputs", max_results=1
    )
    assert response.provider == "firecrawl"


@pytest.mark.skipif(not os.environ.get("EXA_API_KEY"), reason="EXA_API_KEY not set")
def test_live_exa_search():
    response = ExaAdapter(os.environ["EXA_API_KEY"]).search(
        "OpenAI structured outputs", max_results=1
    )
    assert response.provider == "exa"


@pytest.mark.skipif(
    not os.environ.get("CRAWL4AI_LIVE_TEST_URL"), reason="CRAWL4AI_LIVE_TEST_URL not set"
)
def test_live_crawl4ai_scrape():
    adapter = Crawl4AIAdapter(base_url=os.environ["CRAWL4AI_LIVE_TEST_URL"])
    document = adapter.scrape("https://example.com")
    assert document.provider == "crawl4ai"
