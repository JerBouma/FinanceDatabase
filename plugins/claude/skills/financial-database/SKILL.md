---
name: financial-database
description: Use the Finance Database tools to find which instruments exist and how they are classified, covering tickers, ISINs, sectors, industries, countries, exchanges, market cap tiers, ETF categories and issuers. Use when the user asks for a ticker or ISIN, the peers of a company, the companies or ETFs in a sector, country or theme, or what values a filter takes.
---

# Finance Database

The Finance Database classifies 300,000+ symbols: equities, ETFs, indices, currencies and cryptocurrencies. It holds classifications, not prices or fundamentals, and it needs no API key.

## Which tool

- `search_instruments`: start here to find a symbol by ticker, name or ISIN across every asset class. The first row is the best match, followed by the same instrument on other exchanges.
- `show_options`: the exact values a filter takes (every sector, every country, the industries of a sector in a country). Call it before filtering, or when a filter is refused.
- `equities`, `etfs`, `indices`, `currencies`, `cryptos`: list everything matching a set of filters, or a free-text query on symbol or name.
- `search_categories`: the asset classes with their size and filters, when the user asks what the database holds.

## How to call

- Every filter takes one value or several, comma-separated: `market_cap='Mega Cap,Large Cap'`.
- `only_primary_listing=true` returns each company once, on its main exchange.
- Delisted entries are left out unless `include_delisted=true`.
- Identifiers (`isin`, `cusip`, `figi`) are columns of `equities` and `etfs`: ask for them with `show_columns`, because `search_instruments` does not return them.
- Answers are cut to a page: follow the `_notes` hint (`offset`) for more rows, or narrow the filters.
- A refused call names the valid values or the closest match. Use what it suggests.

## Symbols

Symbols follow Yahoo Finance: an exchange suffix (`ASML.AS`, `7203.T`), `-` for share classes (`BRK-B`), `EURUSD=X` for currencies and `BTC-USD` for cryptocurrencies.

## Limits

- Market cap is a tier (Mega Cap down to Nano Cap), not a value.
- The database does not hold prices, fundamentals or financial statements; say so instead of guessing.
- Use only rows the tools returned, give their symbols, and do not recommend buying or selling.

## Ready-made starts

The server offers four prompts: `find_peers`, `screen_market`, `find_etfs` and `identify_symbols`, each listing its calls in order.
