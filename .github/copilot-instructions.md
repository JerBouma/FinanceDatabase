# Review instructions

The FinanceDatabase is a database of 300,000+ categorised financial symbols (`database/`), the `financedatabase` Python package that serves it, and an MCP server (`financedatabase/mcp_server/`). Review for correctness first, then data quality, then clarity. Keep comments short and concrete, and say what to change.

## Skip

- Formatting and import order: black, ruff and markdownlint run in CI.
- `compression/`, the README statistics and commits ending in `[skip ci]`: CI generates them.
- Bulk data diffs as a whole: check a sample of rows and the rules below instead of every line.

## Data (`database/`)

- One CSV per exchange (`database/equities/NMS.csv` is NASDAQ Global Select, `NAN.csv` is an unknown exchange) plus one file per smaller asset class. The first column is the symbol and the files are sorted by it.
- Code must read the CSVs as text: `pd.read_csv(path, index_col=0, dtype=str, keep_default_na=False)`. Default settings turn the ticker `NA` and empty cells into missing values and corrupt the file on write.
- Symbols follow Yahoo Finance: an exchange suffix (`ASML.AS`, `7203.T`), `-` for share classes (`BRK-B`), `EURUSD=X` for currencies and `BTC-USD` for cryptocurrencies. A symbol appears in one asset class only.
- Equities are company shares only: common and preferred shares, depositary receipts and units. Warrants, rights, bonds, notes and certificates don't belong anywhere in the database. Exchange-listed funds go under ETFs.
- `sector`, `industry_group` and `industry` must be a combination from `scripts/categories.json`, and blank when unknown. A guessed category is worse than a blank one.
- Every new or changed fact needs a verifiable public source, such as the exchange's own listing or a filing, named in the pull request.
- A ticker change marks the old row `delisted` = True and adds the new one, rather than renaming the row.
- Identifiers must be valid: ISIN check digits, a 9-character CUSIP and 12-character FIGIs. One ISIN shouldn't map to unrelated companies.
- Names, countries, currencies and exchanges are spelled the way the rest of the file spells them, for example `United States` and ISO currency codes.

## Package (`financedatabase/`)

- Keep the public API stable: `fd.Equities()`, `fd.ETFs()`, `fd.Indices()`, `fd.Currencies()`, `fd.Cryptos()`, their `select`, `search` and `show_options`, `fd.show_options`, and `get_primary_symbols`. A rename or a changed default breaks users and the website's explorer.
- Funds and money markets are retired: they stay in the package with a warning and aren't served by the MCP server.
- Rules come from the data (frequencies, ISIN or name links, a few named thresholds), not from hard-coded lists of exchanges, names or exceptions.
- Code layout: a `helpers.py`, `*_model.py` files and one `*_controller.py` per folder. Function names start with a verb, and docstrings are short Google-style ones.
- MCP tool texts live in `financedatabase/mcp_server/config.yaml`. Invalid input raises an `InvalidInputError` that names the valid values.

## Scripts and CI (`scripts/`, `.github/workflows/`)

- `scripts/README.md` documents every script and rule, so a change to one belongs with a change to the other.
- Each weekly job installs only a few packages (the listings update installs only pandas, financedatabase and python-stdnum), so look out for new imports.
- A data source that fails is skipped and the run continues. Flag code that lets one bad source stop the whole update, or delist many rows at once.

## Tests

- A behaviour change comes with a test in `tests/`, named after the module it tests. Tests use small made-up frames, not the full database, and MCP tools are tested through `mcp.call_tool`.
