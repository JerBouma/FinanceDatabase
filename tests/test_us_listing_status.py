"""US Listing Status Test Module"""

import os

import pandas as pd

from scripts.equities import equities_controller, equities_model, status_model

NASDAQ = b"""Symbol|Security Name|Market Category|Test Issue|Financial Status|Round Lot Size|ETF|NextShares
AAPL|Apple Inc. - Common Stock|Q|N|N|100|N|N
ZXZZT|NASDAQ TEST STOCK|G|Y|N|100|N|N
"""
OTHER = b"""ACT Symbol|Security Name|Exchange|CQS Symbol|ETF|Round Lot Size|Test Issue|NASDAQ Symbol
BRK.B|Berkshire Hathaway Inc. Class B|N|BRK.B|N|100|N|BRK.B
ABR$D|Arbor Realty Trust 6.375% Series D Preferred|N|ABRpD|N|100|N|ABR-D
BCO|Brinks Company (The) Common Stock|N|BCO|N|100|N|BCO
PMTV|PennyMac Mortgage Investment Trust 9.00% Senior Notes due 2030|N|PMTV|N|100|N|PMTV
"""


def test_symbols_match_in_every_spelling() -> None:
    """Test that directory and database spellings share one key."""
    assert status_model.convert_symbol("BRK.B") == status_model.convert_symbol("BRK-B")
    assert (
        status_model.convert_symbol("ABR$D")
        == status_model.convert_symbol("ABR^D")
        == status_model.convert_symbol("ABR-PD")
    )
    assert status_model.convert_symbol("X.U") == status_model.convert_symbol("X-UN")
    assert status_model.convert_symbol("X.WS") == status_model.convert_symbol("X-WT")
    assert status_model.convert_symbol("TY$") == status_model.convert_symbol("TY-P")
    assert status_model.convert_symbol("BAC$K") != status_model.convert_symbol("BACK")


def test_status_changes_follow_the_directory() -> None:
    """Test delisting what is gone and relisting the same company, never notes."""
    listed = status_model.read_directory(NASDAQ, OTHER)
    assert "ZXZZT" not in listed
    frame = pd.DataFrame(
        {
            "name": [
                "Apple Inc.",
                "Berkshire Hathaway Inc.",
                "Arbor Realty Trust",
                "Talend S.A.",
                "The Brink's Company",
                "PennyMac Mortgage Investment Trust",
            ],
            "delisted": ["False", "False", "False", "False", "True", "True"],
        },
        index=["AAPL", "BRK-B", "ABR^D", "TLND", "BCO", "PMTV"],
    )
    delist, relist = status_model.get_status_changes(frame, listed)
    assert delist == ["TLND"]
    assert relist == ["BCO"]


def test_us_etfs_follow_the_directory(tmp_path, monkeypatch) -> None:
    """Test that a US ETF the directory no longer lists is delisted, and relisted."""
    monkeypatch.setattr(status_model, "MINIMUM_DIRECTORY", 1)
    monkeypatch.setattr(status_model, "MAX_DELISTED_SHARE", 1)
    other = OTHER + b"SPY|SPDR S&P 500 ETF Trust|P|SPY|Y|100|N|SPY\n"
    for folder in ("equities", "etfs"):
        os.makedirs(tmp_path / folder)
    pd.DataFrame(
        {"name": ["Apple Inc."], "delisted": ["False"]}, index=["AAPL"]
    ).rename_axis("symbol").to_csv(tmp_path / "equities" / "NMS.csv")
    pd.DataFrame(
        {
            "name": ["SPDR S&P 500 ETF Trust", "Cambria Fail ETF"],
            "delisted": ["True", "False"],
        },
        index=["SPY", "FAIL"],
    ).rename_axis("symbol").to_csv(tmp_path / "etfs" / "PCX.csv")
    assert equities_controller.update_us_listing_status(
        str(tmp_path), NASDAQ, other
    ) == (1, 1)
    etfs = pd.read_csv(tmp_path / "etfs" / "PCX.csv", index_col=0, dtype=str)
    assert etfs["delisted"].to_dict() == {"FAIL": "True", "SPY": "False"}


def test_us_listings_move_to_their_new_exchange(tmp_path, monkeypatch) -> None:
    """Test that an OTC company now on Nasdaq moves, but not another company."""
    monkeypatch.setattr(status_model, "MINIMUM_DIRECTORY", 1)
    monkeypatch.setattr(status_model, "MAX_DELISTED_SHARE", 1)
    nasdaq = (
        NASDAQ
        + b"KULR|KULR Technology Group, Inc. - Common Stock|S|N|N|100|N|N\n"
        + b"PHOS|First Phosphate Corp. - American Depositary Shares|G|N|N|100|N|N\n"
        + b"HYAC|Haymaker Acquisition Corp. V - Class A|S|N|N|100|N|N\n"
        + b"TIER|Tier Corp. - Common Stock|Q|N|N|100|N|N\n"
    )
    os.makedirs(tmp_path / "equities")
    rows = {
        "NCM": ("XNAS", {"AAA": "Aaa Inc.", "TIER": "Tier Corp."}),
        "NMS": ("XNAS", {"AAPL": "Apple Inc."}),
        "PNK": (
            "OTCM",
            {
                "HYAC": "Haymaker Acquisition Corp. III",
                "KULR": "KULR Technology Group, Inc.",
                "PHOS": "Phosphate Holdings, Inc.",
            },
        ),
    }
    for file, (mic, names) in rows.items():
        pd.DataFrame(
            {
                "name": names,
                "exchange": file,
                "mic": mic,
                "market": f"{file} market",
                "delisted": "False",
            }
        ).rename_axis("symbol").to_csv(tmp_path / "equities" / f"{file}.csv")
    assert equities_controller.move_us_listings(str(tmp_path), nasdaq, OTHER) == 1
    ncm = pd.read_csv(tmp_path / "equities" / "NCM.csv", index_col=0, dtype=str)
    assert list(ncm.index) == ["AAA", "KULR", "TIER"]
    assert ncm.loc["KULR", ["exchange", "mic", "market"]].to_list() == [
        "NCM",
        "XNAS",
        "NCM market",
    ]
    otc = pd.read_csv(tmp_path / "equities" / "PNK.csv", index_col=0, dtype=str)
    assert list(otc.index) == ["HYAC", "PHOS"]


def test_lines_abroad_of_a_delisted_home_share_are_stale() -> None:
    """Test that a German line of a share delisted at home goes too."""
    equities = pd.DataFrame(
        {
            "exchange": ["NYQ", "NYQ", "GER", "GER", "GER", "NYQ", "GER"],
            "country": [
                "United States",
                "United States",
                "Germany",
                "United States",
                "United States",
                "United States",
                "United States",
            ],
            "isin": ["US1", "US2", "DE1", "US1", "US2", "US3", "US3"],
            "delisted": ["True", "False", "False", "False", "False", "True", "False"],
        },
        index=["EA", "MSFT", "SAP.DE", "ERT.DE", "MSF.DE", "TWTR", "TWR.DE"],
    )
    german = pd.DataFrame(
        {"exchange": "GER", "country": "Germany", "isin": "", "delisted": "False"},
        index=[f"DE{i}.DE" for i in range(5)],
    )
    equities = pd.concat([equities, german])
    equities["isin"] = (
        equities["isin"].str.ljust(12, "0").where(equities["isin"] != "", "")
    )
    assert sorted(status_model.find_stale_lines(equities)) == ["ERT.DE", "TWR.DE"]


def test_us_lines_follow_the_directory_not_the_home_market() -> None:
    """Test that a NASDAQ line stays when the home listing abroad is delisted."""
    equities = pd.DataFrame(
        {
            "exchange": ["VAN", "NMS", "NMS", "NMS", "BER", "BER", "BER"],
            "country": ["Canada", "Canada", "United States", "United States"]
            + ["Canada", "Germany", "Germany"],
            "isin": ["CA0000000001", "CA0000000001", "US0000000001", "US0000000002"]
            + ["CA0000000001", "DE0000000001", "DE0000000002"],
            "delisted": ["True", "False", "False", "False", "False", "False", "False"],
        },
        index=["AZ.V", "AZ", "AAPL", "MSFT", "A23.BE", "SAP.BE", "BAS.BE"],
    )
    assert status_model.find_stale_lines(equities) == ["A23.BE"]


def test_regional_german_lines_follow_xetra_and_frankfurt() -> None:
    """Test that a Berlin line goes when its ticker is delisted on Xetra and Frankfurt."""
    equities = pd.DataFrame(
        {
            "exchange": ["GER", "FRA", "BER", "GER", "BER"],
            "delisted": ["True", "True", "False", "False", "False"],
        },
        index=["GLP.DE", "GLP.F", "GLP.BE", "SAP.DE", "SAP.BE"],
    )
    assert status_model.find_stale_german_lines(equities) == ["GLP.BE"]


def test_reused_tickers_make_way_for_the_new_company() -> None:
    """Test that only a delisted row of another company gives up its ticker."""
    equities = pd.DataFrame(
        {
            "name": ["Barnes Group Inc.", "Barrick Gold Corporation", "Apple Inc."],
            "delisted": ["True", "True", "False"],
        },
        index=["B", "GOLD", "AAPL"],
    )
    feed = pd.DataFrame(
        {
            "name": [
                "Barrick Mining Corporation Common Shares",
                "Barrick Gold Corp",
                "Apple Inc. Common Stock",
            ]
        },
        index=["B", "GOLD", "AAPL"],
    )
    assert equities_model.find_reused_tickers(equities, feed) == ["B"]


def test_new_rows_carry_the_company_name() -> None:
    """Test that the share-type suffix of a feed name is dropped."""
    for feed, name in [
        ("Zevia PBC Class A Common Stock", "Zevia PBC"),
        ("Boyd Group Services Inc. Common Shares", "Boyd Group Services Inc."),
        (
            "Velos Acquisition I Corp. Class A Ordinary shares",
            "Velos Acquisition I Corp.",
        ),
        ("XCHG Limited American Depositary Share", "XCHG Limited"),
        (
            "Haleon plc American Depositary Shares (Each representing two Ordinary Shares)",
            "Haleon plc",
        ),
        ("Star Holdings Shares of Beneficial Interest", "Star Holdings"),
        ("Boeing Company (The)", "The Boeing Company"),
        (
            "Pebblebrook Hotel Trust Preferred Shares of Beneficial Interest",
            "Pebblebrook Hotel Trust Preferred Shares of Beneficial Interest",
        ),
        ("Apple Inc.", "Apple Inc."),
        ("Common Stock", "Common Stock"),
    ]:
        assert equities_model.remove_share_type(feed) == name


def test_feed_symbols_get_the_database_notation(monkeypatch) -> None:
    """Test that share classes and preferred shares are written as BRK-A and ABR-PD."""
    symbols = ["BRK/A", "ABR^D", "TY^", *(f"T{number}" for number in range(100))]
    feed = pd.DataFrame({"symbol": symbols, "name": "Company"})
    monkeypatch.setattr(pd, "read_json", lambda *_, **__: feed.copy())
    loaded = equities_model.load_feed("nyse")
    assert list(loaded.index[:3]) == ["BRK-A", "ABR-PD", "TY-P"]


def test_share_that_left_home_but_trades_on_another_local_exchange_stays() -> None:
    """Test that lines stay while an exchange of mostly local companies lists the share."""
    equities = pd.DataFrame(
        {
            "exchange": ["AMS", "MCE", "GER"] + ["AMS"] * 4 + ["MCE"] * 4 + ["GER"] * 4,
            "country": ["Netherlands"] * 7
            + ["Spain"] * 4
            + ["Germany", "United States"] * 2,
            "isin": ["NL0000000001"] * 3 + [""] * 12,
            "delisted": ["True"] + ["False"] * 14,
        },
        index=["FER.AS", "FER.MC", "8ZQ.DE"] + [f"X{i}" for i in range(12)],
    )
    assert status_model.find_stale_lines(equities) == []
    equities.loc["FER.MC", "delisted"] = "True"
    assert status_model.find_stale_lines(equities) == ["8ZQ.DE"]
