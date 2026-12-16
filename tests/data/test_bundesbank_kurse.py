"""Unit tests for climate_risk_tracker.data.bundesbank_kurse.

Every monthly file is built at runtime in pytest's tmp_path, with invented values.
`write_month_file` copies the layout since July 2026 (real file for November 2026,
downloaded 2026-12-01): one worksheet per trading day named "DD.MM.YYYY", a title row
ending with that date, a header row with line breaks and footnote marks, one row per
security, and footnote rows at the end. `write_old_month_file` copies the layout until
June 2026 (real file for September 2020): title in B1 with a two-digit year, header over
three rows with "ISIN" in column B and the price date in the third row, ISIN split into
three cells.
"""

import hashlib
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest
import responses
from openpyxl import Workbook, load_workbook

from climate_risk_tracker.data.bundesbank_download import MonthFile
from climate_risk_tracker.data.bundesbank_kurse import (
    SHEET_NAME_CORRECTIONS,
    TWIN_PAIR,
    VALUE_SWAPS,
    BundesbankFormatError,
    load_prices,
    read_month_file,
)

GREEN = "DE0001030708"
TWIN = "DE0001102507"
OTHER = "DE0001141869"
HEADER = (
    "ISIN",
    "Kupon",
    "Bezeichnung\n1)",
    "Fälligkeit",
    "Rest-\nlaufzeit\nJ/M",
    "Emissions-\nvolumen\n(Mrd. EUR)",
    "Kurs 2)",
    "Rendite\nin %",
    "Kurs plus\nStückzinsen",
)
FOOTNOTES = (("1) Bezeichnung des Wertpapiers.",), ("2) Bundesbank-Referenzpreis.",))


def bond(isin: str, price: float, yield_pct: float, *, coupon: float = 0, dirty: float | None = None, volume: float = 10) -> tuple:
    """One security row in the layout of the real file."""
    return (isin, coupon, "TEST", datetime(2030, 8, 15), "3/9", volume, price, yield_pct, price if dirty is None else dirty)


def write_month_file(path: Path, days: dict[str, list[tuple]], *, titles: dict[str, str] | None = None, header: tuple = HEADER) -> Path:
    """Write a monthly file with one worksheet per day."""
    workbook = Workbook()
    workbook.remove(workbook.active)
    for day, bonds in days.items():
        sheet = workbook.create_sheet(day)
        title = (titles or {}).get(day, f"Kurse/Renditen börsennotierter Bundeswertpapiere vom {day}")
        sheet.append((title,))
        sheet.append(header)
        for row in bonds:
            sheet.append(row)
        sheet.append(())
        for row in FOOTNOTES:
            sheet.append(row)
    workbook.save(path)
    return path


OLD_HEADER = (
    (None, None, None, None, None, None, "Rest-", "Emiss.-", "Kurs 3)", "Rendite", "Kurs plus"),
    (None, "ISIN 1)", None, None, "Bezeichnung 2)  4)", "Fälligkeit", "laufzeit", "volumen", "vom", "in %", "Stückzinsen 5)"),
)
OLD_FOOTNOTES = (("1) Der hier fettgedruckte sechsstellige Teil der ISIN entspricht der bisherigen Wertpapier-Kenn-Nr.",),)


def old_bond(isin: str, price: float, yield_pct: float, *, coupon: float = 0, dirty: float | None = None, volume: float = 10) -> tuple:
    """One security row in the layout until June 2026: ISIN as "DE000", WKN as a number, check digit."""
    return ("DE000", int(isin[5:11]), isin[11], coupon, "TEST", "15.08.2030", "3 / 9", volume, price, yield_pct, price if dirty is None else dirty)


def write_old_month_file(
    path: Path,
    days: dict[str, list[tuple]],
    *,
    titles: dict[str, str] | None = None,
    price_dates: dict[str, object] | None = None,
    header: tuple = OLD_HEADER,
) -> Path:
    """Write a monthly file in the layout until June 2026."""
    workbook = Workbook()
    workbook.remove(workbook.active)
    for day, bonds in days.items():
        sheet = workbook.create_sheet(day)
        short = f"{day[:6]}{day[8:]}"  # 02.09.2020 -> 02.09.20
        sheet.append((None, (titles or {}).get(day, f"Kurse / Renditen börsennotierter Bundeswertpapiere vom {short}")))
        for row in header:
            sheet.append(row)
        price_date = (price_dates or {}).get(day, datetime.strptime(day, "%d.%m.%Y"))
        sheet.append((None, None, None, None, None, None, "J /M", "Mrd EUR", price_date))
        for row in bonds:
            sheet.append(row)
        sheet.append(())
        for row in OLD_FOOTNOTES:
            sheet.append(row)
    workbook.save(path)
    return path


def test_reads_requested_isins_sorted_by_date_and_isin(tmp_path):
    path = write_month_file(
        tmp_path / "2026-11-excel-data.xlsx",
        {
            "03.11.2026": [bond(TWIN, 89.23, 3.064359), bond(GREEN, 89.26, 3.055183)],
            "02.11.2026": [bond(GREEN, 89.28, 3.046823), bond(OTHER, 98.477, 2.956548, coupon=1.3, dirty=98.548), bond(TWIN, 89.25, 3.05599)],
        },
    )

    result = read_month_file(path, [GREEN, TWIN])

    expected = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-11-02", "2026-11-02", "2026-11-03", "2026-11-03"]),
            "isin": [GREEN, TWIN, GREEN, TWIN],
            "price": [89.28, 89.25, 89.26, 89.23],
            "dirty_price": [89.28, 89.25, 89.26, 89.23],
            "yield_pct": [3.046823, 3.05599, 3.055183, 3.064359],
            "coupon": [0.0, 0.0, 0.0, 0.0],
            "maturity": pd.to_datetime(["2030-08-15"] * 4),
            "volume": [10.0, 10.0, 10.0, 10.0],
        }
    )
    pd.testing.assert_frame_equal(result, expected)


def test_skips_footnotes_empty_rows_and_other_isins(tmp_path):
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [bond(OTHER, 98.477, 2.95, coupon=1.3, dirty=98.548), bond(GREEN, 89.28, 3.04)]})

    result = read_month_file(path, [GREEN])

    assert result["isin"].tolist() == [GREEN]


def test_missing_isin_on_a_day_is_not_an_error(tmp_path):
    days = {"01.09.2020": [bond(TWIN, 103.1, -0.45)], "02.09.2020": [bond(TWIN, 103.0, -0.44), bond(GREEN, 103.2, -0.47)]}
    path = write_month_file(tmp_path / "m.xlsx", days)

    result = read_month_file(path, [GREEN, TWIN])

    assert list(zip(result["date"].dt.day, result["isin"], strict=True)) == [(1, TWIN), (2, GREEN), (2, TWIN)]


def test_no_requested_isin_gives_empty_frame_with_columns(tmp_path):
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [bond(OTHER, 98.477, 2.95, coupon=1.3, dirty=98.548)]})

    result = read_month_file(path, [GREEN])

    assert result.empty
    assert list(result.columns) == ["date", "isin", "price", "dirty_price", "yield_pct", "coupon", "maturity", "volume"]


def test_coupon_bond_may_have_accrued_interest(tmp_path):
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [bond(OTHER, 98.477, 2.95, coupon=1.3, dirty=98.548)]})

    result = read_month_file(path, [OTHER])

    assert result.loc[0, "dirty_price"] == pytest.approx(98.548)


def test_requires_at_least_one_isin(tmp_path):
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [bond(GREEN, 89.28, 3.04)]})

    with pytest.raises(ValueError, match="At least one ISIN"):
        read_month_file(path, [])


@pytest.mark.parametrize("name", ["Tabelle1", "2.11.2026", "2026-11-02"])
def test_rejects_sheet_name_that_is_not_a_date(tmp_path, name):
    path = write_month_file(tmp_path / "m.xlsx", {name: [bond(GREEN, 89.28, 3.04)]}, titles={name: f"Kurse vom {name}"})

    with pytest.raises(BundesbankFormatError, match="not a date"):
        read_month_file(path, [GREEN])


@pytest.mark.parametrize(
    "title",
    [
        "Kurse/Renditen börsennotierter Bundeswertpapiere vom 03.11.2026",
        "Kurse/Renditen börsennotierter Bundeswertpapiere",
        None,
    ],
)
def test_rejects_title_with_other_or_no_date(tmp_path, title):
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [bond(GREEN, 89.28, 3.04)]}, titles={"02.11.2026": title})

    with pytest.raises(BundesbankFormatError, match="does not end with the same date"):
        read_month_file(path, [GREEN])


def test_rejects_header_without_required_column(tmp_path):
    header = tuple("Rendite" if h == "Rendite\nin %" else h for h in HEADER)
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [bond(GREEN, 89.28, 3.04)]}, header=header)

    with pytest.raises(BundesbankFormatError, match=r"lacks column\(s\) \['Rendite in %'\]"):
        read_month_file(path, [GREEN])


def test_rejects_sheet_without_header_row(tmp_path):
    header = ("Wertpapier",) + HEADER[1:]
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [bond(GREEN, 89.28, 3.04)]}, header=header)

    with pytest.raises(BundesbankFormatError, match="no header row starting with 'ISIN'"):
        read_month_file(path, [GREEN])


@pytest.mark.parametrize("price", ["89,28", None, True])
def test_rejects_value_that_is_not_a_number(tmp_path, price):
    row = (GREEN, 0, "TEST", datetime(2030, 8, 15), "3/9", 11, price, 3.04, 89.28)
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [row]})

    with pytest.raises(BundesbankFormatError, match=f"price of {GREEN} is not a number"):
        read_month_file(path, [GREEN])


def test_reads_coupon_and_maturity_of_coupon_bond(tmp_path):
    row = (OTHER, 1.3, "OBL 1.3 10/15/27 186", datetime(2027, 10, 15), "0/11", 19, 98.477, 2.956548, 98.548)
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [row]})

    result = read_month_file(path, [OTHER])

    assert result.loc[0, "coupon"] == pytest.approx(1.3)
    assert result.loc[0, "maturity"] == pd.Timestamp("2027-10-15")


@pytest.mark.parametrize("maturity", ["15/08/2030", None, 47710])
def test_rejects_maturity_that_is_not_a_date(tmp_path, maturity):
    row = (GREEN, 0, "TEST", maturity, "3/9", 11, 89.28, 3.04, 89.28)
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [row]})

    with pytest.raises(BundesbankFormatError, match=f"maturity of {GREEN} is not a date"):
        read_month_file(path, [GREEN])


def test_rejects_zero_coupon_bond_with_accrued_interest(tmp_path):
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [bond(GREEN, 89.28, 3.04, dirty=89.30)]})

    with pytest.raises(BundesbankFormatError, match=f"zero-coupon bond {GREEN}"):
        read_month_file(path, [GREEN])


def test_rejects_isin_twice_on_one_day(tmp_path):
    path = write_month_file(tmp_path / "m.xlsx", {"02.11.2026": [bond(GREEN, 89.28, 3.04), bond(GREEN, 89.29, 3.03)]})

    with pytest.raises(BundesbankFormatError, match=r"more than once on a day: \[\('2026-11-02', 'DE0001030708'\)\]"):
        read_month_file(path, [GREEN])


# --- Layout until June 2026 -------------------------------------------------------


def test_reads_old_layout_with_isin_in_three_cells(tmp_path):
    path = write_old_month_file(
        tmp_path / "2020-09-excel-data.xlsx",
        {
            "01.09.2020": [old_bond(OTHER, 102.1, -0.66, coupon=2.25, dirty=104.3), old_bond(TWIN, 103.1, -0.45)],
            "02.09.2020": [old_bond(TWIN, 103.0, -0.44), old_bond(GREEN, 103.2, -0.47)],
        },
    )

    result = read_month_file(path, [GREEN, TWIN])

    expected = pd.DataFrame(
        {
            "date": pd.to_datetime(["2020-09-01", "2020-09-02", "2020-09-02"]),
            "isin": [TWIN, GREEN, TWIN],
            "price": [103.1, 103.2, 103.0],
            "dirty_price": [103.1, 103.2, 103.0],
            "yield_pct": [-0.45, -0.47, -0.44],
            "coupon": [0.0, 0.0, 0.0],
            "maturity": pd.to_datetime(["2030-08-15"] * 3),
            "volume": [10.0, 10.0, 10.0],
        }
    )
    pd.testing.assert_frame_equal(result, expected)


def test_old_layout_restores_leading_zeros_of_wkn_stored_as_number(tmp_path):
    row = ("DE000", 12345, "6", 0, "TEST", "15.08.2030", "3 / 9", 10, 99.0, 0.1, 99.0)
    path = write_old_month_file(tmp_path / "m.xlsx", {"02.09.2020": [row]})

    result = read_month_file(path, ["DE0000123456"])

    assert result["isin"].tolist() == ["DE0000123456"]


@pytest.mark.parametrize("maturity", ["2030-08-15", "15.08.30", None])
def test_old_layout_rejects_maturity_that_is_not_a_date(tmp_path, maturity):
    row = ("DE000", "103070", 8, 0, "TEST", maturity, "3 / 9", 10, 99.0, 0.1, 99.0)
    path = write_old_month_file(tmp_path / "m.xlsx", {"02.09.2020": [row]})

    with pytest.raises(BundesbankFormatError, match=f"maturity of {GREEN} is not a date"):
        read_month_file(path, [GREEN])


def test_old_layout_accepts_wkn_and_check_digit_as_text(tmp_path):
    row = ("DE000", "103070", 8, 0, "TEST", "15.08.2030", "3 / 9", 10, 99.0, 0.1, 99.0)
    path = write_old_month_file(tmp_path / "m.xlsx", {"02.09.2020": [row]})

    result = read_month_file(path, [GREEN])

    assert result["isin"].tolist() == [GREEN]


@pytest.mark.parametrize("title", ["Kurse / Renditen börsennotierter Bundeswertpapiere vom 03.09.20", "vom 02.09.2020", None])
def test_old_layout_rejects_title_with_other_date(tmp_path, title):
    path = write_old_month_file(tmp_path / "m.xlsx", {"02.09.2020": [old_bond(GREEN, 103.2, -0.47)]}, titles={"02.09.2020": title})

    with pytest.raises(BundesbankFormatError, match="does not end with the same date"):
        read_month_file(path, [GREEN])


@pytest.mark.parametrize("price_date", [datetime(2020, 9, 1), "02.09.2020", None])
def test_old_layout_rejects_price_column_with_other_date(tmp_path, price_date):
    path = write_old_month_file(tmp_path / "m.xlsx", {"02.09.2020": [old_bond(GREEN, 103.2, -0.47)]}, price_dates={"02.09.2020": price_date})

    with pytest.raises(BundesbankFormatError, match="price column is dated"):
        read_month_file(path, [GREEN])


def test_old_layout_rejects_header_without_required_column(tmp_path):
    header = (OLD_HEADER[0][:10], OLD_HEADER[1][:10])
    path = write_old_month_file(tmp_path / "m.xlsx", {"02.09.2020": [old_bond(GREEN, 103.2, -0.47)]}, header=header)

    with pytest.raises(BundesbankFormatError, match=r"lacks column\(s\) \['Kurs plus Stückzinsen'\]"):
        read_month_file(path, [GREEN])


def test_old_layout_rejects_shifted_name_column(tmp_path):
    first, second = OLD_HEADER
    header = (first[:3] + (None,) + first[3:], second[:3] + (None,) + second[3:])
    path = write_old_month_file(tmp_path / "m.xlsx", {"02.09.2020": [old_bond(GREEN, 103.2, -0.47)]}, header=header)

    with pytest.raises(BundesbankFormatError, match="'Bezeichnung' is not in column E"):
        read_month_file(path, [GREEN])


def test_old_layout_rejects_sheet_ending_after_header(tmp_path):
    path = tmp_path / "m.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "02.09.2020"
    sheet.append((None, "Kurse / Renditen börsennotierter Bundeswertpapiere vom 02.09.20"))
    for row in OLD_HEADER:
        sheet.append(row)
    workbook.save(path)

    with pytest.raises(BundesbankFormatError, match="must span three rows"):
        read_month_file(path, [GREEN])


def test_old_layout_checks_zero_coupon_bond(tmp_path):
    path = write_old_month_file(tmp_path / "m.xlsx", {"02.09.2020": [old_bond(GREEN, 103.2, -0.47, dirty=103.3)]})

    with pytest.raises(BundesbankFormatError, match=f"zero-coupon bond {GREEN}"):
        read_month_file(path, [GREEN])


# --- Known errors in worksheet names ----------------------------------------------


def test_corrections_list_the_two_known_sheets():
    assert set(SHEET_NAME_CORRECTIONS) == {("24.04.2021", "2021-03-24"), ("23.01.2023", "2026-01-23")}


@pytest.mark.parametrize(("name", "title", "expected"), [("24.04.2021", "24.03.21", "2021-03-24"), ("23.01.2023", "23.01.26", "2026-01-23")])
def test_listed_sheet_name_is_corrected_to_date_of_title_and_price_column(tmp_path, name, title, expected):
    path = write_old_month_file(
        tmp_path / "m.xlsx",
        {name: [old_bond(GREEN, 104.33, -0.45)]},
        titles={name: f"Kurse / Renditen börsennotierter Bundeswertpapiere vom {title}"},
        price_dates={name: datetime.fromisoformat(expected)},
    )

    result = read_month_file(path, [GREEN])

    assert result["date"].tolist() == [pd.Timestamp(expected)]


def test_listed_sheet_name_with_matching_title_is_read_as_named(tmp_path):
    path = write_old_month_file(tmp_path / "m.xlsx", {"23.01.2023": [old_bond(GREEN, 95.0, 2.3)]})

    result = read_month_file(path, [GREEN])

    assert result["date"].tolist() == [pd.Timestamp("2023-01-23")]


def test_listed_sheet_name_with_other_title_date_is_rejected(tmp_path):
    name = "24.04.2021"
    path = write_old_month_file(
        tmp_path / "m.xlsx",
        {name: [old_bond(GREEN, 104.33, -0.45)]},
        titles={name: "Kurse / Renditen börsennotierter Bundeswertpapiere vom 25.03.21"},
        price_dates={name: datetime(2021, 3, 25)},
    )

    with pytest.raises(BundesbankFormatError, match="does not end with the same date"):
        read_month_file(path, [GREEN])


def test_correction_requires_price_column_with_corrected_date(tmp_path):
    name = "24.04.2021"
    title = "Kurse / Renditen börsennotierter Bundeswertpapiere vom 24.03.21"
    path = write_old_month_file(tmp_path / "m.xlsx", {name: [old_bond(GREEN, 104.33, -0.45)]}, titles={name: title})

    with pytest.raises(BundesbankFormatError, match="price column is dated"):
        read_month_file(path, [GREEN])


def test_title_with_impossible_date_is_rejected(tmp_path):
    name = "02.09.2020"
    path = write_old_month_file(tmp_path / "m.xlsx", {name: [old_bond(GREEN, 103.2, -0.47)]}, titles={name: "Kurse vom 31.02.20"})

    with pytest.raises(BundesbankFormatError, match="does not end with the same date"):
        read_month_file(path, [GREEN])


def test_old_layout_ignores_leftover_value_in_a1(tmp_path):
    path = tmp_path / "m.xlsx"
    write_old_month_file(path, {"12.08.2025": [old_bond(GREEN, 89.58, 2.22)]})
    workbook = load_workbook(path)
    workbook["12.08.2025"]["A1"] = 45881
    workbook.save(path)

    result = read_month_file(path, [GREEN])

    assert result["date"].tolist() == [pd.Timestamp("2025-08-12")]


# --- load_prices: all months of the address list ----------------------------------


def manifest_entry(path: Path) -> MonthFile:
    """Manifest entry for a file named YYYY-MM-excel-data.xlsx, with its real checksum."""
    sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    return MonthFile(month=path.name[:7], url=f"https://www.bundesbank.de/resource/blob/1/ab/CD/{path.name}", sha256=sha256)


def month_files(directory: Path, months: dict[str, dict[str, list[tuple]]]) -> list[MonthFile]:
    """Write one monthly file per month into ``directory`` and return matching manifest entries."""
    directory.mkdir(parents=True, exist_ok=True)
    return [manifest_entry(write_month_file(directory / f"{month}-excel-data.xlsx", days)) for month, days in months.items()]


def pair(green: float, twin: float) -> list[tuple]:
    return [bond(GREEN, green, 2.1), bond(TWIN, twin, 2.2)]


def test_twin_pair_is_green_bond_and_conventional_twin():
    assert TWIN_PAIR == (GREEN, TWIN)


def test_load_prices_reads_all_months_without_gaps(tmp_path):
    manifest = month_files(
        tmp_path,
        {
            "2026-10": {"30.10.2026": pair(90.0, 89.0)},
            "2026-11": {"02.11.2026": pair(90.5, 89.5), "03.11.2026": pair(91.0, 90.0)},
        },
    )

    result = load_prices(manifest, tmp_path, TWIN_PAIR)

    assert len(result.prices) == 6
    assert list(result.prices["date"].dt.strftime("%Y-%m-%d").unique()) == ["2026-10-30", "2026-11-02", "2026-11-03"]
    assert list(result.trading_days.strftime("%Y-%m-%d")) == ["2026-10-30", "2026-11-02", "2026-11-03"]
    assert result.gaps.empty
    assert list(result.gaps.columns) == ["isin", "date"]
    summary = result.summary()
    assert summary.loc[GREEN, "days"] == 3
    assert summary.loc[GREEN, "first"] == pd.Timestamp("2026-10-30")
    assert summary.loc[TWIN, "last"] == pd.Timestamp("2026-11-03")
    assert list(summary["gaps"]) == [0, 0]


def test_load_prices_days_before_first_listing_are_no_gaps(tmp_path):
    manifest = month_files(
        tmp_path,
        {
            "2020-08": {"31.08.2020": [bond(TWIN, 100.0, -0.4)]},
            "2020-09": {"02.09.2020": pair(102.0, 101.9)},
        },
    )

    result = load_prices(manifest, tmp_path, TWIN_PAIR)

    assert result.gaps.empty
    assert result.summary().loc[GREEN, "first"] == pd.Timestamp("2020-09-02")


def test_load_prices_reports_missing_day_after_first_listing(tmp_path):
    manifest = month_files(
        tmp_path,
        {"2026-11": {"02.11.2026": pair(90.0, 89.0), "03.11.2026": [bond(GREEN, 90.5, 2.1)], "04.11.2026": pair(91.0, 90.0)}},
    )

    result = load_prices(manifest, tmp_path, TWIN_PAIR)

    assert result.gaps.to_dict("records") == [{"isin": TWIN, "date": pd.Timestamp("2026-11-03")}]
    assert len(result.prices) == 5
    assert result.summary().loc[TWIN, "gaps"] == 1


def test_load_prices_shows_disappearance_in_last_day_not_in_gaps(tmp_path):
    manifest = month_files(tmp_path, {"2026-11": {"02.11.2026": pair(90.0, 89.0), "03.11.2026": [bond(GREEN, 90.5, 2.1)]}})

    result = load_prices(manifest, tmp_path, TWIN_PAIR)

    assert result.gaps.empty
    assert result.summary().loc[TWIN, "last"] == pd.Timestamp("2026-11-02")


def test_load_prices_rejects_isin_found_in_no_file(tmp_path):
    manifest = month_files(tmp_path, {"2026-11": {"02.11.2026": [bond(GREEN, 90.0, 2.1)]}})

    with pytest.raises(ValueError, match=r"\['DE0001102507'\] occur in none of the 1 monthly files"):
        load_prices(manifest, tmp_path, TWIN_PAIR)


def test_load_prices_rejects_worksheet_of_other_month(tmp_path):
    manifest = month_files(tmp_path, {"2026-11": {"30.10.2026": pair(90.0, 89.0), "02.11.2026": pair(90.5, 89.5)}})

    with pytest.raises(BundesbankFormatError, match=r"2026-11-excel-data.xlsx: worksheets \['2026-10-30'\] do not belong to month 2026-11"):
        load_prices(manifest, tmp_path, TWIN_PAIR)


def test_load_prices_requires_at_least_one_isin(tmp_path):
    with pytest.raises(ValueError, match="At least one ISIN"):
        load_prices([], tmp_path, [])


@responses.activate
def test_load_prices_downloads_missing_files(tmp_path):
    source = tmp_path / "quelle"
    manifest = month_files(source, {"2026-11": {"02.11.2026": pair(90.0, 89.0)}})
    responses.get(manifest[0].url, body=(source / manifest[0].filename).read_bytes())
    target = tmp_path / "daten"

    result = load_prices(manifest, target, TWIN_PAIR)

    assert (target / "2026-11-excel-data.xlsx").exists()
    assert len(result.prices) == 2


def test_load_prices_reads_across_the_change_of_layout(tmp_path):
    june = write_old_month_file(tmp_path / "2026-06-excel-data.xlsx", {"30.06.2026": [old_bond(GREEN, 90.0, 2.1), old_bond(TWIN, 89.0, 2.2)]})
    july = write_month_file(tmp_path / "2026-07-excel-data.xlsx", {"01.07.2026": pair(90.1, 89.1)})

    result = load_prices([manifest_entry(june), manifest_entry(july)], tmp_path, TWIN_PAIR)

    assert len(result.prices) == 4
    assert result.gaps.empty
    assert list(result.summary()["days"]) == [2, 2]
    assert result.prices["maturity"].unique().tolist() == [pd.Timestamp("2030-08-15")]


# --- known swapped values (issue #138) ------------------------------------------------------

SWAP_DAY = "13.07.2026"


def swapped_sheet() -> list[tuple]:
    """Sheet 13.07.2026 as published: values of the pair 2030 swapped (real values of the file)."""
    return [bond(GREEN, 89.65, 2.710724, volume=33.5), bond(TWIN, 89.67, 2.705115, volume=11)]


def test_known_swaps_are_the_five_pairs_found_on_13_07_2026():
    # Check of all 75 monthly files of 2026-12-16 (issue #138): volume differs on this day only.
    assert list(VALUE_SWAPS) == ["2026-07-13"]
    assert [swap[:2] for swap in VALUE_SWAPS["2026-07-13"]] == [
        ("DE0001030740", "DE0001141869"),
        ("DE0001030708", "DE0001102507"),
        ("DE0001030732", "DE0001102564"),
        ("DE0001030724", "DE0001102481"),
        ("DE0001030757", "DE0001102614"),
    ]


def test_listed_swap_is_corrected(tmp_path):
    path = write_month_file(tmp_path / "2026-07-excel-data.xlsx", {SWAP_DAY: swapped_sheet()})

    result = read_month_file(path, [GREEN, TWIN]).set_index("isin")

    assert result.loc[GREEN, ["price", "dirty_price", "yield_pct", "volume"]].tolist() == [89.67, 89.67, 2.705115, 11.0]
    assert result.loc[TWIN, ["price", "dirty_price", "yield_pct", "volume"]].tolist() == [89.65, 89.65, 2.710724, 33.5]
    assert result.loc[GREEN, "maturity"] == pd.Timestamp("2030-08-15")


def test_listed_swap_is_corrected_when_only_one_security_is_requested(tmp_path):
    path = write_month_file(tmp_path / "2026-07-excel-data.xlsx", {SWAP_DAY: swapped_sheet()})

    result = read_month_file(path, [GREEN])

    assert result["isin"].tolist() == [GREEN]
    assert result.loc[0, ["price", "yield_pct", "volume"]].tolist() == [89.67, 2.705115, 11.0]


def test_listed_swap_that_the_worksheet_does_not_show_raises(tmp_path):
    # The file shows the right volumes: the known error is no longer there.
    sheet = [bond(GREEN, 89.67, 2.705115, volume=11), bond(TWIN, 89.65, 2.710724, volume=33.5)]
    path = write_month_file(tmp_path / "2026-07-excel-data.xlsx", {SWAP_DAY: sheet})

    with pytest.raises(BundesbankFormatError, match=f"listed swap of {GREEN} and {TWIN} not confirmed: volumes 11 and 33.5"):
        read_month_file(path, [GREEN, TWIN])


def test_listed_swap_with_a_missing_partner_raises(tmp_path):
    path = write_month_file(tmp_path / "2026-07-excel-data.xlsx", {SWAP_DAY: [bond(GREEN, 89.65, 2.710724, volume=33.5)]})

    with pytest.raises(BundesbankFormatError, match=rf"but \['{TWIN}'\] not in the worksheet"):
        read_month_file(path, [GREEN])


def test_unlisted_worksheet_and_unrequested_pairs_stay_unchanged(tmp_path):
    # Same swapped volumes on 14.07.2026 are not listed and stay as published; on 13.07.2026
    # a security outside the listed pairs is read as it is.
    unlisted = "DE000BU22015"
    days = {SWAP_DAY: [*swapped_sheet(), bond(unlisted, 98.4, 2.9, coupon=1.3, dirty=98.5)], "14.07.2026": swapped_sheet()}
    path = write_month_file(tmp_path / "2026-07-excel-data.xlsx", days)

    result = read_month_file(path, [GREEN, unlisted])

    on_14 = result[(result["date"] == pd.Timestamp("2026-07-14")) & (result["isin"] == GREEN)]
    assert on_14[["price", "volume"]].iloc[0].tolist() == [89.65, 33.5]
    other = result[result["isin"] == unlisted]
    assert other[["price", "yield_pct", "volume"]].iloc[0].tolist() == [98.4, 2.9, 10.0]


def test_swap_correction_works_in_the_layout_until_june_2026(tmp_path, monkeypatch):
    monkeypatch.setitem(VALUE_SWAPS, "2020-09-02", ((GREEN, TWIN, 11.0, 33.5),))
    sheet = [old_bond(GREEN, 103.0, -0.44, volume=33.5), old_bond(TWIN, 103.2, -0.47, volume=11)]
    path = write_old_month_file(tmp_path / "2020-09-excel-data.xlsx", {"02.09.2020": sheet})

    result = read_month_file(path, [GREEN, TWIN]).set_index("isin")

    assert result.loc[GREEN, ["price", "yield_pct", "volume"]].tolist() == [103.2, -0.47, 11.0]
    assert result.loc[TWIN, ["price", "yield_pct", "volume"]].tolist() == [103.0, -0.44, 33.5]


def test_reads_issue_volume_in_both_layouts(tmp_path):
    new = write_month_file(tmp_path / "2026-11-excel-data.xlsx", {"02.11.2026": [bond(GREEN, 89.28, 3.04, volume=11)]})
    old = write_old_month_file(tmp_path / "2020-09-excel-data.xlsx", {"02.09.2020": [old_bond(GREEN, 103.2, -0.47, volume=6.5)]})

    assert read_month_file(new, [GREEN])["volume"].tolist() == [11.0]
    assert read_month_file(old, [GREEN])["volume"].tolist() == [6.5]
