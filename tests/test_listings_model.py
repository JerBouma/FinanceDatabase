"""Listings Model Tests

The rules are tested on a small made-up market: Dutch, German and US companies on
their main venues, US companies only traded over the counter, and cross-listings on a
German regional venue and over the counter, where most companies are foreign.
"""

import polars as pl

from financedatabase import listings_model


def _create_frame(rows: list[tuple]) -> pl.LazyFrame:
    return pl.DataFrame(
        rows,
        schema=["symbol", "name", "exchange", "country", "isin"],
        orient="row",
    ).lazy()


HOME = [(f"NL{i}.AS", f"Dutch {i} N.V.", "AMS", "Netherlands", None) for i in range(20)]
HOME += [(f"DE{i}.DE", f"German {i} AG", "GER", "Germany", None) for i in range(20)]
US = [(f"US{i}", f"American {i} Inc.", "NYQ", "United States", None) for i in range(80)]
US += [(f"OTC{i}", f"Small {i} Inc.", "PNK", "United States", None) for i in range(10)]
CROSS = [
    (f"US{i}.F", f"American {i} Inc.", "FRA", "United States", None) for i in range(30)
]
CROSS += [(f"F{i}.F", f"Other {i} AG", "FRA", "Germany", None) for i in range(2)]
CROSS += [(f"F{i}F", f"Other {i} AG", "PNK", "Germany", None) for i in range(6)]
MARKET = [
    ("ASML.AS", "ASML Holding N.V.", "AMS", "Netherlands", "NL0010273215"),
    ("ASML", "ASML Holding N.V.", "NYQ", "Netherlands", "USN070592100"),
    ("ASMLF", "ASML Holding NV", "PNK", "Netherlands", "NL0010273215"),
    ("ASME.F", "ASML HOLDING EO -,09", "FRA", "Netherlands", None),
    ("ASML.TO", "ASML CDR (CAD Hedged)", "NYQ", "Netherlands", None),
    ("NXPI", "NXP Semiconductors N.V.", "NYQ", "Netherlands", None),
    ("NXP.F", "NXP Semiconductors N.V.", "FRA", "Netherlands", None),
    ("SAP.F", "Regional AG", "FRA", "Germany", None),
    ("TOMA.F", "Dutch 1 ADR", "FRA", None, None),
    *HOME,
    *US,
    *CROSS,
]


def _get_primary(rows: list[tuple]) -> set[str]:
    lazy = _create_frame(rows)
    ranks = listings_model.get_listing_ranks(lazy, listings_model.get_main_venues(lazy))
    return set(ranks.filter("primary_listing").get_column("symbol"))


def test_main_venues_lead_the_country_most_of_their_listings_come_from() -> None:
    """Test that the home exchanges are main venues and cross-trading venues are not."""
    venues = listings_model.get_main_venues(_create_frame(MARKET))
    assert {"AMS", "NYQ"} <= set(venues)
    assert not {"FRA", "PNK"} & set(venues)


def test_home_listing_is_primary() -> None:
    """Test that a company's listing on its home exchange is its primary listing."""
    primary = _get_primary(MARKET)
    assert "ASML.AS" in primary
    assert not {"ASML", "ASMLF", "ASME.F", "ASML.TO"} & primary


def test_largest_main_venue_abroad_without_a_home_listing() -> None:
    """Test a company that is only listed abroad, such as NXP in New York."""
    primary = _get_primary(MARKET)
    assert "NXPI" in primary
    assert "NXP.F" not in primary


def test_home_listing_off_the_main_venues() -> None:
    """Test companies only traded on a secondary venue of their own country."""
    primary = _get_primary(MARKET)
    assert {"OTC0", "SAP.F"} <= primary
    assert "US0.F" not in primary


def test_listing_without_a_country_joins_the_name_it_starts_with() -> None:
    """Test that 'Dutch 1 ADR' without a country is linked to 'Dutch 1 N.V.'."""
    assert "TOMA.F" not in _get_primary(MARKET)


def test_delisted_listings_never_hide_a_listed_one() -> None:
    """Test that a delisted home listing leaves the listing abroad primary."""
    lazy = _create_frame(MARKET).with_columns(
        (pl.col("symbol") == "ASML.AS").alias("delisted")
    )
    ranks = listings_model.get_listing_ranks(lazy, listings_model.get_main_venues(lazy))
    primary = set(ranks.filter("primary_listing").get_column("symbol"))
    assert "ASML" in primary


def test_trailing_words_are_measured_on_the_names() -> None:
    """Test that words ending many names are found and removed from name keys."""
    names = pl.Series(["Alpha Inc.", "Beta Inc", "Gamma N.V.", "Delta Holding"] * 100)
    words = listings_model.get_trailing_words(names)
    assert {"inc", "nv"} <= set(words)
    key = pl.select(
        listings_model.get_name_key(pl.lit("Nestlé S.A. Inc."), ["inc", "sa"])
    ).item()
    assert key == "nestle"


def test_share_classes_and_preferred_shares_are_not_primary() -> None:
    """Test that a company has one primary line per exchange: not its preferreds."""
    market = [
        *MARKET,
        (
            "US0^A",
            "American 0 Inc. Depositary Shares Series A",
            "NYQ",
            "United States",
            None,
        ),
        ("US1-PB", "American 1 Inc.", "NYQ", "United States", None),
        ("US2B", "American 2 Inc.", "NYQ", "United States", None),
    ]
    primary = _get_primary(market)
    assert {"US0", "US1", "US2"} <= primary
    assert not {"US0^A", "US1-PB", "US2B"} & primary


def test_names_match_with_or_without_dots() -> None:
    """Test that 'N.V.' and 'NV' or 'A/S' and 'AS' read the same."""
    words = pl.select(
        listings_model.get_words(pl.lit(pl.Series(["Novo A/S", "Novo AS", "Xyz N.V."])))
    ).to_series()
    assert words.to_list() == ["novo as", "novo as", "xyz nv"]


def test_names_match_without_accents() -> None:
    """Test that accented letters read as their plain letters, not as separators."""
    words = pl.select(
        listings_model.get_words(
            pl.lit(pl.Series(["L’Oréal", "Hermès", "Nestlé S.A.", "Ørsted"]))
        )
    ).to_series()
    assert words.to_list() == ["l oreal", "hermes", "nestle sa", "orsted"]


CURRENCIES = {"AMS": "EUR", "GER": "EUR", "FRA": "EUR", "NYQ": "USD", "PNK": "USD"}
CANADA = [(f"CA{i}.TO", f"Canadian {i} Inc.", "TOR", "Canada", None) for i in range(20)]


def _get_primary_with_currencies(rows: list[tuple]) -> set[str]:
    lazy = pl.DataFrame(
        [(*row, CURRENCIES.get(row[2], "CAD")) for row in rows],
        schema=["symbol", "name", "exchange", "country", "isin", "currency"],
        orient="row",
    ).lazy()
    ranks = listings_model.get_listing_ranks(lazy, listings_model.get_main_venues(lazy))
    return set(ranks.filter("primary_listing").get_column("symbol"))


def test_lines_abroad_in_another_currency_are_not_primary() -> None:
    """Test that a US company in euros on a regional venue full of US lines is not
    at home there, while a German company in euros is."""
    market = [
        *MARKET,
        *CANADA,
        ("GEC.F", "GENL EL CO DL", "FRA", "United States", None),
    ]
    primary = _get_primary_with_currencies(market)
    assert "GEC.F" not in primary
    assert "SAP.F" in primary


def test_local_receipts_are_not_primary() -> None:
    """Test that Canadian receipts of US companies in Toronto are not primary: by a
    name that starts with the company's, or by a word that names such lines only."""
    receipts = [
        (f"US{i}.TO", f"American {i} CDR (CAD Hedged)", "TOR", "United States", None)
        for i in range(25)
    ]
    receipts.append(("MU.TO", "Micron CDR (CAD Hedged)", "TOR", "United States", None))
    primary = _get_primary_with_currencies([*MARKET, *CANADA, *receipts])
    assert "US0" in primary
    assert not {symbol for symbol, *_ in receipts} & primary
    assert "CA0.TO" in primary


def test_one_primary_line_per_company_and_exchange() -> None:
    """Test share classes of the same length (BRK-A, BRK-B) and a symbol that extends
    the company's by a letter (GOOGM), but not a company with a longer symbol."""
    market = [
        *MARKET,
        ("BRK-A", "Berkshire Hathaway Inc.", "NYQ", "United States", "US0846701086"),
        ("BRK-B", "Berkshire Hathaway Inc.", "NYQ", "United States", "US0846707026"),
        ("BRYN.F", "Berkshire Hathaway Inc.", "FRA", "United States", "US0846707026"),
        ("GOOG", "Alphabet Inc.", "NYQ", "United States", "US02079K1079"),
        (
            "GOOGM",
            "Alphabet Inc. Depositary Shares Series A Preferred",
            "NYQ",
            "United States",
            "US02079K4040",
        ),
        ("BX", "Blackstone Inc.", "NYQ", "United States", "US09260D1072"),
        ("BXMT", "Blackstone Mortgage Trust", "NYQ", "United States", "US09257W1009"),
        ("FBNC", "First Bancorp", "NYQ", "United States", "US3189101062"),
        ("FNLC", "First Bancorp", "NYQ", "United States", "US31866P1021"),
    ]
    primary = _get_primary(market)
    assert "BRK-B" in primary
    assert "BRK-A" not in primary
    assert "GOOG" in primary
    assert "GOOGM" not in primary
    assert {"BX", "BXMT", "FBNC", "FNLC"} <= primary


def test_lines_without_a_home_are_never_receipts() -> None:
    """Test that ETFs, which have no country, keep their primary listings on the main
    venues the equities define."""
    rows = [
        (f"E{i}", f"Fund {i} Bitcoin ETF", f"EX{i % 3}", None, None) for i in range(60)
    ]
    lazy = pl.DataFrame(
        [(*row, "USD") for row in rows],
        schema={
            column: pl.String
            for column in ["symbol", "name", "exchange", "country", "isin", "currency"]
        },
        orient="row",
    ).lazy()
    ranks = listings_model.get_listing_ranks(lazy, ["EX0", "EX1", "EX2"])
    assert ranks["primary_listing"].all()


def test_funds_without_a_home_count_the_exchanges_of_their_isin() -> None:
    """Test that funds sharing a generic name are not counted as one fund's listings."""
    rows = [
        ("EBIT.TO", "Bitcoin ETF", "TOR", None, "CA30053N1033", "CAD"),
        ("EBIT-U.TO", "Bitcoin ETF", "TOR", None, "CA30053N1033", "USD"),
        ("BBIT.SW", "Bitcoin ETF", "EBS", None, "CH1593447597", "CHF"),
        ("SPY", "SPDR S&P 500 ETF", "PCX", None, "US78462F1030", "USD"),
        ("SPY5.L", "SPDR S&P 500 UCITS ETF", "LSE", None, "IE00B6YX5C33", "USD"),
        ("SPY5.DE", "SPDR S&P 500 UCITS ETF", "GER", None, "IE00B6YX5C33", "EUR"),
    ]
    lazy = pl.DataFrame(
        rows,
        schema={
            column: pl.String
            for column in ["symbol", "name", "exchange", "country", "isin", "currency"]
        },
        orient="row",
    ).lazy()
    ranks = listings_model.get_listing_ranks(lazy, ["TOR", "EBS", "PCX", "LSE"])
    listings = dict(zip(ranks["symbol"], ranks["listings"]))
    assert listings["EBIT-U.TO"] == listings["BBIT.SW"] == 1
    assert listings["SPY5.L"] == listings["SPY5.DE"] == 2


def test_largest_home_market_abroad_ignores_foreign_lines() -> None:
    """Test that a venue full of foreign lines does not outrank a larger home market."""
    french = [(f"FR{i}.PA", f"French {i} SA", "PAR", "France", None) for i in range(30)]
    regional = [
        (f"FR{i}.HM", f"French {i} SA", "HAM", "France", None) for i in range(30)
    ]
    rows = [
        *MARKET,
        *french,
        *regional[:4],
        *[(f"DE{i}.HM", f"German {i} AG", "HAM", "Germany", None) for i in range(25)],
        ("AIR.PA", "Airbus SE", "PAR", "Netherlands", "NL0000235190"),
        ("AIR.HM", "Airbus SE", "HAM", "Netherlands", "NL0000235190"),
    ]
    primary = _get_primary(rows)
    assert "AIR.PA" in primary
    assert "AIR.HM" not in primary


def test_symbol_shapes_of_receipts_are_not_primary() -> None:
    """Test that a line abroad whose symbol shape only receipts have is not primary."""
    letters = [chr(65 + i // 26) + chr(65 + i % 26) for i in range(30)]
    rows = [
        (f"B{c}3.SA", f"Brasil{c.lower()} SA", "SAO", "Brazil", "BRL") for c in letters
    ]
    rows += [
        (f"U{c}", f"American{c.lower()} Inc.", "NYQ", "United States", "USD")
        for c in letters
    ]
    rows += [
        (f"U{c}34.SA", f"American{c.lower()} Inc.", "SAO", "United States", "BRL")
        for c in letters
    ]
    rows += [(f"{c}.T", f"Japan{c.lower()} KK", "JPX", "Japan", "JPY") for c in letters]
    # The US market is far larger than its receipts in Brazil, as in reality.
    rows += [
        (f"V{i}", f"Venture{i} Inc.", "NYQ", "United States", "USD") for i in range(300)
    ]
    rows += [("TMCO34.SA", "TOYOTAMO DRN", "SAO", "Japan", "BRL")]
    lazy = pl.DataFrame(
        rows, schema=["symbol", "name", "exchange", "country", "currency"], orient="row"
    ).lazy()
    ranks = listings_model.get_listing_ranks(lazy, listings_model.get_main_venues(lazy))
    primary = set(ranks.filter("primary_listing").get_column("symbol"))
    assert {"BAA3.SA", "UAA"} <= primary
    assert not {"UAA34.SA", "TMCO34.SA"} & primary


def test_line_abroad_with_the_share_isin_wins() -> None:
    """Test that abroad, a line with the share's ISIN beats one without."""
    rows = [
        *MARKET,
        ("GLEN.L", "Glencore plc", "AMS", "Switzerland", "JE00B4T3BW64"),
        ("GLC.AX", "Glencore plc", "NYQ", "Switzerland", None),
    ]
    primary = _get_primary(rows)
    assert "GLEN.L" in primary
    assert "GLC.AX" not in primary


def _rank(rows: list[tuple]) -> set[str]:
    lazy = pl.DataFrame(
        rows,
        schema={
            c: pl.String
            for c in ["symbol", "name", "exchange", "country", "currency", "isin"]
        },
        orient="row",
    ).lazy()
    ranks = listings_model.get_listing_ranks(lazy, listings_model.get_main_venues(lazy))
    return set(ranks.filter("primary_listing").get_column("symbol"))


def _companies(prefix: str, exchange: str, country: str, currency: str, n: int) -> list:
    return [
        (f"{prefix}{i}", f"{prefix}co{i} Inc.", exchange, country, currency, None)
        for i in range(n)
    ]


MARKETS = [
    *_companies("US", "NYQ", "United States", "USD", 120),
    *_companies("FR", "PAR", "France", "EUR", 60),
    *_companies("DE", "GER", "Germany", "EUR", 30),
    *_companies("GR", "GER", "United States", "EUR", 50),
    *_companies("CZ", "PRA", "Czech Republic", "CZK", 20),
    *_companies("AT", "PRA", "Austria", "CZK", 6),
    *_companies("VU", "VIE", "United States", "EUR", 60),
    *_companies("VA", "VIE", "Austria", "EUR", 25),
    *_companies("UK", "LSE", "United Kingdom", "GBP", 60),
    *_companies("AQ", "AQS", "United Kingdom", "GBP", 25),
]


def test_country_without_main_venue_takes_its_home_venue() -> None:
    """Test that Vienna, full of foreign lines, is Austria's home rather than Prague."""
    rows = [
        *MARKETS,
        ("FACC.VI", "FACC AG", "VIE", "Austria", "EUR", "AT00000FACC2"),
        ("FACC.PR", "FACC AG", "PRA", "Austria", "CZK", "AT00000FACC2"),
    ]
    primary = _rank(rows)
    assert "FACC.VI" in primary
    assert "FACC.PR" not in primary


def test_home_line_without_isin_gives_way() -> None:
    """Test that a domestic line without an ISIN gives way to the same name with one."""
    rows = [
        *MARKETS,
        (
            "AVON.L",
            "Avon Technologies plc",
            "LSE",
            "United Kingdom",
            "GBP",
            "GB0000667013",
        ),
        ("AVON.AQ", "Avon Technologies plc", "AQS", "United Kingdom", "GBP", None),
    ]
    primary = _rank(rows)
    assert "AVON.L" in primary
    assert "AVON.AQ" not in primary


def test_line_abroad_on_a_selective_venue_in_the_isin_currency() -> None:
    """Test Paris over New York for a Dutch-ISIN company based in Switzerland, while a
    euro line on Xetra, full of foreign lines, doesn't beat New York."""
    rows = [
        *MARKETS,
        *_companies("NL", "AMS", "Netherlands", "EUR", 30),
        *[(f"IE{i}", f"ieco{i} plc", "ISE", "Ireland", "EUR", None) for i in range(25)],
        ("STM", "STMicroelectronics N.V.", "NYQ", "Switzerland", "USD", "NL0000226223"),
        (
            "STMPA.PA",
            "STMicroelectronics N.V.",
            "PAR",
            "Switzerland",
            "EUR",
            "NL0000226223",
        ),
        ("ACN", "Accenture plc", "NYQ", "United Kingdom", "USD", "IE00B4BNMY34"),
        ("CSA.DE", "Accenture plc", "GER", "United Kingdom", "EUR", "IE00B4BNMY34"),
        ("NL0.AS", "nlco0 Inc.", "AMS", "Netherlands", "EUR", "NL0000000001"),
        ("IE0", "ieco0 plc", "ISE", "Ireland", "EUR", "IE0000000001"),
    ]
    primary = _rank(rows)
    assert "STMPA.PA" in primary and "STM" not in primary
    assert "ACN" in primary and "CSA.DE" not in primary


def test_known_country_is_kept() -> None:
    """Test that a company abroad keeps its own country, not that of a namesake."""
    rows = [
        *MARKETS,
        *_companies("IN", "NSE", "India", "INR", 40),
        ("FRONTCORP.NS", "Frontline Corporation Limited", "NSE", "India", "INR", None),
        ("FRO", "Frontline Plc", "NYQ", "Cyprus", "USD", "CY0200352116"),
    ]
    assert "FRO" in _rank(rows)


def test_large_home_market_beats_small_main_venues_it_leads() -> None:
    """Test that London, not the small Aquis, is the UK's home when Aquis leads its share."""
    uk = [
        (f"U{i}.L", f"Brit {i} plc", "LSE", "United Kingdom", "GBP", f"GB000000{i:04d}")
        for i in range(60)
    ]
    uk += [
        (f"U{i}-GB.AQ", f"Brit {i} PLC", "AQS", "United Kingdom", "GBP", None)
        for i in range(40)
    ]
    uk += [
        (f"X{i}.L", f"Other {i} Inc.", "LSE", "United States", "GBP", None)
        for i in range(50)
    ]
    lazy = pl.DataFrame(
        [*[m for m in MARKETS if m[2] not in ("LSE", "AQS")], *uk],
        schema={
            c: pl.String
            for c in ["symbol", "name", "exchange", "country", "currency", "isin"]
        },
        orient="row",
    ).lazy()
    main = listings_model.get_main_venues(lazy)
    assert "AQS" in main
    assert listings_model.get_home_venues(lazy, main)["United Kingdom"] == "LSE"
    ranks = listings_model.get_listing_ranks(lazy, main)
    primary = set(ranks.filter("primary_listing").get_column("symbol"))
    assert "U1.L" in primary
    assert "U1-GB.AQ" not in primary


def test_namesakes_with_other_identifiers_stay_apart() -> None:
    """Test that a shared first word links a line only when its identifiers allow it."""
    lines = [
        ("GRN", "Greene Bancorp Inc.", "NYQ", "United States", "US3943571071"),
        ("GRNA.F", "Greene Bancorp Holding", "FRA", "United States", "US3943572061"),
        ("GRNX", "Greene Concepts Inc.", "PNK", "United States", "US3944561055"),
    ]
    primary = _get_primary([*MARKET, *lines])
    assert {"GRN", "GRNX"} <= primary
    assert "GRNA.F" not in primary
    # A shared LEI outweighs another issuer code.
    lazy = _create_frame([*MARKET, *lines]).with_columns(
        pl.when(pl.col("symbol").is_in(["GRN", "GRNX"]))
        .then(pl.lit("5493000000000000GRN1"))
        .alias("lei")
    )
    ranks = listings_model.get_listing_ranks(lazy, listings_model.get_main_venues(lazy))
    assert "GRNX" not in ranks.filter("primary_listing").get_column("symbol")


def test_xetra_leads_germany() -> None:
    """Test that Xetra outranks Hamburg, which stays primary for shares only there."""
    lines = [
        *[(f"DE{i}.HM", f"German {i} AG", "HAM", "Germany", None) for i in range(25)],
        *[
            (f"US{i}.DE", f"American {i} Inc.", "GER", "United States", None)
            for i in range(60)
        ],
        ("LOC.HM", "Local Brewery AG", "HAM", "Germany", "DE000A0LOCL1"),
    ]
    lazy = _create_frame([*MARKET, *lines])
    main = listings_model.get_main_venues(lazy)
    assert "HAM" in main and "GER" not in main
    ranks = listings_model.get_listing_ranks(lazy, main)
    primary = set(ranks.filter("primary_listing").get_column("symbol"))
    assert {"DE1.DE", "LOC.HM"} <= primary
    assert "DE1.HM" not in primary
