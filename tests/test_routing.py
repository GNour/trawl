from trawl.routing import PriorityRouter


def test_plan_filters_disabled_and_unsupported():
    router = PriorityRouter(order=["exa", "firecrawl"])
    plan = router.plan(
        capability="scrape",
        enabled=["exa", "firecrawl", "disabled"],
        capabilities={"exa": {"search"}, "firecrawl": {"search", "scrape"}, "disabled": {"scrape"}},
    )

    assert plan == ["firecrawl", "disabled"]


def test_forced_provider_ignores_order():
    router = PriorityRouter(order=["exa", "firecrawl"])

    plan = router.plan(
        "search",
        ["exa", "firecrawl"],
        {"exa": {"search"}, "firecrawl": {"search"}},
        forced="firecrawl",
    )
    assert plan == ["firecrawl"]
