"""Listings Tests"""

import json
import sys
from pathlib import Path

import pandas as pd
import requests

from scripts.listings import (
    database_model,
    enrichment_model,
    helpers,
    listings_controller,
    sources_model,
)

EQ_HEADER = (
    "symbol,name,summary,currency,sector,industry_group,industry,exchange,mic,market,"
    "country,state,city,zipcode,website,market_cap,isin,cusip,figi,composite_figi,"
    "shareclass_figi,cik,lei,delisted\n"
)
ETF_HEADER = "symbol,name,currency,summary,category_group,category,family,exchange,mic,isin,delisted\n"


def create_equity_row(symbol, name, exchange, mic, market, isin="", delisted="False"):
    return f"{symbol},{name},,CAD,,,,{exchange},{mic},{market},,,,,,,{isin},,,,,,,{delisted}\n"


def create_database(tmp_path: Path) -> Path:
    """A tiny database: Toronto/Venture equities, one ETF file and an index file."""
    root = tmp_path / "database"
    (root / "equities").mkdir(parents=True)
    (root / "etfs").mkdir()
    (root / "equities" / "TOR.csv").write_text(
        EQ_HEADER
        + create_equity_row(
            "ABC.TO", "Abc Mining Corp.", "TOR", "XTSE", "Toronto Stock Exchange"
        )
        + create_equity_row(
            "OLD.TO", "Renamed Holdings Inc.", "TOR", "XTSE", "Toronto Stock Exchange"
        )
    )
    (root / "equities" / "VAN.csv").write_text(
        EQ_HEADER
        + create_equity_row(
            "HCO.P.V", "Hansco Capital Corp", "VAN", "XTSX", "TSX Venture Exchange"
        )
    )
    (root / "etfs" / "TOR.csv").write_text(
        ETF_HEADER
        + "ZZZ.TO,Existing ETF,CAD,,,,,TOR,XTSE,,False\n"
        + "iii.TO,iShares One ETF,CAD,,,,BlackRock Asset Management,TOR,XTSE,,False\n"
    )
    (root / "indices.csv").write_text("symbol,name\nNEWI.TO,An index that collides\n")
    return root


def create_tsx_json(companies: list[tuple[str, list[str]]]) -> bytes:
    """TSX directory JSON with enough padding companies to pass the length check."""
    results = [
        {
            "symbol": s[0],
            "name": name,
            "instruments": [{"symbol": x, "name": name} for x in s],
        }
        for name, s in companies
    ]
    results += [
        {
            "symbol": f"PAD{i}",
            "name": f"Padding {i} Inc.",
            "instruments": [{"symbol": f"PAD{i}", "name": "x"}],
        }
        for i in range(1001)
    ]
    return json.dumps({"results": results}).encode()


def test_yahoo_canada_symbols() -> None:
    """Test that Canadian symbols are converted to Yahoo Finance symbols."""
    assert helpers.convert_to_yahoo_canada("BCE.PR.A") == "BCE-PA"
    assert helpers.convert_to_yahoo_canada("TD.PF.A") == "TD-PFA"
    assert helpers.convert_to_yahoo_canada("GASX.WT.A") == "GASX-WTA"
    assert helpers.convert_to_yahoo_canada("AD.UN") == "AD-UN"
    assert helpers.convert_to_yahoo_canada("BN") == "BN"


def test_canada_names_distinguish_classes() -> None:
    """Test that Canadian names distinguish share classes."""
    assert helpers.get_canada_name("BCE Inc.", "BCE") == "BCE Inc."
    assert (
        helpers.get_canada_name("BCE Inc.", "BCE.PR.A")
        == "BCE Inc. Preferred Shares (BCE.PR.A)"
    )
    assert (
        helpers.get_canada_name("Algoma Steel", "ASTL.WT")
        == "Algoma Steel Warrants (ASTL.WT)"
    )
    assert (
        helpers.get_canada_name("Spectre Capital", "SOO.P") == "Spectre Capital"
    )  # CPC: only listing


def test_symbol_key_and_name_normalisation() -> None:
    """Test that symbol keys and names are normalised."""
    assert helpers.get_symbol_key("HCO.P.V") == helpers.get_symbol_key("HCO-P.V")
    assert helpers.get_symbol_key("ESGF.TO") == helpers.get_symbol_key(
        "ESG-F.TO"
    )  # names decide, see below
    assert helpers.normalize_name("ABC Holdings Limited") == helpers.normalize_name(
        "Abc Ltd."
    )


def test_dated_name_skips_debt_but_keeps_shares() -> None:
    """Test that notes and debentures are skipped while shares and preferreds are kept."""
    for debt in [
        "Brookfield Finance Inc. 4.50% Perpetual Subordinated Notes",
        "Dime Commercial Bancshares Inc. 9.000% Junior Subordinated Notes",
        "DTE Energy Company 2021 Series E 4.375% Junior Subordinated Debentures",
        "BRC Group Holdings Inc. 5% Sr. Notes due 2026",
        "Corts Trust for BellSouth Debentures",
        "Sify Technologies Limited Rights expiring 6/21/2024",
        "ContraVir Pharmaceuticals, Inc. Warrants expiration 07/03/2023",
        "Comcast Holdings ZONES",
    ]:
        assert helpers.DATED_NAME.search(debt), debt
    for share in [
        "Apple Inc. Common Stock",
        "KeyCorp Depositary Shares each representing a 1/40th ownership interest",
        "Soluna Holdings Inc 9.0% Series A Cumulative Perpetual Preferred Stock",
        "Senior Connect Acquisition Corp. I Class A Ordinary Shares",
        "RLX Technology Inc. American Depositary Shares, each representing the right"
        " to receive one Class A ordinary share",
    ]:
        assert not helpers.DATED_NAME.search(share), share


def test_check_non_share_finds_papers_but_keeps_shares() -> None:
    """Test the rule that keeps bonds, notes, warrants and certificates out of equities."""
    for name, country, isin in [
        ("NL 0.75% 15JUL28", "Netherlands", ""),
        ("ABB 07/09/2023 3.31% ASB Bank", "", ""),
        ("SAYONA RTS 13APR", "", ""),
        ("UCH CW CALL SAIPEM 3,2 A 151222", "", ""),
        ("VON CW PUT DAX 14000 E", "", ""),
        ("Nestle 18-28", "", ""),
        ("AT&T Inc. 5.35% GLB NTS 66", "United States", ""),
        ("AEGON 1.769%PL", "Netherlands", ""),
        ("Sec Red NCD 9.12% Sr.I", "", ""),
        ("CO. RABOBANK 21/UND. FLR", "", "XS2332245370"),
        ("Waran Seri I Zyrexindo Mandiri", "", ""),
        ("TETRA BIO PHARMA INC WTS A", "", ""),
        ("Atossa Genetics Inc. WT EXP 052421", "", ""),
        ("Comcast Holdings ZONES", "United States", ""),
        ("Sec Red NCD Sr.VIII", "", ""),
        ("Theta Asset Management Ltd EXCH TRADED BOND UNITS", "Australia", ""),
        ("VextScienceWts", "", ""),
        ("Terranet Holding AB TO3 B", "Sweden", ""),
        ("Volvo. AB ser. B KO 1(220)", "Sweden", ""),
        ("Volvo. AB ser. B SO 2(196)", "Sweden", ""),
        ("EB OE TL.Z./AIXTRON", "", ""),
        ("RCB OE TS.Z./HENKEL VZ", "", ""),
        ("Rights Issue Of Fawry For Banki", "", ""),
        ("CSOP Hang Seng Index Daily (2x) Leveraged Product", "", ""),
        ("CHI-X AUSTRALIA 200 MARKET CAPITALISATION PRICE RETURN INDEX", "", ""),
        ("Chevron 14/17", "", ""),
        ("ENGIE 13/UND.FLR", "", ""),
        ("CHAPARRAL ENERGY18/23REGS", "", ""),
        ("BK NOVA SCOTIA 2027 FLR", "", ""),
        ("K.F.W.ANL.V.13/2020 DL", "", ""),
        ("S IMMO 14-19 MTN 2", "", ""),
        ("Australia 2025 CI", "", ""),
        ("P. C. DE NETUNO, EMISION 2020-I", "", ""),
        ("P.C. CALOX INTERNATIONAL EM. 20", "", ""),
        ("Synthetic Fixed-Income Securities Inc 6.375% (STRATS) Cl A-1", "", ""),
        (
            "Structures Products Cp 8% CorTS Issued by Peco Energy Cap Tr II Preferred Stock",
            "",
            "",
        ),
        ("PPlus Tr GSC-2 Tr Ctf Fltg Rate", "", ""),
        ("Lehman ABS 3.50 3.50% Adjustable Corp Backed Tr Certs GS Cap I", "", ""),
        ("CABCO TR FOR J C PENNEY", "", ""),
        ("ADOCIA BSA", "", "FR001400XVZ4"),
        ("BIOPHYTIS BSA31", "", ""),
        ("Cybergun Bsa 2", "", ""),
        ("BIOSYNEX BSAR", "", ""),
        ("BANIJAY GROUP WARR", "", ""),
        ("WARR EHI", "", ""),
        ("SOLUTIONS 30 SE DS", "", ""),
    ]:
        assert helpers.check_non_share(name, country, isin), name
    for name, country, isin in [
        ("ASML Holding N.V.", "Netherlands", "NL0010273215"),
        ("GL.WELLNESS STRATS INC.", "", ""),
        ("Atlas Corp. 7.875% Series H", "United Kingdom", ""),
        ("KeyCorp Depositary Shares each representing a 1/40th ownership", "", ""),
        ("Samsung Electronics Co., Ltd. Sponsored GDR", "South Korea", ""),
        ("FEDERAL INTL (2000)", "", ""),
        ("CODERE SA EO 0,50", "", ""),
        ("Callaway Golf Company", "United States", ""),
        ("WT Microelectronics Co., Ltd.", "Taiwan", ""),
        ("Time Zones Inc.", "United States", ""),
        ("NCD Co.,Ltd.", "Japan", ""),
        ("Law Debenture Corporation", "United Kingdom", ""),
        ("Totalenergies SE", "France", ""),
        ("20/20 Biolabs Inc. Common Stock", "United States", ""),
        ("MTN Group Limited", "South Africa", ""),
        ("Alphabet Inc. Depositary Shares representing a 1/20th Interest", "", ""),
        ("PC Jeweller Limited", "India", ""),
        ("WTS Capital Bhd", "Malaysia", ""),
        ("BSA Limited", "Australia", ""),
        ("DS Smith Plc", "United Kingdom", ""),
        ("SOLUTIONS 30 SE", "", ""),
    ]:
        assert not helpers.check_non_share(name, country, isin), name


def test_parse_tsx_skips_debt_and_ambiguous_funds() -> None:
    """Test that the TSX parser skips debt and ambiguous funds."""
    raw = create_tsx_json(
        [
            ("Abc Mining Corp.", ["ABC", "ABC.DB.A"]),
            ("Maple ETF", ["MPL", "MPL.U"]),
            ("Maple Income Fund", ["MIF"]),
        ]
    )
    result = sources_model.parse_tsx(raw, raw)
    tor = {x.symbol: x for x in result.listings if x.file == "TOR"}
    assert "ABC-DBA.TO" not in tor and "MIF.TO" not in tor
    assert tor["MPL.TO"].kind == "etfs" and tor["MPL-U.TO"].currency == "USD"
    assert "ABC-DBA.TO" in result.official["TOR"]  # still counts as listed


def test_parse_nasdaq_trader_only_etfs() -> None:
    """Test that the Nasdaq Trader parser only returns ETFs."""
    nasdaq = "Symbol|Security Name|Market Category|Test Issue|Financial Status|Round Lot Size|ETF|NextShares\n"
    nasdaq += "AAAP|Pacer ETF |G|N|N|100|Y|N\nAAPL|Apple Inc.|Q|N|N|100|N|N\nTEST|Test ETF|G|Y|N|100|Y|N\n"
    nasdaq += "".join(f"X{i}|Pad|Q|N|N|100|N|N\n" for i in range(3001))
    other = "ACT Symbol|Security Name|Exchange|CQS Symbol|ETF|Round Lot Size|Test Issue|NASDAQ Symbol\n"
    other += "SPY|SPDR S&P 500 ETF Trust|P|SPY|Y|100|N|SPY\nABR$D|Arbor Pref|N|ABRpD|N|100|N|ABR-D\n"
    other += "".join(f"Y{i}|Pad|N|Y{i}|N|100|N|Y{i}\n" for i in range(5001))
    result = sources_model.parse_nasdaq_trader(nasdaq.encode(), other.encode())
    got = {(x.file, x.symbol, x.name) for x in result.listings}
    assert got == {
        ("NGM", "AAAP", "Pacer ETF"),
        ("PCX", "SPY", "SPDR S&P 500 ETF Trust"),
    }


def test_parse_european_etf_lists() -> None:
    """Test the Euronext, Xetra and SIX parsers on their published formats."""
    euronext = '\ufeffName;ISIN;Symbol;Market;Currency;"Open Price";Volume\n'
    euronext += '"European ETFS, Funds, ETVs, ETNs. Type : ETFs"\n"11 Oct 2026"\n'
    euronext += '"VanguardFAWACC";IE00BK5BQT80;VWCE;"Euronext Amsterdam";EUR;1;2\n'
    euronext += (
        '"AMUETFMXUSSCXPAR";IE000F60HVH9;USAS;"Euronext Paris, Amsterdam";EUR;1;2\n'
    )
    euronext += "".join(
        f'"Pad";IE{i:010d};P{i};"Euronext Paris";EUR;1;2\n' for i in range(501)
    )
    result = sources_model.parse_euronext(euronext.encode("utf-8"))
    got = {(x.file, x.symbol, x.isin, x.mic) for x in result.listings[:2]}
    assert got == {
        ("AMS", "VWCE.AS", "IE00BK5BQT80", "XAMS"),
        ("PAR", "USAS.PA", "IE000F60HVH9", "XPAR"),
    }
    assert all(x.abbreviated and x.kind == "etfs" for x in result.listings)

    xetra = "Market:;XETR\nDate Last Update:;12.10.2026\n"
    xetra += "Product Status;Instrument Status;Instrument;ISIN;Mnemonic;Instrument Type;Currency\n"
    xetra += "Active;Active;VANG.FTSE DEV.EU.UETF EOA;IE00BK5BQX27;VWCG;ETF;EUR\n"
    xetra += "Active;Active;ISHS PHYS.GOLD ETC;IE00B4ND3602;PPFB;ETC;USD\n"
    xetra += "Active;Active;SOME NOTE;DE000A0;XYZ;ETN;EUR\n"
    xetra += "".join(
        f"Active;Active;Share {i};DE{i:010d};S{i};CS;EUR\n" for i in range(3001)
    )
    result = sources_model.parse_xetra(xetra.encode())
    assert [(x.symbol, x.currency) for x in result.listings if x.kind == "etfs"] == [
        ("VWCG.DE", "EUR"),
        ("PPFB.DE", "USD"),
    ]
    shares = [x for x in result.listings if x.kind == "equities"]
    assert len(shares) == 3001 and shares[1].symbol == "S1.DE"
    assert {x.file for x in shares} == {"GER"}
    assert "S1.DE" in result.official["GER"]

    six = "ShortName;ValorSymbol;ISIN;TradingBaseCurrency;ProductLine;PortalSegment\n"
    six += "iSh Core MSCI Wld;SWDA;IE00B4L5Y983;USD;ET;FU\nSome Fund;SFND;CH0000000001;CHF;PF;FU\n"
    six += "".join(f"Pad Zürich {i};P{i};CH{i:010d};CHF;PF;FU\n" for i in range(1001))
    result = sources_model.parse_six(six.encode("latin-1"))
    assert [(x.symbol, x.file, x.mic) for x in result.listings] == [
        ("SWDA.SW", "EBS", "XSWX")
    ]


def test_parse_euronext_equities() -> None:
    """Test that Euronext equities map to the venue's file, growth markets included."""
    csv = '\ufeffName;ISIN;Symbol;Market;Currency;"Open Price";Volume\n'
    csv += '"European Equities"\n"28 Nov 2026"\n'
    csv += '"2CRSI";FR0013341781;AL2SI;"Euronext Growth Paris";EUR;1;2\n'
    csv += '"ABO GROUP";BE0974278104;ABO;"Euronext Brussels, Paris";EUR;1;2\n'
    csv += '"2020 BULKERS";BMG9156K1018;2020;"Oslo Børs";NOK;1;2\n'
    csv += '"CLABO";IT0005252454;CLABO;"Euronext Growth Milan";EUR;1;2\n'
    csv += '"DALATA";IE00BJMZDW83;DHG;"Euronext Dublin";EUR;1;2\n'
    csv += '"ACE DIGITAL";NO0013531616;ACED;"Euronext Expand Oslo";NOK;1;2\n'
    csv += '"APPLE INC";US0378331005;1AAPL;"Euronext Global Equity Market";EUR;1;2\n'
    csv += '"SOME BOND";IT0000000000;XYZ;"EuroTLX";EUR;1;2\n'
    csv += "".join(
        f'"Pad";FR{i:010d};P{i};"Euronext Access Paris";EUR;1;2\n' for i in range(501)
    )
    result = sources_model.parse_euronext_equities(csv.encode("utf-8"))
    got = [(x.file, x.symbol, x.mic) for x in result.listings[:6]]
    assert got == [
        ("PAR", "AL2SI.PA", "XPAR"),
        ("BRU", "ABO.BR", "XBRU"),
        ("OSL", "2020.OL", "XOSL"),
        ("MIL", "CLABO.MI", "XMIL"),
        ("ISE", "DHG.IR", "XDUB"),
        ("OSL", "ACED.OL", "XOSL"),
    ]
    assert len(result.listings) == 507
    assert all(x.kind == "equities" and x.abbreviated for x in result.listings)
    assert "1AAPL.PA" not in result.official["PAR"]


def test_new_ticker_keeps_what_the_old_row_knew(tmp_path: Path) -> None:
    """Test that a ticker change or relisting carries the old row's fields over."""
    root = create_database(tmp_path)
    path = root / "equities" / "TOR.csv"
    tor = pd.read_csv(path, index_col=0, dtype=str, keep_default_na=False)
    tor.loc["OLD.TO", ["sector", "city", "isin", "summary"]] = [
        "Materials",
        "Toronto",
        "CA0000000001",
        "Renamed Holdings mines gold.",
    ]
    tor.loc["GONE.TO"] = tor.loc["ABC.TO"]
    tor.loc["GONE.TO", ["name", "city", "isin", "delisted"]] = [
        "Gone Corp.",
        "Calgary",
        "CA0000000002",
        "True",
    ]
    tor.sort_index().to_csv(path)
    db = database_model.Database(str(root))
    result = sources_model.SourceResult(
        listings=[
            sources_model.Listing(
                "equities", "TOR", "RNH.TO", "Renamed Holdings Inc.", "CAD"
            ),
            sources_model.Listing(
                "equities", "TOR", "BACK.TO", "Back Corp.", "CAD", isin="CA0000000002"
            ),
        ],
        official={"TOR": {"ABC.TO", "RNH.TO", "BACK.TO"}},
    )
    listings_controller.apply_source(
        db, "test", result, db.get_etf_families(), use_openfigi=False
    )
    db.write()
    tor = pd.read_csv(path, index_col=0, dtype=str, keep_default_na=False)
    assert tor.loc["RNH.TO", ["sector", "city"]].tolist() == ["Materials", "Toronto"]
    assert tor.loc["RNH.TO", "isin"] == ""  # not shown to be the same security
    assert tor.loc["RNH.TO", "summary"] == "Renamed Holdings mines gold."
    assert tor.loc["BACK.TO", ["name", "city", "delisted"]].tolist() == [
        "Back Corp.",
        "Calgary",
        "False",
    ]


def test_broken_source_is_rejected() -> None:
    """Test that a broken source is rejected."""
    try:
        sources_model.parse_tsx(b'{"results": []}', b'{"results": []}')
    except ValueError:
        return
    raise AssertionError("an empty directory must not be accepted")


def test_apply_source_adds_dedupes_and_delists(tmp_path: Path) -> None:
    """Test that applying a source adds, deduplicates and delists rows."""
    root = create_database(tmp_path)
    db = database_model.Database(str(root))
    result = sources_model.SourceResult(
        listings=[
            sources_model.Listing(
                "equities", "TOR", "ABC.TO", "Abc Mining Corp.", "CAD"
            ),  # exists
            sources_model.Listing(
                "equities", "TOR", "NEWI.TO", "New Index Name", "CAD"
            ),  # other asset class
            sources_model.Listing(
                "equities", "VAN", "HCO-P.V", "Hansco Capital Corp.", "CAD"
            ),  # format variant
            sources_model.Listing(
                "equities", "TOR", "RNH.TO", "Renamed Holdings Inc.", "CAD"
            ),  # ticker change
            sources_model.Listing(
                "equities", "TOR", "NEW.TO", "Brand New Corp.", "CAD"
            ),
            sources_model.Listing("etfs", "TOR", "ESG-F.TO", "Other ESG ETF", "CAD"),
        ],
        official={
            "TOR": {"ABC.TO", "RNH.TO", "NEW.TO", "ESG-F.TO"},
            "VAN": {"HCO-P.V"},
        },
    )
    summary = listings_controller.apply_source(
        db, "test", result, db.get_etf_families(), use_openfigi=False
    )
    assert {x.symbol for x in summary["added"]} == {"RNH.TO", "NEW.TO", "ESG-F.TO"}
    assert summary["skipped_format"] == ["HCO-P.V (exists as HCO.P.V)"]
    assert summary["delisted"] == [("equities", "TOR", "OLD.TO", "RNH.TO")]
    db.write()

    tor = pd.read_csv(
        root / "equities" / "TOR.csv", index_col=0, dtype=str, keep_default_na=False
    )
    assert list(tor.index) == sorted(tor.index)
    assert tor.loc["OLD.TO", "delisted"] == "True"
    assert tor.loc["NEW.TO", ["exchange", "mic", "market", "delisted"]].tolist() == [
        "TOR",
        "XTSE",
        "Toronto Stock Exchange",
        "False",
    ]
    assert tor.loc["NEW.TO", "sector"] == ""  # unknown stays blank
    van = (root / "equities" / "VAN.csv").read_text()
    assert "HCO-P.V" not in van


def test_delisted_row_is_relisted_with_the_same_isin(tmp_path: Path) -> None:
    """Test that a delisted row is relisted, unless its ticker passed to another share."""
    root = create_database(tmp_path)
    path = root / "equities" / "TOR.csv"
    tor = pd.read_csv(path, index_col=0, dtype=str, keep_default_na=False)
    tor.loc[["ABC.TO", "OLD.TO"], "delisted"] = "True"
    tor.loc["ABC.TO", "isin"] = "CA0000000001"
    tor.loc["OLD.TO", "isin"] = "CA0000000002"
    tor.to_csv(path)
    db = database_model.Database(str(root))
    result = sources_model.SourceResult(
        listings=[
            sources_model.Listing(
                "equities", "TOR", "ABC.TO", "Abc", "CAD", isin="CA0000000001"
            ),
            sources_model.Listing(
                "equities", "TOR", "OLD.TO", "Other", "CAD", isin="CA0000000003"
            ),
        ],
        official={"TOR": {"ABC.TO", "OLD.TO"}},
    )
    summary = listings_controller.apply_source(
        db, "test", result, db.get_etf_families(), use_openfigi=False
    )
    db.write()
    tor = pd.read_csv(path, index_col=0, dtype=str, keep_default_na=False)
    assert summary["relisted"] == ["ABC.TO"]
    assert tor.loc[["ABC.TO", "OLD.TO"], "delisted"].tolist() == ["False", "True"]


def test_too_many_delistings_are_not_applied(tmp_path: Path, monkeypatch) -> None:
    """Test that too many delistings are not applied."""
    root = create_database(tmp_path)
    db = database_model.Database(str(root))
    monkeypatch.setattr(listings_controller, "MAX_DELISTINGS_PER_SOURCE", 0)
    result = sources_model.SourceResult(
        listings=[
            sources_model.Listing(
                "equities", "TOR", "RNH.TO", "Renamed Holdings Inc.", "CAD"
            )
        ],
        official={"TOR": {"RNH.TO"}},
    )
    summary = listings_controller.apply_source(
        db, "test", result, db.get_etf_families(), use_openfigi=False
    )
    assert summary["delisted"] == [] and len(summary["added"]) == 1


def test_untouched_files_are_not_rewritten(tmp_path: Path) -> None:
    """Test that untouched files are not rewritten."""
    root = create_database(tmp_path)
    before = (root / "etfs" / "TOR.csv").read_bytes()
    db = database_model.Database(str(root))
    listings_controller.apply_source(
        db,
        "test",
        sources_model.SourceResult(),
        db.get_etf_families(),
        use_openfigi=False,
    )
    db.write()
    assert (root / "etfs" / "TOR.csv").read_bytes() == before


def test_learn_categories_requires_agreement() -> None:
    """Test that learned categories require agreement."""
    rows = {f"B{i}.T": ("Financials", "Banks", "Banks") for i in range(10)}
    rows |= {
        f"S{i}.T": ("Industrials" if i % 2 else "Consumer Discretionary", "", "")
        for i in range(12)
    }
    frame = pd.DataFrame.from_dict(
        rows, orient="index", columns=["sector", "industry_group", "industry"]
    )
    labels = {s: ("Banks" if s.startswith("B") else "Services") for s in rows}
    mapping = enrichment_model.learn_categories(frame, labels)
    assert mapping == {
        "Banks": {
            "sector": "Financials",
            "industry_group": "Banks",
            "industry": "Banks",
        }
    }


def test_figi_jobs_and_names() -> None:
    """Test that OpenFIGI jobs and names are built correctly."""
    hk = sources_model.Listing(
        "etfs", "HKG", "2801.HK", "ISHARES CHINA", "HKD", isin="HK2801040828"
    )
    assert enrichment_model.create_figi_job(hk) == (
        {"idType": "ID_ISIN", "idValue": "HK2801040828", "exchCode": "HK"},
        "2801",
    )
    assert (
        enrichment_model.create_figi_job(
            sources_model.Listing("equities", "HKG", "0001.HK", "CKH", "HKD")
        )[0]["idValue"]
        == "1"
    )
    assert (
        enrichment_model.create_figi_job(
            sources_model.Listing("equities", "TOR", "AD-UN.TO", "Alaris", "CAD")
        )[0]["idValue"]
        == "AD-U"
    )
    assert (
        enrichment_model.create_figi_job(
            sources_model.Listing("equities", "TOR", "BCE-PA.TO", "BCE", "CAD")
        )
        is None
    )
    assert (
        enrichment_model.create_figi_job(
            sources_model.Listing("etfs", "PCX", "SPY", "SPDR", "USD")
        )
        is None
    )
    assert enrichment_model.create_figi_job(
        sources_model.Listing(
            "equities", "PAR", "AL2SI.PA", "2CRSI", "EUR", isin="FR0013341781"
        )
    ) == ({"idType": "ID_ISIN", "idValue": "FR0013341781", "exchCode": "FP"}, "AL2SI")
    assert (
        enrichment_model.get_openfigi_name({"name": "ISHARES CORE MSCI CHINA -HKD"})
        == "ISHARES CORE MSCI CHINA"
    )
    assert (
        enrichment_model.get_openfigi_name({"name": "CK HUTCHISON HOLDINGS LTD"})
        == "CK HUTCHISON HOLDINGS LTD"
    )
    assert (
        enrichment_model.get_openfigi_name({"name": "KING INTERNATIONAL INVESTMEN"})
        == ""
    )  # truncated


def test_openfigi_enrichment_fills_and_refiles(monkeypatch) -> None:
    """Test that the OpenFIGI enrichment fills fields and refiles rows."""
    listings = [
        sources_model.Listing("equities", "HKG", "0001.HK", "CKH HOLDINGS", "HKD"),
        sources_model.Listing("equities", "HKG", "2800.HK", "TRACKER FUND", "HKD"),
        sources_model.Listing("equities", "JPX", "9999.T", "Unknown Co.", "JPY"),
    ]
    records = [
        {
            "name": "CK HUTCHISON HOLDINGS LTD",
            "securityType": "Common Stock",
            "figi": "F1",
            "compositeFIGI": "C1",
            "shareClassFIGI": "S1",
        },
        {"name": "TRACKER FUND OF HONG KONG", "securityType": "ETP"},
        None,
    ]
    monkeypatch.setattr(
        enrichment_model, "lookup_openfigi", lambda jobs, key: records[: len(jobs)]
    )
    kept, notes = enrichment_model.enrich_with_openfigi(listings, None)
    assert [x.symbol for x in kept] == ["0001.HK", "2800.HK", "9999.T"]
    assert kept[0].name == "CK HUTCHISON HOLDINGS LTD"
    assert (kept[0].figi, kept[0].composite_figi, kept[0].shareclass_figi) == (
        "F1",
        "C1",
        "S1",
    )
    assert kept[1].kind == "etfs" and kept[1].figi == ""  # a fund listed as an equity
    assert kept[2].figi == "" and notes == ["2800.HK filed as ETF (OpenFIGI type ETP)"]


def test_openfigi_warrants_and_rights_are_left_out(monkeypatch) -> None:
    """Test that equities OpenFIGI types as a warrant or right are not added."""
    listings = [
        sources_model.Listing(
            "equities", "EBS", "SFPF1.SW", "SF SUST PROP", "CHF", "CH1628742954"
        ),
        sources_model.Listing(
            "equities", "EBS", "NESN.SW", "NESTLE N", "CHF", "CH0038863350"
        ),
    ]
    records = [
        {"name": "SF SUSTAINABLE PROPERTY-RTS", "securityType": "Right"},
        {"name": "NESTLE SA-REG", "securityType": "Common Stock", "figi": "F1"},
    ]
    monkeypatch.setattr(
        enrichment_model, "lookup_openfigi", lambda jobs, key: records[: len(jobs)]
    )
    kept, notes = enrichment_model.enrich_with_openfigi(listings, None)
    assert [x.symbol for x in kept] == ["NESN.SW"]
    assert notes == ["SFPF1.SW left out (OpenFIGI type Right)"]


def test_parse_six_and_nasdaq_nordic_shares() -> None:
    """Test the SIX share and Nasdaq Nordic parsers."""
    six = "ShortName;ValorSymbol;ISIN;TradingBaseCurrency;ProductLine;PortalSegment\n"
    six += (
        "NESTLE N;NESN;CH0038863350;CHF;BC;EQ\nCALIDA N;CALN;CH0126639464;CHF;DS;EQ\n"
    )
    six += "LINDT N 2.LINIE;LISNE;CH1234567890;CHF;DS;EQ\n"
    six += (
        "GEM CO LTD;GEM;US36868Y1082;USD;FS;EQ\nAPPLE INC;AAPL;US0378331005;CHF;PS;EQ\n"
    )
    six += "".join(f"Pad {i};P{i};CH{i:010d};CHF;DS;EQ\n" for i in range(501))
    result = sources_model.parse_six_equities(six.encode("latin-1"))
    assert [x.symbol for x in result.listings[:3]] == ["NESN.SW", "CALN.SW", "GEM.SW"]
    assert "AAPL.SW" not in result.official["EBS"]
    assert {x.kind for x in result.listings} == {"equities"}

    def page(rows: list[tuple[str, str, str]]) -> bytes:
        shares = [
            {
                "symbol": symbol,
                "fullName": name,
                "isin": isin,
                "currency": "SEK",
                "sector": "Industrials",
                "assetClass": "SHARES",
            }
            for symbol, name, isin in rows
        ]
        shares += [{"symbol": "PAD", "fullName": "Pad", "assetClass": "SHARES"}]
        shares = [{"currency": "SEK", "isin": "", "sector": ""} | x for x in shares]
        shares += [{} for _ in range(25)]
        return json.dumps({"data": {"instrumentListing": {"rows": shares}}}).encode()

    result = sources_model.parse_nasdaq_nordic(
        {
            "STO": {
                "MAIN_MARKET": page([("ERIC B", "Ericsson B", "SE0000108656")]),
                "FIRST_NORTH": page([("FLAT B", "Flat Capital B", "SE0016609846")]),
            }
        }
    )
    eric, flat = result.listings[0], result.listings[2]
    assert (eric.symbol, eric.file, eric.mic, eric.figi_exchange) == (
        "ERIC-B.ST",
        "STO",
        "XSTO",
        "",
    )
    assert (flat.symbol, flat.figi_exchange) == ("FLAT-B.ST", "SF")
    assert result.classifications["STO"]["ERIC-B.ST"] == "Industrials"
    assert enrichment_model.create_figi_job(flat)[0] == {
        "idType": "ID_ISIN",
        "idValue": "SE0016609846",
        "exchCode": "SF",
    }


def test_parse_cse() -> None:
    """Test the CSE parser: listed shares only, symbols in the database's format."""

    def row(symbol, name, status="Active", kind="Equity", url="www.a.com"):
        return {
            "symbol": symbol,
            "security_name": name,
            "status": status,
            "security_type": kind,
            "currency": "CAD",
            "sector": "Mining",
            "company_website_url": url,
        }

    rows = [
        row("URB.A", "Urbana Corporation A NV"),
        row("BTC.PR.A", "Bluesky Digital Assets Corp. Pr A", "Suspended"),
        row("UAV.X", "Global UAV Technologies Ltd.", url="https://uav.ca"),
        row("OLD", "Old Corp.", "Delisted"),
        row("AYR.NT.A.U", "Ayr Wellness Inc.", kind="Debenture"),
        row("UDA", "Caldwell U.S. Dividend Advantage Fund ETF", kind="ETF"),
    ]
    rows += [row(f"P{i}", "Pad Corp.") for i in range(301)]
    result = sources_model.parse_cse(json.dumps({"full_list": rows}).encode())
    symbols = [x.symbol for x in result.listings[:3]]
    assert symbols == ["URB-A.CN", "BTC-PA.CN", "UAV-X.CN"]
    assert result.listings[0].website == "https://www.a.com"
    assert result.listings[2].website == "https://uav.ca"
    assert "OLD.CN" not in result.official["CNQ"]
    assert {"AYR-NT-A-U.CN", "UDA.CN"} <= result.official["CNQ"]
    assert {x.symbol for x in result.listings}.isdisjoint({"AYR-NT-A-U.CN", "UDA.CN"})
    assert result.classifications["CNQ"]["URB-A.CN"] == "Mining"
    plain = sources_model.Listing("equities", "CNQ", "PAU.CN", "Provenance", "CAD")
    assert enrichment_model.create_figi_job(plain)[0]["exchCode"] == "CF"
    assert enrichment_model.create_figi_job(result.listings[0]) is None


def test_xetra_link_is_made_absolute(monkeypatch) -> None:
    """Test that a relative Xetra download link resolves against its page."""
    page = b'<a href="/resource/blob/1/t7-xetr-allTradableInstruments.csv">csv</a>'
    monkeypatch.setattr(sources_model, "fetch", lambda url: page)
    assert sources_model.get_xetra_download_url() == (
        "https://www.cashmarket.deutsche-boerse.com/resource/blob/1/"
        "t7-xetr-allTradableInstruments.csv"
    )


def test_new_line_of_known_share_takes_its_fields(tmp_path: Path) -> None:
    """Test that a new line of a share listed elsewhere (same ISIN) takes its fields."""
    root = create_database(tmp_path)
    path = root / "equities" / "TOR.csv"
    tor = pd.read_csv(path, index_col=0, dtype=str, keep_default_na=False)
    tor.loc["ABC.TO", ["sector", "industry_group", "industry", "city", "isin"]] = [
        "Materials",
        "Materials",
        "Metals & Mining",
        "Toronto",
        "CA0000000009",
    ]
    tor.loc["ABC.TO", "summary"] = "Abc Mining Corp. mines copper."
    tor.to_csv(path)
    db = database_model.Database(str(root))
    result = sources_model.SourceResult(
        listings=[
            sources_model.Listing(
                "equities",
                "VAN",
                "ABCM.V",
                "ABC MNG",
                "CAD",
                isin="CA0000000009",
                sector="Industrials",
                abbreviated=True,
            )
        ],
        official={"VAN": {"ABCM.V", "HCO.P.V"}},
    )
    listings_controller.apply_source(
        db, "test", result, db.get_etf_families(), use_openfigi=False
    )
    db.write()
    van = pd.read_csv(
        root / "equities" / "VAN.csv", index_col=0, dtype=str, keep_default_na=False
    )
    row = van.loc["ABCM.V"]
    assert row["name"] == "Abc Mining Corp."
    assert [row["sector"], row["industry"], row["city"]] == [
        "Materials",
        "Metals & Mining",
        "Toronto",
    ]
    assert row["summary"] == "Abc Mining Corp. mines copper."


def test_etf_family_matches_upper_case_names(tmp_path: Path) -> None:
    """Test that an ETF family matches upper case names."""
    root = create_database(tmp_path)
    rows = "".join(
        f"I{i}.TO,iShares Fund {i} ETF,CAD,,,,BlackRock Asset Management,TOR,XTSE,,False\n"
        for i in range(12)
    )
    with open(root / "etfs" / "TOR.csv", "a") as handle:
        handle.write(rows)
    family = database_model.Database(str(root)).get_etf_families()
    assert family("ISHARES CHINA") == "BlackRock Asset Management"
    assert family("Unknown Issuer ETF") == ""


def test_blocked_or_broken_source_is_skipped_and_others_continue(
    tmp_path: Path, monkeypatch
) -> None:
    """A bot-check page, an HTTP error or a crash mid-source never stops the run."""
    root = create_database(tmp_path)
    block_page = (
        b'<html><head><script src="/_Incapsula_Resource"></script></head></html>'
    )
    crashing = {"on": False}
    real_get_defaults = database_model.Database.get_defaults

    def get_crashing_defaults(self, kind, file):
        if crashing["on"]:
            raise RuntimeError("unexpected data")
        return real_get_defaults(self, kind, file)

    monkeypatch.setattr(database_model.Database, "get_defaults", get_crashing_defaults)

    def load_blocked_source():
        return sources_model.parse_tsx(block_page, block_page)

    def load_http_error_source():
        raise requests.HTTPError("403 Forbidden")

    def load_crashing_source():
        # OLD.TO is delisted as superseded by RNH.TO, then adding RNH.TO crashes.
        crashing["on"] = True
        listing = sources_model.Listing(
            "equities", "TOR", "RNH.TO", "Renamed Holdings Inc.", "CAD"
        )
        return sources_model.SourceResult(
            listings=[listing], official={"TOR": {"RNH.TO"}}
        )

    def load_good_source():
        listing = sources_model.Listing(
            "equities", "TOR", "NEW.TO", "Brand New Corp.", "CAD"
        )
        return sources_model.SourceResult(
            listings=[listing], official={"TOR": {"NEW.TO", "ABC.TO", "OLD.TO"}}
        )

    # TOR.csv is loaded by "good" first, so "crash" exercises the in-memory rollback;
    # "crash_first" (fresh database) exercises dropping a file first loaded by the failed source.
    sources = {
        "good": load_good_source,
        "blocked": load_blocked_source,
        "http": load_http_error_source,
        "crash": load_crashing_source,
    }
    failures = listings_controller.run(str(root), sources=sources, use_openfigi=False)
    assert failures == ["blocked", "http", "crash"]
    second = create_database(tmp_path / "second")
    assert listings_controller.run(
        str(second),
        sources={"crash_first": load_crashing_source},
        use_openfigi=False,
    ) == ["crash_first"]
    crashing["on"] = False
    assert (
        pd.read_csv(second / "equities" / "TOR.csv", index_col=0, dtype=str).loc[
            "OLD.TO", "delisted"
        ]
        == "False"
    )
    tor = pd.read_csv(
        root / "equities" / "TOR.csv", index_col=0, dtype=str, keep_default_na=False
    )
    assert "NEW.TO" in tor.index and "RNH.TO" not in tor.index
    assert (
        tor.loc["OLD.TO", "delisted"] == "False"
    )  # the crashed source was rolled back


def test_renamed_share_supersedes_its_old_ticker(tmp_path: Path) -> None:
    """Test that a share class FIGI links a renamed company without an ISIN."""
    root = create_database(tmp_path)
    path = root / "equities" / "TOR.csv"
    tor = pd.read_csv(path, index_col=0, dtype=str, keep_default_na=False)
    tor["shareclass_figi"] = ["BBG001S00001", "BBG001S00002"]
    tor.loc["OLD.TO", "website"] = "https://renamed.example"
    tor.to_csv(path)
    db = database_model.Database(str(root))
    listing = sources_model.Listing(
        "equities",
        "TOR",
        "FRESH.TO",
        "Fresh Start Inc.",
        "CAD",
        shareclass_figi="BBG001S00002",
    )
    summary = listings_controller.apply_source(
        db,
        "tsx",
        sources_model.SourceResult(
            listings=[listing], official={"TOR": {"FRESH.TO", "ABC.TO"}}
        ),
        family=lambda _: "",
        use_openfigi=False,
    )
    assert summary["delisted"] == [("equities", "TOR", "OLD.TO", "FRESH.TO")]
    row = db.added[db.get_path("equities", "TOR")][0]
    assert row["website"] == "https://renamed.example"


def test_main_never_raises(tmp_path: Path, monkeypatch, capsys) -> None:
    """Test that main reports a failure instead of raising."""
    monkeypatch.setattr(sys, "argv", ["update_listings", "--database", str(tmp_path)])
    listings_controller.main()  # an empty directory is not a database: reported, not raised
    assert "Listings update skipped entirely" in capsys.readouterr().out


def test_factual_summary_states_only_known_fields() -> None:
    """Test that the factual summary states only known fields."""
    row = {
        "name": "Abc Mining Corp.",
        "exchange": "TOR",
        "currency": "CAD",
        "sector": "",
        "country": "",
    }
    assert enrichment_model.create_factual_summary("ABC.TO", row, "equities") == (
        "Abc Mining Corp. is a company listed on the Toronto Stock Exchange under the ticker ABC "
        "and traded in CAD."
    )
    etf = {
        "name": "ISHARES CORE MSCI CHINA",
        "exchange": "HKG",
        "currency": "HKD",
        "family": "BlackRock Asset Management",
        "category_group": "Equities",
        "category": "Emerging Markets",
    }
    text = enrichment_model.create_factual_summary("2801.HK", etf, "etfs")
    assert (
        "exchange-traded fund listed on the Hong Kong Stock Exchange under the ticker 2801"
        in text
    )
    assert (
        "BlackRock Asset Management" in text and "Equities (Emerging Markets)" in text
    )
    assert (
        enrichment_model.create_factual_summary(
            "X.TO", {"name": "", "exchange": "TOR"}, "equities"
        )
        == ""
    )


def test_extract_objective_from_summary_prospectus() -> None:
    """Test that the objective is extracted from a summary prospectus."""
    page = (
        "<html><p>Summary Prospectus</p><h2>Investment Objective</h2><p>The Sequoia Global "
        "Value ETF (the &#8220; Fund &#8221;) seeks to achieve long term capital appreciation .</p>"
        "<h2>Fees and Expenses of the Fund</h2></html>"
    )
    assert enrichment_model.extract_objective(page) == (
        "The Sequoia Global Value ETF (the “Fund”) seeks to achieve long term capital appreciation."
    )
    assert (
        enrichment_model.extract_objective(
            "<p>Investment Objective</p><p>Some unrelated text here.</p>"
        )
        == ""
    )


def test_sec_disabled_without_contact() -> None:
    """Test that SEC lookups are disabled without a contact email."""
    sec = enrichment_model.SecFunds(None)
    assert sec.get_objective("SPY") == "" and sec.get_registrant("SPY") == ""


def test_us_etfs_get_sec_objective_and_registrant_family(tmp_path: Path) -> None:
    """Test that US ETFs get the SEC objective and the registrant family."""
    root = create_database(tmp_path)
    rows = "".join(
        f"T{i},Trust Fund {i} ETF,USD,,,,Acme Funds,PCX,ARCX,,False\n" for i in range(6)
    )
    (root / "etfs" / "PCX.csv").write_text(ETF_HEADER + rows)
    db = database_model.Database(str(root))

    class FakeSec(enrichment_model.SecFunds):
        def __init__(self) -> None:
            self.headers = {"User-Agent": "test"}
            self.funds = {f"T{i}": [111, "S1", "C1", f"T{i}"] for i in range(6)}
            self.funds |= {
                "NEWF": [111, "S2", "C2", "NEWF"],
                "OTHR": [222, "S3", "C3", "OTHR"],
            }

        def get_objective(self, symbol: str) -> str:
            return "The Fund seeks income." if symbol == "NEWF" else ""

    result = sources_model.SourceResult(
        listings=[
            sources_model.Listing("etfs", "PCX", "NEWF", "Brand New ETF", "USD"),
            sources_model.Listing("etfs", "PCX", "OTHR", "Other Issuer ETF", "USD"),
        ],
        official={"PCX": {"NEWF", "OTHR"}},
    )
    listings_controller.apply_source(
        db, "test", result, db.get_etf_families(), use_openfigi=False, sec=FakeSec()
    )
    db.write()
    pcx = pd.read_csv(
        root / "etfs" / "PCX.csv", index_col=0, dtype=str, keep_default_na=False
    )
    assert pcx.loc["NEWF", "summary"] == (
        "The Fund seeks income. Brand New ETF is an exchange-traded fund listed on the NYSE Arca"
        " under the ticker NEWF and traded in USD. The fund is part of the Acme Funds range."
    )  # short objective: the factual sentence follows it
    assert (
        pcx.loc["NEWF", "family"] == "Acme Funds"
    )  # registrant 111: 6/6 existing ETFs agree
    assert pcx.loc["OTHR", "family"] == ""  # unknown registrant: left blank
    assert pcx.loc["OTHR", "summary"].startswith(
        "Other Issuer ETF is an exchange-traded fund listed on the NYSE Arca"
    )


def test_extract_objective_keeps_before_fees_and_skips_website_sentence() -> None:
    """Test that the objective keeps 'before fees' and skips the website sentence."""
    leveraged = (
        "<p>Investment Objective</p><p>The Fund seeks daily investment results, before fees and"
        " expenses, of 200% of the daily performance of SMCI.</p><h2>Fees and Expenses of the"
        " Fund</h2>"
    )
    assert enrichment_model.extract_objective(leveraged) == (
        "The Fund seeks daily investment results, before fees and expenses, of 200% of the daily"
        " performance of SMCI."
    )
    buffer = (
        "<p>Investment Objective</p><p>The Fund&#8217;s website, www.example.com/APRT, provides,"
        " on a daily basis, important Fund information (including Outcome Period dates). The Fund"
        " seeks to match the S&amp;P 500 up to a cap.</p><p>Fees and Expenses</p>"
    )
    assert (
        enrichment_model.extract_objective(buffer)
        == "The Fund seeks to match the S&P 500 up to a cap."
    )


def test_sec_objective_skips_supplements() -> None:
    """Test that the SEC objective skips supplements."""
    pages = {
        "atom": "<filing-href>https://sec/f1-index.htm</filing-href>"
        "<filing-href>https://sec/f2-index.htm</filing-href>",
        "https://sec/f1-index.htm": 'href="/Archives/edgar/data/1/supp.htm"',
        "https://sec/f2-index.htm": 'href="/Archives/edgar/data/1/sp.htm"',
        "https://www.sec.gov/Archives/edgar/data/1/supp.htm": "<p>This supplement does not change"
        " the Fund's investment objective or principal investment strategies.</p>",
        "https://www.sec.gov/Archives/edgar/data/1/sp.htm": "<p>Investment Objective</p><p>The"
        " Fund seeks long-term capital appreciation.</p><p>Fees and Expenses</p>",
    }

    class FakeSec(enrichment_model.SecFunds):
        def __init__(self) -> None:
            self.headers = {"User-Agent": "test"}
            self.funds = {"ABFL": [1, "S1", "C1", "ABFL"]}

        def get(self, url: str) -> str:
            if "browse-edgar" in url:
                assert "count=10&" in url  # EDGAR refuses counts below 10
                return pages["atom"]
            return pages[url]

    assert (
        FakeSec().get_objective("ABFL")
        == "The Fund seeks long-term capital appreciation."
    )


def test_objective_does_not_end_at_an_abbreviation() -> None:
    """Test that a dated sentence naming a U.S. fund is dropped whole, not cut."""
    dated = "The FT Vest U.S. Equity Buffer ETF seeks returns up to a cap until May 15, 2027."
    assert enrichment_model.clean_objective(dated) == ""
    kept = "The FT Vest U.S. Equity Income ETF seeks current income."
    assert enrichment_model.clean_objective(f"{kept} {dated}") == kept


def test_dated_instruments_are_not_added(tmp_path: Path) -> None:
    """Test that warrants, rights and notes with a maturity date are not added."""
    db = database_model.Database(str(create_database(tmp_path)))
    listings = [
        ("GASX-WTA.TO", "Gasx Corp. Warrants (GASX.WT.A)"),
        ("PUL-RT.TO", "Pulse Oil Corp Rights"),
        ("ABCN.TO", "Abc Mining Corp. 6.00% Notes due 2029"),
        ("MOEX.TO", "Moscow Exchange MICEX-RTS"),
        ("NEW.TO", "Brand New Corp."),
    ]
    result = sources_model.SourceResult(
        listings=[
            sources_model.Listing("equities", "TOR", symbol, name, "CAD")
            for symbol, name in listings
        ],
        official={"TOR": {symbol for symbol, _ in listings} | {"ABC.TO", "OLD.TO"}},
    )
    summary = listings_controller.apply_source(
        db, "TSX", result, lambda name: "", use_openfigi=False
    )
    assert [listing.symbol for listing in summary["added"]] == ["MOEX.TO", "NEW.TO"]


def test_parse_krx_and_set_lists() -> None:
    """Test the KRX (KOSPI, KOSDAQ) and SET company lists, without KONEX and funds."""
    head = "<tr><th>회사명</th><th>시장구분</th><th>종목코드</th><th>업종</th><th>지역</th></tr>"
    rows = [
        ("삼성전자", "유가", "005930", "통신 및 방송 장비 제조업", "경기도"),
        ("브릴스", "코스닥", "468670", "특수 목적용 기계 제조업", "인천광역시"),
        ("해외기업", "코스닥", "900100", "지주회사", "케이맨 제도"),
        ("코넥스기업", "코넥스", "123450", "소프트웨어", "서울특별시"),
    ] + [(f"회사{i}", "코스닥", f"{i:06d}", "업종", "서울특별시") for i in range(2000)]
    page = "<table>" + head
    page += "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows
    )
    krx = sources_model.parse_krx((page + "</table>").encode("euc-kr"))
    found = {x.symbol: x for x in krx.listings}
    assert found["005930.KS"].file == "KSC" and found["005930.KS"].abbreviated
    assert found["468670.KQ"].country == "South Korea"
    assert found["900100.KQ"].country == ""  # a Cayman Islands company
    assert "123450.KQ" not in found and "123450.KS" not in found  # KONEX
    assert krx.classifications["KSC"]["005930.KS"] == "통신 및 방송 장비 제조업"

    head = (
        "<tr><td>Symbol</td><td>Company</td><td>Market</td><td>Industry</td>"
        "<td>Sector</td><td>Address</td></tr>"
    )
    rows = [
        ("S&amp;J", "S &amp; J INTERNATIONAL", "SET", "Consumer", "Personal Products"),
        ("ABPIF", "AMATA B.GRIMM POWER PLANT INFRASTRUCTURE FUND", "SET", "x", "x"),
    ] + [(f"C{i}", f"COMPANY {i} PCL", "mai", "x", "x") for i in range(600)]
    page = "<table><tr><td>List of Listed Companies</td></tr>" + head
    page += "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "<td>a</td></tr>" for r in rows
    )
    thai = sources_model.parse_set((page + "</table>").encode())
    symbols = {x.symbol for x in thai.listings}
    assert "S&J.BK" in symbols and "ABPIF.BK" not in symbols
    assert {"S&J.BK", "S&J-R.BK"} <= thai.official["SET"]


def test_names_in_another_script_are_not_added(tmp_path: Path) -> None:
    """Test that a listing whose name is only in another script is not added."""
    db = database_model.Database(str(create_database(tmp_path)))
    result = sources_model.SourceResult(
        listings=[
            sources_model.Listing("equities", "TOR", "KRN.TO", "삼성전자", "CAD"),
            sources_model.Listing("equities", "TOR", "LAT.TO", "Société Latine", "CAD"),
        ]
    )
    summary = listings_controller.apply_source(
        db, "test", result, db.get_etf_families(), use_openfigi=False
    )
    assert [x.symbol for x in summary["added"]] == ["LAT.TO"]
