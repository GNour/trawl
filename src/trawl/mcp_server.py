from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from trawl.config import load_config
from trawl.engine import Engine

mcp = FastMCP("trawl")


def _engine() -> Engine:
    return Engine.from_config(load_config())


@mcp.tool()
def search(query: str, max_results: int = 5) -> dict:
    return _engine().search(query, max_results=max_results).model_dump()


@mcp.tool()
def scrape(url: str) -> dict:
    return _engine().scrape(url).model_dump()


@mcp.tool()
def crawl(url: str, max_pages: int = 10) -> dict:
    return _engine().crawl(url, max_pages=max_pages).model_dump()


def run_stdio():
    mcp.run()
