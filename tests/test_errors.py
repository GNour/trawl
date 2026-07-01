from trawl.errors import AllProvidersFailed, ConfigError, ProviderError


def test_provider_error_masks_secret_values():
    err = ProviderError(provider="exa", capability="search", message="bad key sk-test-secret")
    assert "sk-test-secret" not in str(err)
    assert "exa search failed" in str(err)


def test_all_providers_failed_lists_attempts():
    err = AllProvidersFailed(capability="scrape", attempts=["firecrawl", "exa"])
    assert "scrape failed" in str(err)
    assert "firecrawl" in str(err)
    assert "exa" in str(err)


def test_config_error_message():
    assert "missing" in str(ConfigError("missing config"))
