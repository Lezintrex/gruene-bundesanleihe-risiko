"""Reader for the Bundesbank monthly files "Kurse und Renditen börsennotierter Bundeswertpapiere".

Source: Deutsche Bundesbank (ADR-0010). Each monthly XLSX file has one worksheet per
trading day, named "DD.MM.YYYY", with a title ending with that date, a header, one row per
listed Federal security and footnotes. The Bundesbank changed the layout of the worksheets
with the file for July 2026 (ADR-0010, amendment of 2026-12-01); both layouts are read and
recognised by the position of the header cell "ISIN":

- since July 2026: title in A1, one header row starting in column A, ISIN in one cell;
- until June 2026: title in B1 with a two-digit year, header over three rows with "ISIN" in
  column B, the ISIN split into three cells (A to C), the coupon in column D without a
  header, and the date of the prices in the header of the price column.

Both layouts have a column "Fälligkeit": a date since July 2026, a text "DD.MM.YYYY" before.
Coupon and maturity are returned with the prices, so that the green premium can check the
assignment of green securities to their twins (issue #104). The issue volume is returned
too; it shows known errors in the source (issue #138, ``VALUE_SWAPS``).

Prices are the Bundesbank reference prices fixed around midday. The files are public, but
they are downloaded, not committed (ADR-0010).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from openpyxl import load_workbook

from climate_risk_tracker.data.bundesbank_download import DEFAULT_TIMEOUT, MonthFile, download_month_files

COLUMNS = ("date", "isin", "price", "dirty_price", "yield_pct", "coupon", "maturity", "volume")
# The twin pair of ADR-0010: green Federal bond 0 % 15.08.2030 and its conventional twin.
GREEN_BOND = "DE0001030708"
TWIN_BOND = "DE0001102507"
TWIN_PAIR = (GREEN_BOND, TWIN_BOND)

# Header texts after removing line breaks and footnote marks such as "2)".
_HEADER = {
    "isin": "ISIN",
    "coupon": "Kupon",
    "price": "Kurs",
    "yield_pct": "Rendite in %",
    "dirty_price": "Kurs plus Stückzinsen",
    "maturity": "Fälligkeit",
    "volume": "Emissions- volumen (Mrd. EUR)",
}
_TITLE_DATE = re.compile(r"vom (\d{2}\.\d{2}\.\d{4})\s*$")

# Layout until June 2026: title in B1 with a two-digit year, header spread over three rows
# with "ISIN" in column B, the ISIN split into three cells (A to C: "DE000", the former
# six-digit WKN, check digit), the coupon in column D without a header, and the date of
# the prices in the third header row of the price column.
_OLD_HEADER = {
    "name": "Bezeichnung",
    "price": "Kurs vom",
    "yield_pct": "Rendite in %",
    "dirty_price": "Kurs plus Stückzinsen",
    "maturity": "Fälligkeit",
    "volume": "Emiss.- volumen",
}
_MATURITY_TEXT = re.compile(r"\d{2}\.\d{2}\.\d{4}")  # layout until June 2026: maturity as text
_OLD_TITLE_DATE = re.compile(r"vom (\d{2}\.\d{2}\.\d{2})\s*$")
_OLD_ISIN_COLUMNS = (0, 1, 2)
_OLD_ISIN_WIDTHS = (5, 6, 1)
_OLD_COUPON_COLUMN = 3
_OLD_NAME_COLUMN = 4

_HEADER_SEARCH_ROWS = 5
_SHEET_NAME = re.compile(r"\d{2}\.\d{2}\.\d{4}")
_TITLE_DATE = re.compile(r"vom (\d{2}\.\d{2}\.\d{4})\s*$")
_ISIN = re.compile(r"DE[0-9A-Z]{10}")
_FOOTNOTE_MARK = re.compile(r"\s*\d\)")

# Known errors in the worksheet names (ADR-0010, amendment of 2026-12-01). Key: worksheet
# name and the date that title and price column state instead. The correction is applied
# only if the title states exactly that date (and, in the layout until June 2026, the price
# column too); every other difference between name and title still raises.
SHEET_NAME_CORRECTIONS = {
    ("24.04.2021", "2021-03-24"): "file 2021-03: month mistyped in the worksheet name (24.04.2021 is a Saturday)",
    ("23.01.2023", "2026-01-23"): "file 2026-01: year mistyped in the worksheet name",
}

# Known swapped values (issue #138; ADR-0010, amendment of 2026-12-16). In these worksheets
# issue volume, price, price with accrued interest and yield of two securities are swapped;
# ISIN, coupon, name and maturity are right. Key: date of the worksheet. Value: tuples
# (ISIN a, ISIN b, correct volume of a, correct volume of b) in billion EUR, found by the
# check of all 75 monthly files of 2026-12-16 (volume of a row differs on this day only and
# matches the usual volume of the other security). The values are swapped back only if the
# worksheet shows exactly these two volumes swapped; otherwise the reader raises, because
# the file no longer shows the known error.
VALUE_SWAPS: dict[str, tuple[tuple[str, str, float, float], ...]] = {
    "2026-07-13": (
        ("DE0001030740", "DE0001141869", 10.5, 30.0),  # Bobl/g 2027 and twin
        ("DE0001030708", "DE0001102507", 11.0, 33.5),  # Bund/g 2030 and twin
        ("DE0001030732", "DE0001102564", 9.5, 32.0),  # Bund/g 2031 and twin
        ("DE0001030724", "DE0001102481", 13.5, 45.5),  # Bund/g 2050 and twin
        ("DE0001030757", "DE0001102614", 13.0, 35.0),  # Bund/g 2053 and twin
    ),
}
_SWAPPED_FIELDS = ("price", "dirty_price", "yield_pct", "volume")
_VOLUME_TOLERANCE = 1e-9  # billion EUR

# For a zero-coupon bond the clean price must equal the price with accrued interest (ADR-0010, E1).
ZERO_COUPON_TOLERANCE = 1e-9


class BundesbankFormatError(Exception):
    """The monthly file does not have the expected structure.

    Raised for: a worksheet name that is not a date, a title whose date differs from
    the worksheet name, a missing header row or column, a value of a requested ISIN that
    is not a number, a maturity that is not a date, a zero-coupon bond whose price differs
    from the price with accrued interest, an ISIN that occurs twice on one day, or a listed
    swap of values (``VALUE_SWAPS``) that the worksheet does not show.
    """


def read_month_file(path: str | Path, isins: Iterable[str]) -> pd.DataFrame:
    """Read prices and yields of the given ISINs from one monthly file.

    A requested ISIN that is missing on a day is not an error here: a bond appears only
    from its first listing on. Gaps after the first listing are reported when all months
    are combined (issue #100).

    Args:
        path: Path to the XLSX file.
        isins: ISINs to read, e.g. ``["DE0001030708", "DE0001102507"]``.

    Returns:
        DataFrame with columns ``date``, ``isin``, ``price`` (clean price in percent of
        par), ``dirty_price`` (price plus accrued interest), ``yield_pct`` (yield in
        percent), ``coupon`` (in percent), ``maturity`` (date) and ``volume`` (issue volume
        in billion EUR), sorted by date and ISIN. Known swapped values (``VALUE_SWAPS``)
        are corrected. Empty if no requested ISIN occurs.

    Raises:
        ValueError: If no ISIN is given.
        BundesbankFormatError: If the file does not have the expected structure.
    """
    wanted = _wanted(isins)
    prices, _ = _read_workbook(Path(path), wanted)
    return prices


@dataclass(frozen=True)
class BundesbankPrices:
    """Prices of several ISINs over all months of the address list.

    Attributes:
        prices: Columns as in ``read_month_file``, sorted by date and ISIN.
        trading_days: All days with a worksheet in the files, ascending.
        gaps: Columns ``isin`` and ``date``: trading days between the first and the last
            day of an ISIN on which it is missing. Empty if there are no gaps.
    """

    prices: pd.DataFrame
    trading_days: pd.DatetimeIndex
    gaps: pd.DataFrame

    def summary(self) -> pd.DataFrame:
        """Per ISIN: number of days, first day, last day and number of gaps."""
        grouped = self.prices.groupby("isin")["date"]
        result = pd.DataFrame({"days": grouped.size(), "first": grouped.min(), "last": grouped.max()})
        result["gaps"] = self.gaps.groupby("isin").size().reindex(result.index, fill_value=0)
        return result


def load_prices(
    manifest: Sequence[MonthFile],
    directory: str | Path,
    isins: Iterable[str],
    *,
    session: requests.Session | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> BundesbankPrices:
    """Download the monthly files of the address list and read the given ISINs from all of them.

    Files are downloaded only if missing and always checked against their checksum
    (``download_month_files``). Before its first day an ISIN is simply not yet listed; a
    missing day after that is reported in ``gaps``, not raised, so the caller decides how
    to handle it.

    Args:
        manifest: Entries from ``load_manifest``.
        directory: Local folder for the files, e.g. ``daten/bundesbank``.
        isins: ISINs to read, e.g. ``TWIN_PAIR``.
        session: Optional ``requests.Session`` for the download.
        timeout: Timeout per request in seconds.

    Raises:
        ValueError: If no ISIN is given or a requested ISIN occurs in no file.
        BundesbankFormatError: If a file does not have the expected structure or contains
            a worksheet of another month.
        DownloadError: If a download fails or a file does not match its checksum.
    """
    wanted = _wanted(isins)
    paths = download_month_files(manifest, directory, session=session, timeout=timeout)
    frames = []
    days: list[pd.Timestamp] = []
    for entry, path in zip(manifest, paths, strict=True):
        prices, file_days = _read_workbook(path, wanted)
        foreign = [day.date().isoformat() for day in file_days if day.strftime("%Y-%m") != entry.month]
        if foreign:
            raise BundesbankFormatError(f"{path.name}: worksheets {foreign} do not belong to month {entry.month}")
        frames.append(prices)
        days.extend(file_days)

    prices = pd.concat(frames, ignore_index=True).sort_values(["date", "isin"], ignore_index=True)
    never = sorted(wanted - set(prices["isin"]))
    if never:
        raise ValueError(f"ISIN(s) {never} occur in none of the {len(paths)} monthly files")
    trading_days = pd.DatetimeIndex(sorted(days))
    return BundesbankPrices(prices=prices, trading_days=trading_days, gaps=_gaps(prices, trading_days))


def _wanted(isins: Iterable[str]) -> set[str]:
    wanted = set(isins)
    if not wanted:
        raise ValueError("At least one ISIN is required")
    return wanted


def _read_workbook(path: Path, wanted: set[str]) -> tuple[pd.DataFrame, list[pd.Timestamp]]:
    """Prices of the wanted ISINs and the days of all worksheets in one file."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = []
        days = []
        for sheet in workbook.worksheets:
            day, sheet_rows = _read_sheet(sheet.title, list(sheet.iter_rows(values_only=True)), wanted)
            days.append(day)
            rows.extend(sheet_rows)
    finally:
        workbook.close()

    result = pd.DataFrame(rows, columns=list(COLUMNS))
    result["date"] = pd.to_datetime(result["date"])
    result["maturity"] = pd.to_datetime(result["maturity"])
    duplicates = result[result.duplicated(["date", "isin"], keep=False)]
    if not duplicates.empty:
        pairs = sorted({(d.date().isoformat(), i) for d, i in zip(duplicates["date"], duplicates["isin"], strict=True)})
        raise BundesbankFormatError(f"{path.name}: ISIN occurs more than once on a day: {pairs}")
    return result.sort_values(["date", "isin"], ignore_index=True), days


def _gaps(prices: pd.DataFrame, trading_days: pd.DatetimeIndex) -> pd.DataFrame:
    """Trading days between the first and the last day of each ISIN on which it is missing."""
    rows = []
    for isin, dates in prices.groupby("isin")["date"]:
        span = trading_days[(trading_days >= dates.min()) & (trading_days <= dates.max())]
        rows += [(isin, day) for day in span.difference(pd.DatetimeIndex(dates))]
    return pd.DataFrame(rows, columns=["isin", "date"]).astype({"date": "datetime64[ns]"})


@dataclass(frozen=True)
class _Layout:
    """Where the values are on a worksheet."""

    day: pd.Timestamp
    first_row: int
    isin_columns: tuple[int, ...]
    isin_widths: tuple[int, ...]
    columns: dict[str, int]  # coupon, price, dirty_price, yield_pct, maturity, volume


def _read_sheet(name: str, rows: list[tuple], wanted: set[str]) -> tuple[pd.Timestamp, list[tuple]]:
    """Day of the worksheet and rows (``COLUMNS``) of the wanted ISINs, with known swaps corrected."""
    if not _SHEET_NAME.fullmatch(name):
        raise BundesbankFormatError(f"Worksheet {name!r}: name is not a date DD.MM.YYYY")
    layout = _layout(name, rows, pd.to_datetime(name, format="%d.%m.%Y"))
    day = layout.day
    swaps = [swap for swap in VALUE_SWAPS.get(day.date().isoformat(), ()) if wanted & set(swap[:2])]
    needed = wanted | {isin for swap in swaps for isin in swap[:2]}

    entries: list[tuple[str, dict]] = []
    for row in rows[layout.first_row :]:
        isin = _isin([_cell(row, i) for i in layout.isin_columns], layout.isin_widths)
        if isin is None or isin not in needed:
            continue
        values = {key: _number(row, layout.columns[key], name, isin, key) for key in ("coupon", "price", "dirty_price", "yield_pct", "volume")}
        values["maturity"] = _maturity(row, layout.columns["maturity"], name, isin)
        entries.append((isin, values))
    for swap in swaps:
        _swap_back(name, entries, *swap)

    result = []
    for isin, values in entries:
        if isin not in wanted:
            continue
        if values["coupon"] == 0 and abs(values["price"] - values["dirty_price"]) > ZERO_COUPON_TOLERANCE:
            raise BundesbankFormatError(
                f"Worksheet {name!r}: zero-coupon bond {isin} has price {values['price']} but price with accrued interest {values['dirty_price']}"
            )
        result.append((day, isin, *(values[key] for key in COLUMNS[2:])))
    return day, result


def _swap_back(name: str, entries: list[tuple[str, dict]], first: str, second: str, first_volume: float, second_volume: float) -> None:
    """Swap the values of a listed pair back, after checking that the worksheet shows them swapped."""
    found = {isin: values for isin, values in entries if isin in (first, second)}
    if len(found) != 2:
        missing = sorted({first, second} - set(found))
        raise BundesbankFormatError(f"Worksheet {name!r}: listed swap of {first} and {second}, but {missing} not in the worksheet")
    shown = (found[first]["volume"], found[second]["volume"])
    if abs(shown[0] - second_volume) > _VOLUME_TOLERANCE or abs(shown[1] - first_volume) > _VOLUME_TOLERANCE:
        raise BundesbankFormatError(
            f"Worksheet {name!r}: listed swap of {first} and {second} not confirmed: volumes {shown[0]:g} and {shown[1]:g}, "
            f"expected swapped {second_volume:g} and {first_volume:g}"
        )
    for field in _SWAPPED_FIELDS:
        found[first][field], found[second][field] = found[second][field], found[first][field]


def _layout(name: str, rows: list[tuple], day: pd.Timestamp) -> _Layout:
    """Recognise the layout by the position of the header cell "ISIN" (column A or B)."""
    for position, row in enumerate(rows[:_HEADER_SEARCH_ROWS]):
        if _clean_header(_cell(row, 0)) == _HEADER["isin"]:
            return _new_layout(name, rows, position, day)
        if _clean_header(_cell(row, 1)) == _HEADER["isin"]:
            return _old_layout(name, rows, position, day)
    raise BundesbankFormatError(f"Worksheet {name!r}: no header row starting with 'ISIN' in column A or B in the first {_HEADER_SEARCH_ROWS} rows")


def _new_layout(name: str, rows: list[tuple], position: int, day: pd.Timestamp) -> _Layout:
    day = _title_day(name, _cell(rows[0], 0), _TITLE_DATE, "%d.%m.%Y", day)
    texts = [_clean_header(cell) for cell in rows[position]]
    columns = _find_columns(name, texts, _HEADER)
    return _Layout(day=day, first_row=position + 1, isin_columns=(columns.pop("isin"),), isin_widths=(12,), columns=columns)


def _old_layout(name: str, rows: list[tuple], position: int, day: pd.Timestamp) -> _Layout:
    day = _title_day(name, _cell(rows[0], 1), _OLD_TITLE_DATE, "%d.%m.%y", day)
    if len(rows) < position + 2:
        raise BundesbankFormatError(f"Worksheet {name!r}: header with 'ISIN' in column B must span three rows")
    # Column names are in the first two header rows; the third holds units and the price date.
    header_rows = rows[position - 1 : position + 1]
    width = max(len(row) for row in header_rows)
    texts = [" ".join(t for t in (_clean_header(_cell(row, c)) for row in header_rows if isinstance(_cell(row, c), str)) if t) for c in range(width)]
    columns = _find_columns(name, texts, _OLD_HEADER)
    if columns.pop("name") != _OLD_NAME_COLUMN:
        raise BundesbankFormatError(f"Worksheet {name!r}: column 'Bezeichnung' is not in column E; ISIN and coupon cannot be located")

    price_date = _cell(rows[position + 1], columns["price"])
    if not isinstance(price_date, datetime) or pd.Timestamp(price_date) != day:
        raise BundesbankFormatError(f"Worksheet {name!r}: price column is dated {price_date!r}, not the date of the worksheet")
    columns["coupon"] = _OLD_COUPON_COLUMN
    return _Layout(day=day, first_row=position + 2, isin_columns=_OLD_ISIN_COLUMNS, isin_widths=_OLD_ISIN_WIDTHS, columns=columns)


def _title_day(name: str, title: object, pattern: re.Pattern[str], date_format: str, day: pd.Timestamp) -> pd.Timestamp:
    """Date of the worksheet: the date of its name, or a listed correction confirmed by the title."""
    match = pattern.search(str(title)) if title is not None else None
    title_day = _parse_day(match.group(1), date_format) if match is not None else None
    if title_day is not None:
        if title_day == day:
            return day
        if (name, title_day.date().isoformat()) in SHEET_NAME_CORRECTIONS:
            return title_day
    raise BundesbankFormatError(f"Worksheet {name!r}: title {title!r} does not end with the same date")


def _parse_day(text: str, date_format: str) -> pd.Timestamp | None:
    try:
        return pd.to_datetime(text, format=date_format)
    except ValueError:
        return None


def _find_columns(name: str, texts: list[str], header: dict[str, str]) -> dict[str, int]:
    missing = [text for text in header.values() if text not in texts]
    if missing:
        raise BundesbankFormatError(f"Worksheet {name!r}: header lacks column(s) {missing}, found {texts}")
    return {key: texts.index(text) for key, text in header.items()}


def _isin(cells: list[object], widths: tuple[int, ...]) -> str | None:
    """ISIN from one cell or from parts; a part stored as a number gets its leading zeros back."""
    parts = []
    for cell, width in zip(cells, widths, strict=True):
        if isinstance(cell, str):
            parts.append(cell.strip())
        elif isinstance(cell, int) and not isinstance(cell, bool):
            parts.append(str(cell).zfill(width))
        else:
            return None
    isin = "".join(parts)
    return isin if _ISIN.fullmatch(isin) else None


def _cell(row: tuple, index: int) -> object:
    return row[index] if len(row) > index else None


def _clean_header(cell: object) -> str:
    """Header text without line breaks and without footnote marks such as "2)"."""
    if cell is None:
        return ""
    return _FOOTNOTE_MARK.sub("", " ".join(str(cell).split())).strip()


def _maturity(row: tuple, index: int, name: str, isin: str) -> pd.Timestamp:
    """Maturity as a date: a date cell since July 2026, a text "DD.MM.YYYY" before."""
    value = row[index] if len(row) > index else None
    if isinstance(value, datetime):
        return pd.Timestamp(value).normalize()
    if isinstance(value, str) and _MATURITY_TEXT.fullmatch(value.strip()):
        parsed = _parse_day(value.strip(), "%d.%m.%Y")
        if parsed is not None:
            return parsed
    raise BundesbankFormatError(f"Worksheet {name!r}: maturity of {isin} is not a date: {value!r}")


def _number(row: tuple, index: int, name: str, isin: str, field: str) -> float:
    value = row[index] if len(row) > index else None
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise BundesbankFormatError(f"Worksheet {name!r}: {field} of {isin} is not a number: {value!r}")
    return float(value)
