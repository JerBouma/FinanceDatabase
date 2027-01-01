<!-- mcp-name: io.github.JerBouma/financedatabase -->
[![FinanceDatabase](https://user-images.githubusercontent.com/46355364/220746807-669cdbc1-ac67-404c-b0bb-4a3d67d9931f.jpg)](https://github.com/JerBouma/FinanceDatabase)

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor_this_Project-grey?logo=github)](https://github.com/sponsors/JerBouma)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy_Me_a_Coffee-grey?logo=buymeacoffee)](https://www.buymeacoffee.com/jerbouma)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-grey?logo=Linkedin&logoColor=white)](https://www.linkedin.com/in/boumajeroen/)
[![Documentation](https://img.shields.io/badge/Documentation-grey?logo=readme)](https://www.jeroenbouma.com/projects/financedatabase)
[![Database Explorer](https://img.shields.io/badge/Database_Explorer-grey?logo=data:image/svg%2bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyLjUiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTAiIGN5PSIxMCIgcj0iNi41Ii8+PHBhdGggZD0iTTE1IDE1bDYgNiIvPjwvc3ZnPg==)](https://www.jeroenbouma.com/projects/financedatabase/explorer)
[![Supported Python Versions](https://img.shields.io/pypi/pyversions/financedatabase)](https://pypi.org/project/financedatabase/)
[![PYPI Version](https://img.shields.io/pypi/v/financedatabase)](https://pypi.org/project/financedatabase/)
[![PYPI Downloads](https://static.pepy.tech/badge/financedatabase/month)](https://pepy.tech/project/financedatabase)

As a private investor, the sheer amount of information that can be found on the internet is rather daunting. Trying to understand what types of companies or ETFs are available is incredibly challenging, with millions of companies and derivatives available on the market. Sure, the most traded companies and ETFs can quickly be found simply because they are known to the public (for example, Microsoft, Tesla, S&P 500 ETF, or an All-World ETF). However, what else is out there is often unknown.

**This is why I created the FinanceDatabase**, a database featuring 300,000+ symbols containing Equities, ETFs, Funds, Indices, Currencies, Cryptocurrencies and Money Markets. It allows you to obtain a broad overview of sectors, industries, types of investments and much more, entirely for free. Everything is stored in CSV files that anyone can read and edit, so the database grows and improves through the community.

The aim of this database is explicitly _not_ to provide up-to-date fundamentals or stock data, as those can be obtained with ease (with the help of this database) by using the [Finance Toolkit 🛠️](https://github.com/JerBouma/FinanceToolkit). Instead, it gives insights into the products that exist in each country, industry and sector and provides the most essential information about each product. With this information, you can analyze specific areas of the financial world and/or find a product that is hard to find. By utilising both, it is possible to do a fully-fledged competitive analysis with the tickers found from the FinanceDatabase inputted into the FinanceToolkit.

Some key statistics of the database:

<!-- STATISTICS:START (generated weekly by scripts/update_readme_stats.py from database/; edits between these markers are overwritten) -->

| | Asset class | Symbols | Exchanges | Coverage |
| :-: | :-- | --: | --: | :-- |
| 🏢 | **Equities** | 123,308 | 87 | 11 sectors · 75 industries · 119 countries |
| 📦 | **ETFs** | 32,544 | 63 | 638 issuers · 32 categories |
| 💼 | **Funds** | 57,761 | 29 | 1,534 fund families · 70 categories |
| 📈 | **Indices** | 82,455 | 64 | 42 categories |
| 💱 | **Currencies** | 2,516 | – | 177 currencies |
| 🪙 | **Cryptocurrencies** | 6,289 | – | 758 coins · 12 quote currencies |
| 🏦 | **Money Markets** | 1,225 | 4 | 131 fund families |
| | **Total** | **306,098** | | |

<!-- STATISTICS:END -->

___
**🔌 Use it in your AI assistant.** The [Finance Toolkit MCP server](https://www.jeroenbouma.com/projects/financetoolkit/mcp) lets Claude, ChatGPT and other assistants search this database and analyse what they find, see [MCP Server](#mcp-server).
___

# Table of Contents

1. [Installation](#installation)
2. [Functionality](#functionality)
3. [MCP Server](#mcp-server)
4. [Questions & Answers](#questions--answers)
5. [Contributing](#contributing)
6. [Contact](#contact)

# Installation

Before installation, consider starring the project on GitHub which helps others find the project as well.

<a href="https://github.com/JerBouma/FinanceDatabase" target="_blank"><img width="1353" alt="image" src="https://github.com/JerBouma/FinanceDatabase/assets/46355364/4132edde-72f9-4e32-adfe-8872207f46ff"></a>

The database is used through the [Finance Toolkit 🛠️](https://github.com/JerBouma/FinanceToolkit), which needs Python 3.11 or newer. It finds the instruments in this database and analyses them in the same package:

```
pip install financetoolkit -U
```

Then within Python use:

```python
from financetoolkit import Discovery

discovery = Discovery()
```

No API key is needed to search and filter the database. Each asset class is downloaded once and kept on your computer, see [Questions & Answers](#questions--answers) for how that works. If you use the `financedatabase` package, see [Moving from the financedatabase Package](#moving-from-the-financedatabase-package).

# Functionality

This section is an introduction to the FinanceDatabase. Search and filter the database in your browser with the Database Explorer, then use the same selection in two ways: copy it as Python code (the Finance Toolkit, explained below), or ask for it in plain English through the [MCP server](#mcp-server) from Claude, ChatGPT or any MCP client.

___

<b><div align="center">Open the Database Explorer <a href="https://www.jeroenbouma.com/projects/financedatabase/explorer">here</a>.</div></b>
___

A basic example is shown below. Every code snippet in the sections that follow builds on this same `discovery` instance.

```python
from financetoolkit import Discovery

discovery = Discovery()

# Find an instrument by its name, symbol or identifier
discovery.search_instruments("ASML", limit=5)
```

Which returns the best match first:

| Symbol   | Name                      | Asset Class   | Currency   | Exchange   |
|:---------|:--------------------------|:--------------|:-----------|:-----------|
| ASML     | ASML Holding N.V.         | stocks        | USD        | NMS        |
| ASMH     | ASML Holding NV ADRhedged | etfs          | USD        | PCX        |
| ASML.AS  | ASML Holding N.V.         | stocks        | EUR        | AMS        |
| ASMLF    | ASML Holding N.V.         | stocks        | USD        | PNK        |
| ASME.F   | ASML Holding N.V.         | stocks        | EUR        | FRA        |

An ISIN, CUSIP, FIGI, LEI or CIK works as well, such as `discovery.search_instruments("NL0010273215")`. Below the actively listed equities are counted per sector.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/assets/readme/sectors-dark.png">
  <img alt="Sectors" src="https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/assets/readme/sectors-light.png">
</picture>

These are the functions that use the database:

| Function | What it does |
|:--|:--|
| `search_instruments` | Finds an instrument by name, symbol or identifier |
| `get_stock_list` | Lists equities by sector, industry, country, exchange and size |
| `get_etf_list` | Lists ETFs by category, provider and exchange |
| `get_index_list` | Lists indices by category and exchange |
| `get_crypto_list` | Lists cryptocurrencies by coin and currency |
| `get_forex_list` | Lists currency pairs by base and quote currency |
| `get_instrument_categories` | Shows which values a filter can take, and how many instruments each has |
| `get_instrument_profile` | Shows the description, classification and identifiers of an instrument |
| `get_listings` | Lists every exchange an equity or ETF trades on |
| `get_similar_stocks` | Finds companies in the same industry and of a similar size |

Three things work the same in all of the lists:

- **Lists of values.** Every filter accepts a single value or a list, e.g. `country=["Netherlands", "Belgium"]`, returning the entries that match any of them.
- **`primary_only` and `include_delisted`.** A company is often listed on many exchanges. For equities and ETFs, `primary_only=True` keeps only the primary listing. Delisted symbols are left out unless you pass `include_delisted=True`.
- **`show_columns`.** Keeps only the columns you name, e.g. `show_columns=["Name", "ISIN"]`.

### Exploring the Options

With `get_instrument_categories`, you see which values a filter can take and how many instruments each of them has. For example, the industries of the financial companies in the Netherlands:

```python
# Show the industries of financial companies in the Netherlands
discovery.get_instrument_categories(
    "stocks",
    category="industry",
    sector="Financials",
    country="Netherlands",
)
```

Which returns:

| Industry                     |   Instruments |   Share |
|:-----------------------------|--------------:|--------:|
| Banks                        |            41 |  0.3417 |
| Capital Markets              |            32 |  0.2667 |
| Insurance                    |            28 |  0.2333 |
| Payments & Specialty Finance |            18 |  0.15   |
| Consumer Lending             |             1 |  0.0083 |

These are listings, so a company on ten exchanges counts ten times. Equities can be counted by `sector`, `industry_group`, `industry`, `country`, `market_cap_size` (Mega, Large, Mid, Small, Micro and Nano Cap), `exchange`, `market` and `currency`. **Try it in the [Database Explorer](https://www.jeroenbouma.com/projects/financedatabase/explorer).**

### Selecting Equities

Given these options, it becomes possible to filter the database on the categories you are interested in. For example, the 'Insurance' companies in the 'United States', one row per company. The `sector` can be omitted here since the industry already implies 'Financials'.

```python
# Select the primary listings of insurance companies in the United States
discovery.get_stock_list(
    country="United States",
    industry="Insurance",
    primary_only=True,
)
```

This returns 120 companies, the largest first. A few of them and a selection of the columns are shown below.

| Symbol   | Name                               | Industry   | Exchange   | Market Cap Size   | ISIN         |
|:---------|:-----------------------------------|:-----------|:-----------|:------------------|:-------------|
| BRK-B    | Berkshire Hathaway Inc.            | Insurance  | NYQ        | Mega Cap          | US0846707026 |
| TRV      | Travelers Companies, Inc.          | Insurance  | NYQ        | Large Cap         | US89417E1091 |
| AIG      | American International Group, Inc. | Insurance  | NYQ        | Large Cap         | US0268747849 |
| AFL      | Aflac Incorporated                 | Insurance  | NYQ        | Large Cap         | US0010551028 |
| ALL      | The Allstate Corporation           | Insurance  | NYQ        | Large Cap         | US0200021014 |

Without `primary_only=True`, the same query returns 444 listings on 21 exchanges, because every exchange a company trades on is shown by default. The primary listing of a company is its listing on the main exchange of its home market, or without one its listing on the largest main exchange abroad. For ASML it is `ASML.AS` on Euronext Amsterdam, not `ASML` on NASDAQ or `ASMLF` over the counter.

To see where a company is listed, use `get_listings`:

```python
# Show every exchange ASML trades on
discovery.get_listings("ASML.AS", show_columns=["Name", "Currency", "Exchange", "Market"])
```

This gives 15 listings, of which the first five are:

| Symbol   | Name              | Currency   | Exchange   | Market                   |
|:---------|:------------------|:-----------|:-----------|:-------------------------|
| ASML.AS  | ASML Holding N.V. | EUR        | AMS        | Euronext Amsterdam       |
| ASML     | ASML Holding N.V. | USD        | NMS        | NASDAQ Global Select     |
| ASMLF    | ASML Holding N.V. | USD        | PNK        | OTC Markets              |
| ASME.F   | ASML Holding N.V. | EUR        | FRA        | Frankfurt Stock Exchange |
| ASME.BE  | ASML Holding N.V. | EUR        | BER        | Berlin Stock Exchange    |

To select the listings on one exchange instead, filter on `exchange`, by its code ("AMS") or its name ("Euronext Amsterdam"). Here for the semiconductor companies in the Netherlands:

```python
# Select the semiconductor companies on Euronext Amsterdam
discovery.get_stock_list(
    country="Netherlands",
    industry="Semiconductors & Chip Equipment",
    exchange="Euronext Amsterdam",
    show_columns=["Name", "Market Cap Size", "ISIN"],
)
```

This gives the following three companies:

| Symbol   | Name                             | Market Cap Size   | ISIN         |
|:---------|:---------------------------------|:------------------|:-------------|
| ASML.AS  | ASML Holding N.V.                | Mega Cap          | NL0010273215 |
| ASM.AS   | ASM International N.V.           | Large Cap         | NL0000334118 |
| BESI.AS  | BE Semiconductor Industries N.V. | Large Cap         | NL0012866412 |

**Try it in the [Database Explorer](https://www.jeroenbouma.com/projects/financedatabase/explorer).**

### Searching the Descriptions

If the categorization doesn't lead to the results you are looking for, `description` looks for words in the name and description of an instrument. All words have to be in there, in any order.

```python
# Find the companies that have to do with lithography
discovery.get_stock_list(description="lithography", primary_only=True)
```

This returns 28 companies, such as ASML, KLA Corporation (`KLAC`) and Canon (`7751.T`). Use `get_similar_stocks("ASML.AS")` to find the peers of a company, and `get_instrument_profile("ASML.AS")` for its full description, website and identifiers.

### Exploring Other Asset Classes

The other asset classes have a list of their own. For example, ETFs are selected on `category_group`, `category` and `family`.

```python
# Select the Fixed Income ETFs of Vanguard on Euronext Amsterdam
discovery.get_etf_list(
    category_group="Fixed Income",
    family="Vanguard Asset Management",
    exchange="AMS",
)
```

This returns 31 ETFs, of which a few are shown below with a selection of the columns:

| Symbol   | Name                                                    | Currency   | Category         | ISIN         |
|:---------|:--------------------------------------------------------|:-----------|:-----------------|:-------------|
| VECP.AS  | Vanguard EUR Corporate Bond UCITS ETF                   | EUR        | Corporate Bonds  | IE00BZ163G84 |
| VETY.AS  | Vanguard EUR Eurozone Government Bond UCITS ETF         | EUR        | Government Bonds | IE00BZ163H91 |
| VUTY.AS  | Vanguard USD Treasury Bond UCITS ETF                    | EUR        | Treasury Bonds   | IE00BZ163M45 |
| VEMT.AS  | Vanguard USD Emerging Markets Government Bond UCITS ETF | EUR        | Emerging Markets | IE00BZ163L38 |
| VUDS.AS  | Vanguard US Treasury 1-3 Year Bond UCITS ETF USD Acc    | EUR        | Treasury Bonds   | IE000H3Q3AF6 |

And below all actively listed ETFs are divided over their category groups.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/assets/readme/etfs-dark.png">
  <img alt="ETFs" src="https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/assets/readme/etfs-light.png">
</picture>

The other lists work in the same way: `get_index_list(description="semiconductor")` finds semiconductor indices such as `^SOX`, `get_crypto_list(cryptocurrency="ETH")` shows the currencies Ethereum is quoted in and `get_forex_list(base_currency="EUR")` the currency pairs of the euro. **Try it in the [Database Explorer](https://www.jeroenbouma.com/projects/financedatabase/explorer).**

### From Selection to Analysis

Every symbol in the database can be loaded into the rest of the [Finance Toolkit](https://github.com/JerBouma/FinanceToolkit), making it possible to do financial analysis on the instruments you've found.

To be able to get started, you need to obtain an API Key from FinancialModelingPrep. This gives access to 30+ years of financial statements, both annual and quarterly. Note that the Free plan is limited to 250 requests each day, 5 years of data and only features companies listed on US exchanges.

___

<b><div align="center">Obtain an API Key from FinancialModelingPrep <a href="https://www.jeroenbouma.com/fmp" target="_blank">here</a>.</div></b>
___

Returning to the three semiconductor companies in the Netherlands:

```python
from financetoolkit import Toolkit

# Select the semiconductor companies on Euronext Amsterdam
dutch_semiconductor_companies = discovery.get_stock_list(
    country="Netherlands",
    industry="Semiconductors & Chip Equipment",
    exchange="Euronext Amsterdam",
)

# Load them into the Finance Toolkit
toolkit = Toolkit(
    dutch_semiconductor_companies.index.to_list(),
    api_key="FINANCIAL_MODELING_PREP_KEY",
)

# Obtain historical market data for all tickers
historical_data = toolkit.get_historical_data()

# Select the results for ASML
historical_data.xs("ASML.AS", axis=1, level=1)
```

For example, a portion of the historical data for ASML is shown below.

| date       |   Open |   High |    Low |   Close |   Adj Close |   Volume |   Dividends |   Return |   Cumulative Return |
|:-----------|-------:|-------:|-------:|--------:|------------:|---------:|------------:|---------:|--------------------:|
| 2026-11-10 | 1348   | 1382.4 | 1330.6 |  1361   |      1361   |   719569 |           0 |   0.0128 |              1.8496 |
| 2026-11-11 | 1390   | 1411.8 | 1368.6 |  1403.8 |      1403.8 |   664165 |           0 |   0.0314 |              1.9077 |
| 2026-11-12 | 1369.2 | 1384.8 | 1351   |  1376.8 |      1376.8 |   766995 |           0 |  -0.0192 |              1.871  |
| 2026-11-13 | 1360   | 1373.4 | 1325.2 |  1338.8 |      1338.8 |   699967 |           0 |  -0.0276 |              1.8194 |
| 2026-11-16 | 1325   | 1332   | 1289.4 |  1306.6 |      1306.6 |   704121 |           0 |  -0.0241 |              1.7756 |

And below the cumulative returns of ASM International, ASML and BE Semiconductor Industries are plotted, including the S&P 500 as benchmark.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/assets/readme/toolkit-dark.png">
  <img alt="FinanceToolkit" src="https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/assets/readme/toolkit-light.png">
</picture>

Now let's make it more advanced by calculating the profitability ratios for each company:

```python
# Collect all Profitability Ratios for all tickers
profitability_ratios = toolkit.ratios.collect_profitability_ratios()

# Select the results for ASML
profitability_ratios.loc["ASML.AS"]
```

For example, see some of the profitability ratios of ASML below.

|                                 |   2021 |   2022 |   2023 |   2024 |   2025 |
|:--------------------------------|-------:|-------:|-------:|-------:|-------:|
| Net Profit Margin               | 0.3161 | 0.2656 | 0.2844 | 0.2679 | 0.2942 |
| Income Before Tax Profit Margin | 0.371  | 0.3114 | 0.3365 | 0.3274 | 0.3558 |
| Effective Tax Rate              | 0.1479 | 0.1471 | 0.1548 | 0.1816 | 0.1732 |
| Return on Assets                | 0.2046 | 0.1691 | 0.2056 | 0.171  | 0.1938 |
| Return on Equity                | 0.4901 | 0.5935 | 0.7042 | 0.4743 | 0.5046 |

And below these and other profitability ratios of ASML, each with its latest value, the change over the period and its trend.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/assets/readme/ratios-dark.png">
  <img alt="Ratios" src="https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/assets/readme/ratios-light.png">
</picture>

This works for the other asset classes too, such as the ETFs or cryptocurrencies you selected. **This is just a small snippet of what is available within the Finance Toolkit. For more information, see [the Finance Toolkit page](https://github.com/JerBouma/FinanceToolkit) or [the example Notebook](https://www.jeroenbouma.com/projects/financetoolkit/getting-started).**

### Moving from the financedatabase Package

The `financedatabase` package is succeeded by the Finance Toolkit, which reads the same data. The package keeps working for existing code, but new features go to the Finance Toolkit.

| `financedatabase` | Finance Toolkit |
|:--|:--|
| `fd.Equities().select(...)` | `discovery.get_stock_list(...)` |
| `fd.ETFs().select(...)` | `discovery.get_etf_list(...)` |
| `fd.Indices().select(...)` | `discovery.get_index_list(...)` |
| `fd.Cryptos().select(...)` | `discovery.get_crypto_list(...)` |
| `fd.Currencies().select(...)` | `discovery.get_forex_list(...)` |
| `search(summary="...")` | `description="..."` in the lists |
| `search(name="...")`, `search(isin="...")` | `discovery.search_instruments("...")` |
| `show_options(...)` | `discovery.get_instrument_categories(...)` |
| `only_primary_listing=True` | `primary_only=True` |
| `exclude_delisted=False` | `include_delisted=True` |
| `market="Euronext Amsterdam"` | `exchange="Euronext Amsterdam"` |
| `market_cap="Large Cap"` | `market_cap_size="Large Cap"` |
| `selection.to_toolkit(api_key=...)` | `Toolkit(selection.index.to_list(), api_key=...)` |

The columns have other names too, such as `Name` instead of `name`. Searching with regular expressions or within one chosen column, Polars output, funds and money markets are not in the Finance Toolkit. For those, use the `financedatabase` package or read the files directly.

### Reading the Files Directly

The database is a set of files that any program can read. The folder [`database`](database) has the CSV files per exchange, and [`compression`](compression) one compressed CSV per asset class:

```python
import pandas as pd

equities = pd.read_csv(
    "https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/compression/equities.bz2",
    index_col=0,
    dtype=str,
    keep_default_na=False,
)
```

Keep `dtype=str` and `keep_default_na=False`, as otherwise a symbol such as `NA` is read as a missing value. The files `equities_listings.bz2` and `etfs_listings.bz2` say, per symbol, whether it is the primary listing and on how many exchanges it is listed.

# MCP Server

To use the database from an AI assistant, connect the [Finance Toolkit MCP server](https://www.jeroenbouma.com/projects/financetoolkit/mcp). Ask in plain English for, say, every mid cap semiconductor company in Taiwan or the bond ETFs of a given issuer, and continue with their prices, financial statements and ratios in the same conversation.

```text
https://financetoolkit.jeroenbouma.com/mcp
```

It is in [Claude's connector directory](https://claude.ai/directory/financetoolkit) and [ChatGPT's plugin directory](https://chatgpt.com/plugins/plugin_asdk_app_6b23ddd0d210819196d330324292a37e). The other clients have a step-by-step guide on the [MCP page](https://www.jeroenbouma.com/projects/financetoolkit/mcp#installation). You sign in once with an [API key from FinancialModelingPrep](https://www.jeroenbouma.com/fmp), for which the free plan is enough. Searching the database uses none of the requests of that plan.

The Finance Database also has an MCP server of its own, at `https://financedatabase.jeroenbouma.com/mcp`. It only searches the database and needs no API key or sign-in. It keeps working, but new features go to the Finance Toolkit server. Connect one of the two, so that your assistant doesn't have to choose between two servers with the same data.

For Rovo CLI, choose `9` or append `--client rovo` to the command above. Setup writes a stdio entry to `~/.rovo/mcp.json` when `~/.rovo` exists. Otherwise, it prints the entry for you to add with `rovo mcp`.

# Questions & Answers

This section includes frequently asked questions. If you have any questions that are not answered here, consider creating an [Issue](https://github.com/JerBouma/FinanceDatabase/issues) or reach out to me via the contact details below.

> **How is the data obtained?**

The data is an aggregation of publicly available sources: the official listing directories that exchanges publish (such as Nasdaq Trader, HKEX, NSE, the Japan Exchange Group, ASX, TSX, Deutsche Börse Xetra, Euronext and SIX Swiss Exchange), open reference data (OpenFIGI, SEC EDGAR, GLEIF, the ISO 4217 currency lists, CoinGecko) and contributions from the community. I strictly maintain the rule that all data in this database must be freely accessible to everyone. Data requiring paid subscriptions is never included. Information that companies charge for is typically owned and maintained by those companies, making public sharing of such data a violation of their Terms of Service (ToS). However, publicly available data can be freely shared (read more about the legality of web scraping [here](https://techcrunch.com/2022/04/18/web-scraping-legal-court/)). This database will always remain <u>completely free</u>.

> **What categorization method is used?**

Equities are classified in this database's own three levels: 11 sectors, which are divided into industry groups and then industries. Every valid combination is listed in [`scripts/categories.json`](https://github.com/JerBouma/FinanceDatabase/blob/main/scripts/categories.json). The categories are curated by hand and from public sources, and the weekly update classifies new companies the same way. All categorizations in the database are independently developed and can be freely modified.

> **How can I find out which countries, sectors and/or industries exist within the database without needing to check the database manually?**

For this you can use `get_instrument_categories` of the Finance Toolkit, which lists the values of a filter with the number of instruments each has. See [Exploring the Options](#exploring-the-options) for more information.

> **When I try to collect data I notice that not all tickers return output, why is that?**

Some tickers are merely holdings of companies and therefore do not really have any data attached to them. Therefore, it makes sense that not all tickers return data. If you are still in doubt, search the ticker on Google to see if there is really no data available. If you can't find anything about the ticker, consider updating the database by visiting the [Contributing Guidelines](https://github.com/JerBouma/FinanceDatabase/blob/main/CONTRIBUTING.md).

> **How is the database kept up to date?**

Every Sunday (and after every change to the database) an automated update runs on GitHub Actions:

| Asset class | What the weekly update does | Source |
|:--|:--|:--|
| **Equities** | Adds new listings on NASDAQ, NYSE and NYSE American and refreshes their market cap tiers; adds new equities in Hong Kong, India, Japan, Australia and Canada. A ticker that is replaced by a new one is marked delisted. Bonds, notes, warrants and other papers that are not company shares are kept out. | [US-Stock-Symbols](https://github.com/rreichel3/US-Stock-Symbols), HKEX, NSE, JPX, ASX, TSX/TSXV |
| **ETFs** | Adds new ETFs in the United States, Hong Kong, India, Japan, Canada, Germany (Xetra), Euronext (Amsterdam, Paris, Brussels, Lisbon, Oslo) and Switzerland. A new line of an existing fund takes its name and categories; blank categories are filled from the fund's other listings or, where clearly decisive, from its name. | Nasdaq Trader, HKEX, NSE, JPX, TSX, Deutsche Börse, Euronext, SIX, Börse Frankfurt |
| **Cryptocurrencies** | Adds the coins in the top 500 by market cap against the usual quote currencies and removes coins that are no longer listed anywhere. | CoinGecko |
| **Currencies** | Adds new currencies (such as SLE or ZWG) with their usual pairs and removes withdrawn ones (such as HRK after Croatia adopted the euro). | ISO 4217 (SIX) |
| **Indices** | Adds the indices Euronext publishes and keeps the categories of ETF iNAVs in line with the index they track. | Euronext |

Each source is applied on its own, so a source that is unavailable or changes its format is skipped for that week without affecting the others, and implausible changes (such as a large share of market cap tiers changing at once) are not applied. Before anything is committed, the update is checked against the previous version of the database and undone if it would introduce duplicate symbols, symbols in two asset classes, changed columns or a large loss of rows. Delisted tickers are kept on purpose, marked as delisted, for historical research. The scripts and their rules are described in [scripts/README.md](https://github.com/JerBouma/FinanceDatabase/blob/main/scripts/README.md).

Not everything can be automated. Classifications of existing companies, corporate events outside the automated sources (mergers, renames, migrations) and exchanges without a public listing directory still rely on the community. If you notice outdated information, please consider contributing through the [Contributing Guidelines](https://github.com/JerBouma/FinanceDatabase/blob/main/CONTRIBUTING.md).

> **What happened to Funds and Money Markets?**

Since October 2026, funds and money markets are no longer maintained. Unlike exchange-listed instruments, mutual and money market funds have no public source that keeps them current worldwide, and the data had become outdated (many funds closed or merged, many new ones missing). Their files remain available as they are, also through `fd.Funds()` and `fd.Moneymarkets()` in the `financedatabase` package, but they are not part of the Finance Toolkit. Funds that trade on a stock exchange under a regular ticker, such as listed open-ended funds in China or listed funds on Euronext Amsterdam, were moved to the ETFs so they stay maintained and searchable.

> **Is the data downloaded every time I use it?**

No. The Finance Toolkit downloads each asset class the first time you use it, which can take up to half a minute for the equities. It keeps the data on your computer and refreshes it daily.

# Contributing
First of all, thank you for taking the time to contribute (or at least read the Contributing Guidelines)! 🚀

___

<b><div align="center">Find the Contributing Guidelines <a href="/CONTRIBUTING.md">here</a>.</div></b>
___

The FinanceDatabase serves the role of providing anyone with any type of financial product categorization entirely for free. To achieve this, it relies on community involvement to add, edit and remove tickers over time. This is made easy enough that anyone, even those with a lack of coding experience, can contribute because of the use of CSV files that can be manually edited with ease.

Below are those that made significant contributions to the project. Thank you!

| User              | Contribution |
| ----------------- | ------------ |
| [dokson](https://github.com/dokson) | Made very significant contributions to the quality of the database in #138, #139, #140, #141, #142, #143, #144, #145, #146 and #147, added the MIC column (#149), enriched the FIGIs and added 709 missing tickers (#150, #151) and fixed the CI workflows (#154). |
| [JonArnfred](https://github.com/JonArnfred) | Built the identifier validation that now checks every pull request (#159), filled missing share class FIGIs (#158), made the database workflow preserve CSV values exactly as written (#166) and fixed the test suite (#160). |
| [AlfaStake](https://github.com/AlfaStake) | Added ISIN codes for ETFs (#124) and corrected and enriched 229 equity ISINs (#126). |
| [pettijohn](https://github.com/pettijohn) | Added missing currencies and company names from SEC data (#135, #136). |
| [desaijimmy](https://github.com/desaijimmy)        | Made changes to Equities dataset including the Split of Daimler to Mercedes-Benz and Daimler Trucks |
| [nindogo](https://github.com/nindogo)        | Introduced a variety of new equities from the Nairobi Securities Exchange and introduced the country Kenya into the dataset. |
| [colin99d](https://github.com/colin99d)        | Helped in the conversion of the Finance Database package to Object-Oriented, making the code much more efficient. |

# Contact
If you have any questions about the FinanceDatabase or would like to share with me what you have been working on, feel free to reach out to me via:

- **Website**: https://jeroenbouma.com/
- **LinkedIn:** https://www.linkedin.com/in/boumajeroen/
- **Email:** info@jeroenbouma.com

If you'd like to support my efforts, either help me out via the [Contributing Guidelines](https://github.com/JerBouma/FinanceDatabase/blob/main/CONTRIBUTING.md) or [Sponsor Me](https://github.com/sponsors/JerBouma).

[![Star History Chart](https://star-history.dera.page/svg?repos=JerBouma/FinanceDatabase&type=Date)](https://star-history.dera.page/#JerBouma/FinanceDatabase&Date)
