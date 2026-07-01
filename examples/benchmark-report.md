# trawl Benchmark Report

## Summary

- Runs: 4
- Successes: 3

## Results

| Item | Capability | Provider | Success | Latency ms | Results | Content chars | Error |
|---|---|---|---:|---:|---:|---:|---|
| search-docs-1 | search | exa | True | 220 | 5 | 0 | |
| search-docs-1 | search | firecrawl | True | 410 | 4 | 0 | |
| scrape-example-1 | scrape | firecrawl | True | 550 | 0 | 1256 | |
| scrape-example-1 | scrape | exa | False |  | 0 | 0 | exa scrape failed: provider returned an authentication or request error |

## Recommended Route Config

```toml
search = ["exa", "firecrawl"]
scrape = ["firecrawl", "exa"]
```

## Limitations

- This benchmark uses deterministic local metrics only.
- It does not prove semantic answer quality.
- Run it on your own workload before choosing a provider order.
