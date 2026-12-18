---
name: get-started
description: Explains the Finance Database plugin, covering what it holds, how to find an instrument and which starting points to offer. Use when the user first installs the plugin or asks what it can do.
---

# Get started with the Finance Database

The Finance Database classifies more than 300,000 symbols: equities, ETFs, indices, currencies and cryptocurrencies. It holds classifications (sector, industry, country, exchange, market cap tier, ETF category and issuer) and identifiers, not prices or fundamentals. It needs no sign-in and no API key.

## What to offer

Ask what the user wants to know and suggest one of these starting points:

- Identify an instrument from a ticker, a name or an ISIN (skill `identify-symbols`).
- The peers of a company, at home and worldwide among companies of a similar size (skill `find-peers`).
- The companies of a sector in a country, by industry and size (skill `screen-market`).
- ETFs on a theme, a region or from an issuer (skill `find-etfs`).
- Anything else: look up the values a filter takes with `show_options`, then list the matches with the tool of the asset class (`equities`, `etfs`, `indices`, `currencies` or `cryptos`).

## How to work with the answers

- Read the `_notes` of every answer: they say what was left out and how to get more rows.
- Identifiers are columns: ask for `isin`, `cusip` or `figi` with `show_columns` on `equities` or `etfs`, because search results do not carry them.
- Market cap is a tier (Mega Cap down to Nano Cap), not a value.
- Symbols follow Yahoo Finance: an exchange suffix (`ASML.AS`), `-` for share classes (`BRK-B`), `EURUSD=X` for currencies and `BTC-USD` for cryptocurrencies.
- When nothing matches, say so instead of guessing, and offer the closest values the tool suggested.

## Limits

The plugin only reads classifications. It holds no prices, fundamentals or financial statements, does not trade or move money, and gives no personal investment advice. Nothing it returns is a recommendation. The data is public, updated weekly and can lag behind a listing change.
