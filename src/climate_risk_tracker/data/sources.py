"""The public sources of dataset and baseline report, loaded in one place (issue #101, ADR-0010).

Three sources, all ending on the same cut-off date:

- Bundesbank monthly files "Kurse und Renditen börsennotierter Bundeswertpapiere": prices
  of the green Federal bond 2030 and its conventional twin (address list with checksums).
- Bundesbank term structure (BBSIS): 5-year spot rate, the interest-rate reference.
- ECB yield curve (YC): 5-year AAA spot rate, the factor of the regression.

The cut-off date is the last day of the last month in the address list. The monthly files
hold only closed months with a checksum, while the Bundesbank and ECB rates grow daily;
cutting all series at the same day keeps dataset and report reproducible until the next
month is added and gives every series the same end.

``as_of`` is the data state per source (ADR-0008, E4): the cut-off date for the monthly
files, whose content is fixed by the address list and its checksums, and the time of the
request for the two rate series. Later revisions of past values are not detected for
Bundesbank series (snapshots are an open point of ADR-0010).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from climate_risk_tracker.data.bbk_client import BbkError
from climate_risk_tracker.data.bundesbank_download import DownloadError, ManifestError, load_manifest
from climate_risk_tracker.data.bundesbank_kurse import GREEN_BOND, TWIN_BOND, TWIN_PAIR, BundesbankFormatError, load_prices
from climate_risk_tracker.data.ecb_client import EcbError
from climate_risk_tracker.data.series import load_bund_spot_5y, load_yield_5y_aaa

MANIFEST = Path("quellen/bundesbank_kurse.toml")
DIRECTORY = Path("daten/bundesbank")
TIME_ZONE = "Europe/Berlin"

SOURCE_PRICES = "Bundesbank Monatsdateien"
SOURCE_BUND = "Bundesbank Zinsstruktur"
SOURCE_ECB = "EZB Zinsstruktur"

# Errors a caller should report instead of showing a traceback.
SOURCE_ERRORS = (ManifestError, DownloadError, BundesbankFormatError, BbkError, EcbError)


@dataclass(frozen=True)
class Sources:
    """Raw series of all sources up to the cut-off date.

    Attributes:
        green: Prices of the green Federal bond 2030 (DE0001030708) per trading day.
        twin: Prices of the conventional twin (DE0001102507) per trading day.
        bund_yield: Bundesbank 5-year spot rate in percent, annually compounded.
        ecb_yield: ECB 5-year AAA spot rate in percent, continuously compounded.
        cutoff: Last day of the last month in the address list; no series goes beyond it.
        as_of: Data state per source (``SOURCE_PRICES``, ``SOURCE_BUND``, ``SOURCE_ECB``).
        months: First and last month of the address list, e.g. ``("2020-09", "2026-11")``.
        gaps: Trading days on which a bond is missing after its first listing, columns
            ``isin`` and ``date`` (see ``bundesbank_kurse.load_prices``).
    """

    green: pd.Series
    twin: pd.Series
    bund_yield: pd.Series
    ecb_yield: pd.Series
    cutoff: pd.Timestamp
    as_of: Mapping[str, pd.Timestamp]
    months: tuple[str, str]
    gaps: pd.DataFrame


def load_sources(manifest: str | Path = MANIFEST, directory: str | Path = DIRECTORY, *, now: pd.Timestamp | None = None) -> Sources:
    """Load all three sources and cut them at the cut-off date. Needs network.

    Monthly files that are already in ``directory`` are not downloaded again, but always
    checked against their checksum.

    Args:
        manifest: Address list of the monthly files.
        directory: Local folder for the monthly files.
        now: Time of the request, for tests; default is the current time in Europe/Berlin.

    Returns:
        ``Sources``.

    Raises:
        One of ``SOURCE_ERRORS`` if a source cannot be loaded or has an unexpected format.
    """
    entries = load_manifest(manifest)
    cutoff = pd.Period(entries[-1].month, freq="M").end_time.normalize()
    fetched = pd.Timestamp.now(tz=TIME_ZONE).floor("s") if now is None else pd.Timestamp(now)

    prices = load_prices(entries, directory, TWIN_PAIR)
    bund = load_bund_spot_5y().set_index("date")["value"]
    ecb = load_yield_5y_aaa().set_index("date")["value"]

    return Sources(
        green=_price(prices.prices, GREEN_BOND),
        twin=_price(prices.prices, TWIN_BOND),
        bund_yield=bund.loc[:cutoff],
        ecb_yield=ecb.loc[:cutoff],
        cutoff=cutoff,
        as_of={SOURCE_PRICES: cutoff, SOURCE_BUND: fetched, SOURCE_ECB: fetched},
        months=(entries[0].month, entries[-1].month),
        gaps=prices.gaps,
    )


def _price(prices: pd.DataFrame, isin: str) -> pd.Series:
    """Price column of one ISIN as a series indexed by date."""
    return prices[prices["isin"] == isin].set_index("date")["price"].rename(isin)
