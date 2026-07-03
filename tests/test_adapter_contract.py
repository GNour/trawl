from trawl.providers import ADAPTER_REGISTRY
from trawl.providers.base import CRAWL, SCRAPE, SEARCH


def test_registry_contains_mvp_providers_after_slice_2():
    assert "firecrawl" in ADAPTER_REGISTRY
    assert "exa" in ADAPTER_REGISTRY


def test_registered_adapters_define_name_and_capabilities():
    for name, adapter_cls in ADAPTER_REGISTRY.items():
        assert adapter_cls.name == name
        assert adapter_cls.capabilities
        assert adapter_cls.capabilities <= {SEARCH, SCRAPE, CRAWL}
