# Scripts

Repository tooling that keeps `database/` current and checks it. None of it ships with the
`financedatabase` package. The code follows the package's layout: one folder per task, with
`helpers.py` for small shared functions, `*_model.py` files for the data logic and one
`*_controller.py` that runs it. The files directly in this folder are the entry points.

| Entry point | Runs | What it does |
|---|---|---|
| `update_us_equities.py` | weekly (Add-New-Ticker) | New NASDAQ, NYSE and NYSE American equities and market cap tiers |
| `update_listings.py` | weekly (Add-New-Ticker) | New equities and ETFs from official exchange directories |
| `update_markets.py` | weekly (Add-New-Ticker) | Cryptocurrencies, currencies and indices |
| `remove_non_shares.py` | weekly (Add-New-Ticker) | Removes equities that are not company shares |
| `check_database.py` | weekly, before the commit | Undoes an update that broke the database (`--restore`) |
| `update_compression.py` | after every update | Regenerates `compression/` from `database/` |
| `update_readme_stats.py` | after every update | Regenerates the statistics section of `README.md` |
| `check_categories.py` | after every update | Fails when an equity's categories are not in `categories.json` |
| `validate_identifiers.py` | locally and in the test suite | Reports (and with `--apply` repairs) invalid identifiers |
| `prepare_release.py` | on release PRs (Release) | Checks a release PR and writes its release notes |
| `build_chatgpt_plugin.py` | locally, per upload | Builds and checks the ZIP for ChatGPT's plugin directory |

Every weekly script runs with `--dry-run` (where offered) and `--database database` locally,
for example `python scripts/update_listings.py --dry-run`.

## Releases

A release is a PR from `feature/vX.Y.Z` into `main`, titled `vX.Y.Z`, with every version
bumped (`pyproject.toml`, `uv.lock`, `server.json`, the Claude plugin's `plugin.json` and the
bundle's `manifest.json` and `pyproject.toml` with its pin). Package and MCP server changes go into that branch first;
data changes keep going straight to `main`. The PR description is the release text: a short
introduction, then a `## Package` section (and other `## ` sections as needed).

`.github/workflows/release.yml` checks an open release PR as a dry run. Once it is merged and
the "release" environment approves it, the workflow uploads the package to PyPI, creates the
tag `X.Y.Z` and the release "FinanceDatabase X.Y.Z" with `financedatabase.mcpb`, and publishes
`server.json` to the MCP Registry (`mcp_registry.yml`). A re-run continues where a failed one
stopped. The hosted MCP server is redeployed separately.

## Robustness

- Downloads go through one session that retries network errors, rate limits (429) and
  server errors three times with backoff, honouring `Retry-After`.
- Every source is applied on its own; a failing source is skipped and logged, and no weekly
  script can fail the pipeline (`continue-on-error` and a time limit per step as well).
- Files are only rewritten when their content changes, through a temporary file, so an
  interrupted run never leaves a half-written CSV.
- Implausible changes are not applied: more than 20% of the US market cap tiers at once,
  more than 50 ticker changes per exchange source, removing more than 40% of the coins or
  more than 10 currencies.
- Before the commit, `check_database.py --restore` compares the update with the last commit
  and undoes it when it changed a file's columns, removed a file, added duplicate or empty
  symbols, put a symbol in two asset classes or lost more than 10% of an asset class.

## US equities (`equities/`)

The NASDAQ, NYSE and NYSE American feeds of the US-Stock-Symbols repository add new
equities and refresh the market cap tier of existing ones (Mega Cap ≥ $200B, Large ≥ $10B,
Mid ≥ $2B, Small ≥ $300M, Micro ≥ $50M, else Nano). New tickers are classified through
`us_feed_industries.csv` (Nasdaq feed industry → industry), with the industry group and
sector most common for that industry, and named without the feed's share-type suffix
('Zevia PBC Class A Common Stock' → 'Zevia PBC', 'Gap Inc. (The)' → 'The Gap Inc.'). Share classes and
preferred shares get the database's notation (BRK/A → BRK-A, ABR^D → ABR-PD). Malformed symbols, exchange-traded
products and instruments with an expiry or maturity date (`helpers.DATED_NAME` in
`listings/`) are skipped, and a symbol is never added when another asset class has it. A
delisted row whose ticker a feed now lists for another company (a reused ticker, Barnes
Group's B now being Barrick) is replaced by that company; more than 100 such rows in one run
are not applied.

The same step keeps the delisted flag of NASDAQ, NYSE and NYSE American equities, and of US
ETFs (NYSE Arca and Cboe BZX too), current with the Nasdaq Trader symbol directory
(`equities/status_model.py`): a row the directory no longer lists is delisted (none of an
asset class when more than 3% of it would be, which points to a bad download), and a
delisted row it lists again under the same name is relisted. Lines abroad of a share whose
home listings are all delisted are delisted too, except lines on these three exchanges,
which follow the directory, and shares still listed on another exchange of mostly local
companies (Ferrovial left Amsterdam but not Madrid).

A row that the directory lists on another exchange under the same name (its number
included, as in the Roman numeral of a SPAC), such as an OTC company now on Nasdaq, moves to the file of that exchange (none when more than 3% would move). Nasdaq's
own market tiers are not told apart here.

`remove_non_shares.py` then removes any equities row that is not a company share (a name with
a maturity or expiry date, a strike, a warrant (also French BSA, 'bons de souscription
d'actions'), subscription rights ('… DS'), a coupon without share wording, a German bond
short name such as 'Chevron 14/17' or 'ENGIE 13/UND.FLR', a certificate such as
'EB OE TL.Z./E.ON', commercial paper such as Caracas' 'P. C. DE NETUNO, EMISION 2020-I', a corporate bond
repackaged into trust certificates such as STRATS, CorTS, PPLUS or CABCO, or an
international XS ISIN;
`helpers.check_non_share` in `listings/`), whatever added it.

The equity categories are the database's own: `categories.json` lists every valid sector,
industry group and industry, and `check_categories.py` fails on any other.

## Exchange directories (`listings/`)

Sources (all public, official):

- Nasdaq Trader symbol directory: US-listed ETFs.
- HKEX List of Securities: Hong Kong equities, REITs and ETPs (HKD counters).
- NSE equity and ETF lists: India.
- JPX list of TSE-listed issues: Japan equities and ETFs.
- ASX listed companies: Australia equities (rows marked 'Not Applic', trusts and funds, are skipped).
- KRX KIND list of listed companies: KOSPI and KOSDAQ equities (not KONEX). KIND names are
  Korean; the English name comes from OpenFIGI, and a company without one is not added.
- SET list of listed companies: Thailand (SET and mai) equities; property and infrastructure
  funds are skipped.
- TSX / TSXV company directory: Canada equities and ETFs.
- Canadian Securities Exchange list of listed securities (the data behind thecse.com/listings):
  CSE shares that are trading, suspended or halted, with the company website CSE lists.
- Deutsche Börse Xetra all-tradable-instruments file: ETFs, ETCs and shares on Xetra.
- Euronext ETF list: ETFs on Euronext Amsterdam, Paris, Brussels, Lisbon and Oslo.
- Euronext equities list: equities on Euronext Amsterdam, Paris, Brussels, Lisbon, Oslo,
  Milan and Dublin, including their Growth, Access and Expand markets (not the Global Equity
  Market, EuroTLX or the Expert Market, which hold foreign and suspended lines).
- SIX Swiss Exchange reference data: ETFs on SIX, and Swiss shares (blue chips, domestic
  shares and the Chinese GDRs with their primary listing in Zurich; not the international
  shares, which the database lists under their ISIN, or second trading lines of buybacks).
- Nasdaq Nordic share screener: shares on Nasdaq Stockholm, Copenhagen, Helsinki and Iceland,
  main market and First North.

Safety rules, so an automated run never adds junk or duplicates:

- Each source is fetched, parsed and applied on its own. A blocked download, a format change,
  a suspiciously short list or an unexpected error skips that source only: its partial
  changes are rolled back and the other sources continue. The script never fails the pipeline.
- Rows are only added, never removed. A symbol is added only when no asset class has it.
- A candidate is skipped when the same exchange file has the same symbol apart from separators
  (`HCO.P.V` vs `HCO-P.V`) and the same company name.
- Ticker changes: when a new listing matches a live row of the same file by ISIN, share class
  FIGI or name, and that row's symbol is no longer on the exchange's list, the old row is
  marked delisted. More than 50 such changes for one source is treated as a parsing problem
  and nothing is delisted.
  The new row takes the blank fields (categories, country, address, summary) of the row it
  supersedes, or of a delisted row of the same ISIN in the same file; identifiers only when
  the ISIN is the same.
- A delisted row is relisted when its exchange lists the same symbol with the same ISIN. The
  ISIN has to match because a ticker can pass to another company.
- Values a source does not provide are left blank, never guessed.
- A name only in another script than Latin is never added.

Enrichment of new rows (each step is optional; if it fails, rows are still added):

- A new line of a share already in the database (same ISIN) takes the company fields of its
  most complete line: name, summary, sector, industry group and industry (as one
  combination), country, address, website, market cap tier, CUSIP, share-class FIGI, CIK and LEI.
- OpenFIGI: FIGIs for new equities, and full names for the exchanges that publish
  abbreviations (HKEX, Euronext, Xetra, SIX) and English names for KRX rows. Equities that
  OpenFIGI types as a warrant or right are left out. A row whose security type contradicts its
  asset class is re-filed. Set `OPENFIGI_API_KEY` for higher rate limits.
- Sector, industry group and industry from the exchange's own classification (JPX sectors,
  NSE industries, KRX industries, SET sectors, Nasdaq Nordic sectors,
  CSE sectors), when ≥ 90% of ≥ 10 existing rows with that
  classification agree.
- ETF family from the first words of the name, when ≥ 95% of existing ETFs with those words
  share one family.
- US ETFs (needs `SEC_USER_AGENT_EMAIL`): the investment objective from the fund's summary
  prospectus on SEC EDGAR, and a missing family from the fund's SEC registrant.
- European ETFs: a line of a fund already in the database takes that fund's name, categories
  and family (by ISIN); a new fund takes its full name from its Börse Frankfurt or Euronext
  page, at most 300 lookups per source and run.
- ETF categories (every run, blanks only): a fund's other listings (same ISIN) give its
  category; otherwise the most decisive word or word pair of the name does, when ≥ 85% of
  ≥ 20 ETFs carrying it share the value ('treasury' → Fixed Income / Treasury Bonds). Words
  mostly used by one issuer ('Deka', 'iShares') decide nothing, and a category is only
  given with its own group. On held-out ETFs this is right about 94% of the time.
- Every other new row gets a factual summary built only from its known fields.

## Cryptocurrencies, currencies and indices (`markets/`)

- CoinGecko: coins in the top 500 by market cap get the quote currencies ≥ 90% of coins trade
  in; a coin whose ticker CoinGecko no longer lists at all is removed. A ticker belongs to one
  coin; tokenized funds and tokenized stocks and ETFs (xStocks, bStocks, Ondo) are left out,
  and removed when already in the file.
- ISO 4217 (lists one and three from SIX, the maintenance agency): a new currency gets the
  pairs ≥ 80% of currencies have; withdrawn currencies are removed. Units of account (XSU,
  XUA) are not added.
- Euronext: the indices it publishes on Amsterdam, Paris, Brussels, Lisbon, Oslo and Milan.

Each update runs on its own, removals affecting an implausible share of a file are not
applied, and the script never fails the pipeline.

## Compression, README and checks

- `compression/`: each asset class gets a bz2 CSV and a gzip categories CSV in the layout every
  earlier package version reads, plus Parquet files with the final types
  (`--only datasets|categories`). `equities_listings.bz2` and `etfs_listings.bz2` hold, per
  symbol, whether it is the primary listing (`primary_listing`) and on how many exchanges it is
  listed (`listings`), as `listings_model.py` of the package calculates it.
- `readme/`: everything between the `STATISTICS:START` and `STATISTICS:END` markers of
  `README.md` is regenerated; without the markers nothing changes.
- `validation/`: the identifier audit (ISIN, CUSIP, FIGI, CIK and LEI: check digits, format and consistency) and the
  categories check against `categories.json`.

## Plugins (`plugins/`)

- `plugins/claude/`: the Claude Code plugin (`.claude-plugin/plugin.json` with the hosted server
  URL, an icon, a README and the `financial-database` skill). Its version follows the package
  and is checked with the other versions by `tests/test_release_model.py`.
- `plugins/chatgpt/`: the package for ChatGPT's plugin directory (`plugin.json` with the
  listing text and the review test cases, `mcp.json` with the hosted server, which needs no
  sign-in, and the onboarding skill). Its `version` is its own: raise it for every new upload.
- `build_chatgpt_plugin.py [output.zip]` writes the portable-format ZIP and, next to it, a
  `-codex-format` twin to upload when the dashboard refuses the first. The other skills are
  written from the prompts in `financedatabase/mcp_server/config.yaml`, so they follow the
  server. The build checks the package against the submission rules (name and text lengths,
  HTTPS links, square icons, brand colour contrast, five positive and three negative test
  cases, no headers or secrets, skill front matter) and writes nothing when it finds a problem.
- Outside the ZIP, in the ChatGPT dashboard: the verified developer identity, the domain
  verification, a demo recording and the policy attestations. The verification token is served
  by the hosted server at `/.well-known/openai-apps-challenge` while `FD_MCP_OPENAI_APPS_CHALLENGE`
  is set in the `.env` next to `docker-compose.yml` on CT 116 (the server reads it at start).
