import asyncio

from trawl.mcp_server import mcp, run_stdio


def test_mcp_server_registers_search_scrape_and_crawl_tools():
    tools = asyncio.run(mcp.list_tools())
    names = {tool.name for tool in tools}

    assert names == {"search", "scrape", "crawl"}


def test_run_stdio_is_defined():
    assert callable(run_stdio)
