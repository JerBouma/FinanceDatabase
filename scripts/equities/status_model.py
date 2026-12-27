"""Status Model"""

__docformat__ = "google"

import io
import re

import pandas as pd

from scripts.listings.helpers import check_non_share

# US exchange files the Nasdaq Trader directory covers (not OTC).
US_FILES = ["NYQ", "NMS", "NGM", "NCM", "ASE"]
# US exchange files of ETFs the directory covers (NYSE Arca and Cboe BZX too).
US_ETF_FILES = ["NYQ", "NMS", "NGM", "NCM", "ASE", "PCX", "BTS"]
# OTC exchange files; a company there can move up to one of the exchanges above.
OTC_FILES = ["PNK", "OQB", "OQX", "OEM"]
# Exchange file per code of the directory: Nasdaq market categories, then exchanges.
DIRECTORY_FILES = {
    "Q": "NMS",
    "G": "NGM",
    "S": "NCM",
    "N": "NYQ",
    "A": "ASE",
    "P": "PCX",
    "Z": "BTS",
}
NASDAQ_FILES = ["NMS", "NGM", "NCM"]
# At most this share of the live US rows is delisted in one run; more means a bad feed.
MAX_DELISTED_SHARE = 0.03
# A directory shorter than this is incomplete.
MINIMUM_DIRECTORY = 8000
# An exchange is a home market when at least this share of its listings is one country.
HOME_VENUE_SHARE = 0.5
# A live line on an exchange with at least this share of local companies keeps its share alive.
LOCAL_VENUE_SHARE = 0.75
# German exchanges share one ticker per security; Xetra and Frankfurt are the reference.
GERMAN_REFERENCE = ["GER", "FRA"]
GERMAN_REGIONAL = ["BER", "DUS", "MUN", "HAM", "HAN", "STU"]


def convert_symbol(symbol: str) -> str:
    """
    One key for every spelling of a US symbol: BRK.B and BRK-B, ABR$D, ABR^D and
    ABR-PD, X.U and X-UN, X.WS and X-WT. The separator stays, so the preferred BAC$K
    is not the ticker BACK.

    Args:
        symbol (str): The symbol in directory or database style.

    Returns:
        str: The key.
    """
    key = re.sub(r"[.\-^$](?:P(?=[A-Z]?$))?", "|", symbol.upper())
    key = re.sub(r"\|UN$", "|U", key)
    return re.sub(r"\|W[ST]$", "|W", key)


def read_directory(nasdaq: bytes, other: bytes) -> dict[str, str]:
    """
    The listed US securities of the Nasdaq Trader directory, without test issues.

    Args:
        nasdaq (bytes): nasdaqlisted.txt.
        other (bytes): otherlisted.txt.

    Returns:
        dict[str, str]: Symbol key -> security name.
    """
    listed = {}
    for raw, column in ((other, "ACT Symbol"), (nasdaq, "Symbol")):
        frame = pd.read_csv(io.BytesIO(raw), sep="|", dtype=str, keep_default_na=False)
        frame = frame[(frame.get("Test Issue", "N") == "N") & (frame[column] != "")]
        for symbol, name in zip(frame[column], frame["Security Name"], strict=True):
            listed[convert_symbol(symbol)] = name
    return listed


def read_exchanges(nasdaq: bytes, other: bytes) -> dict[str, str]:
    """
    The exchange file of the securities in the Nasdaq Trader directory, for the
    exchanges the database has a file of.

    Args:
        nasdaq (bytes): nasdaqlisted.txt.
        other (bytes): otherlisted.txt.

    Returns:
        dict[str, str]: Symbol key -> exchange file.
    """
    exchanges = {}
    for raw, column, code in (
        (other, "ACT Symbol", "Exchange"),
        (nasdaq, "Symbol", "Market Category"),
    ):
        frame = pd.read_csv(io.BytesIO(raw), sep="|", dtype=str, keep_default_na=False)
        for symbol, value in zip(frame[column], frame[code], strict=True):
            if value in DIRECTORY_FILES:
                exchanges[convert_symbol(symbol)] = DIRECTORY_FILES[value]
    return exchanges


def get_name_start(name: str) -> str:
    """
    The first two words of a name in lower case without punctuation or 'the'
    ('The Brink's Company' -> 'brinks company').

    Args:
        name (str): The name.

    Returns:
        str: The words, empty for an empty name.
    """
    words = re.sub(r"[^a-z0-9 ]", "", name.lower()).split()
    return " ".join([word for word in words if word != "the"][:2])


def get_name_numbers(name: str) -> list[str]:
    """
    The numbers in a name ('Haymaker Acquisition Corp. III' -> ['III']), which tell
    the companies of one sponsor apart.

    Args:
        name (str): The name.

    Returns:
        list[str]: The Roman numerals and single digits.
    """
    return re.findall(r"(?<=\s)(?:[IVX]+|[1-9])(?=[\s,]|$)", name)


def get_status_changes(
    frame: pd.DataFrame, listed: dict[str, str], shares: bool = True
) -> tuple[list[str], list[str]]:
    """
    The rows of a US exchange file the directory no longer lists, and the delisted
    rows it lists again under the same name.

    Args:
        frame (pd.DataFrame): The exchange file.
        listed (dict[str, str]): See read_directory.
        shares (bool): Equities, which are never relisted as a non-share.

    Returns:
        tuple[list[str], list[str]]: The symbols to delist and to relist.
    """
    keys = frame.index.map(convert_symbol)
    in_directory = keys.isin(list(listed))
    live = frame["delisted"] != "True"
    delist = list(frame.index[live & ~in_directory])
    relist = [
        symbol
        for symbol, key in zip(
            frame.index[~live & in_directory], keys[~live & in_directory], strict=True
        )
        if get_name_start(frame.loc[symbol, "name"]) == get_name_start(listed[key])
        and not (shares and check_non_share(listed[key]))
    ]
    return delist, relist


def get_exchange_moves(
    frame: pd.DataFrame, file: str, listed: dict[str, str], exchanges: dict[str, str]
) -> dict[str, str]:
    """
    The live rows of a US exchange or OTC file that the directory lists on another
    exchange under the same name. Moves between the Nasdaq market tiers don't count.

    Args:
        frame (pd.DataFrame): The exchange file.
        file (str): Its name, such as "PNK".
        listed (dict[str, str]): See read_directory.
        exchanges (dict[str, str]): See read_exchanges.

    Returns:
        dict[str, str]: Symbol -> new exchange file.
    """
    moves = {}
    for symbol, name, delisted in zip(
        frame.index, frame["name"], frame["delisted"], strict=True
    ):
        key = convert_symbol(symbol)
        target = exchanges.get(key, file)
        same_market = target == file or {target, file} <= set(NASDAQ_FILES)
        if (
            not same_market
            and delisted != "True"
            and get_name_start(name) == get_name_start(listed.get(key, ""))
            and get_name_numbers(name) == get_name_numbers(listed.get(key, ""))
        ):
            moves[symbol] = target
    return moves


def find_stale_lines(equities: pd.DataFrame) -> list[str]:
    """
    The live lines of a share whose listings in its home market are all delisted and
    that no other exchange of mostly local companies still lists.

    Args:
        equities (pd.DataFrame): Every equities file with exchange, country, isin and
            delisted.

    Returns:
        list[str]: The symbols to delist.
    """
    known = equities[equities["country"] != ""]
    shares = known.groupby("exchange")["country"].value_counts(normalize=True)
    venues = shares[shares >= HOME_VENUE_SHARE].reset_index()
    home_country = dict(zip(venues["exchange"], venues["country"], strict=True))
    with_isin = equities[equities["isin"].str.len() == 12]
    home = with_isin["exchange"].map(home_country) == with_isin["country"]
    dead = with_isin["delisted"] == "True"
    local = with_isin["exchange"].isin(
        venues.loc[venues["proportion"] >= LOCAL_VENUE_SHARE, "exchange"]
    )
    status = (
        pd.DataFrame(
            {
                "isin": with_isin["isin"],
                "dead_home": home & dead,
                "live_home": (home | local) & ~dead,
            }
        )
        .groupby("isin")[["dead_home", "live_home"]]
        .any()
    )
    stale = status.index[status["dead_home"] & ~status["live_home"]]
    # US exchange lines follow the Nasdaq Trader directory instead.
    directory = with_isin["exchange"].isin(US_FILES)
    return list(with_isin.index[with_isin["isin"].isin(stale) & ~dead & ~directory])


def find_stale_german_lines(equities: pd.DataFrame) -> list[str]:
    """
    The live regional German lines whose ticker is delisted on Xetra and Frankfurt.

    Args:
        equities (pd.DataFrame): Every equities file with exchange and delisted.

    Returns:
        list[str]: The symbols to delist.
    """
    base = equities.index.str.split(".").str[0]
    reference = equities["exchange"].isin(GERMAN_REFERENCE)
    dead = (equities["delisted"] == "True")[reference].groupby(base[reference]).all()
    regional = equities["exchange"].isin(GERMAN_REGIONAL) & (
        equities["delisted"] != "True"
    )
    return list(equities.index[regional & base.map(dead).fillna(False).astype(bool)])
