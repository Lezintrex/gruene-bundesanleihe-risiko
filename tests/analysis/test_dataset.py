"""Unit tests for climate_risk_tracker.analysis.dataset. Values are calculated by hand."""

import json
import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.dataset import (
    BUND,
    DAILY_FILES,
    GREEN,
    REGRESSION_FILE,
    STATE_FILE,
    TWIN,
    YIELD,
    build_datasets,
    daily_returns,
    read_daily_returns,
    read_regression_dataset,
    regression_dataset,
    summary,
    write_datasets,
)
from climate_risk_tracker.data.bundesbank_kurse import GREEN_BOND, TWIN_BOND
from climate_risk_tracker.data.sources import SOURCE_BUND, SOURCE_ECB, SOURCE_PRICES, Sources

AS_OF = "2030-01-01"


def series(values: dict[str, float]) -> pd.Series:
    return pd.Series(values, dtype="float64").rename(index=pd.Timestamp)


# Green bond month ends 100 -> 110 -> 121 (two returns of ln 1.1); yield 2.50 -> 2.75 -> 2.40 %.
GREEN_DAILY = series({"2024-01-31": 100, "2024-02-29": 110, "2024-03-28": 121})
YIELD_DAILY = series({"2024-01-31": 2.50, "2024-02-29": 2.75, "2024-03-28": 2.40})
# Twin 100 -> 99 (ln 0.99); Bund reference 0 % -> 0 % -> 1 %: returns 0 and -5 * ln(1.01).
TWIN_DAILY = series({"2024-01-02": 100, "2024-01-03": 99})
BUND_DAILY = series({"2024-01-02": 0.0, "2024-01-03": 0.0, "2024-01-04": 1.0})


# --- regression_dataset --------------------------------------------------------------


def test_regression_dataset_pairs_returns_and_changes_by_month():
    result = regression_dataset(GREEN_DAILY, YIELD_DAILY, as_of_green=AS_OF, as_of_yield=AS_OF)
    assert list(result.data.index) == [pd.Timestamp("2024-02-29"), pd.Timestamp("2024-03-31")]
    assert result.data.index.name == "month_end"
    assert result.data["green_log_return"].to_numpy() == pytest.approx([math.log(1.1), math.log(1.1)])
    assert result.data["yield_change_pp"].to_numpy() == pytest.approx([0.25, -0.35])


def test_regression_dataset_has_no_missing_values():
    # February has no bond price: no return for February and March, so April is the only
    # month with both a bond return and a yield change.
    green = series({"2024-01-31": 100, "2024-03-28": 121, "2024-04-30": 133.1})
    zins = series({"2024-01-31": 2.5, "2024-02-29": 2.6, "2024-03-28": 2.7, "2024-04-30": 2.8})
    result = regression_dataset(green, zins, as_of_green=AS_OF, as_of_yield=AS_OF)
    assert list(result.data.index) == [pd.Timestamp("2024-04-30")]
    assert result.data.notna().all().all()
    assert list(result.common.gaps) == []  # common span is April only


def test_each_source_uses_its_own_data_state():
    # Yield requested on 15.03.: March is not complete for the yield, but it is for the bond.
    result = regression_dataset(GREEN_DAILY, YIELD_DAILY, as_of_green=AS_OF, as_of_yield="2024-03-15")
    assert list(result.data.index) == [pd.Timestamp("2024-02-29")]
    assert result.common.end_limited_by == (YIELD,)


def test_data_state_with_time_zone_is_accepted_and_kept():
    fetched = pd.Timestamp("2024-04-02 10:15", tz="Europe/Berlin")
    result = regression_dataset(GREEN_DAILY, YIELD_DAILY, as_of_green="2024-04-01", as_of_yield=fetched)
    assert result.as_of == {GREEN: pd.Timestamp("2024-04-01"), YIELD: fetched}
    assert len(result.data) == 2


def test_regression_dataset_reports_limiting_series():
    # The bond starts a month later than the yield.
    result = regression_dataset(GREEN_DAILY.iloc[1:], YIELD_DAILY, as_of_green=AS_OF, as_of_yield=AS_OF)
    assert result.common.start_limited_by == (GREEN,)
    assert list(result.data.index) == [pd.Timestamp("2024-03-31")]


# --- daily_returns -------------------------------------------------------------------


def test_daily_returns_of_the_bonds_are_log_returns_of_the_price():
    result = daily_returns(GREEN_DAILY, TWIN_DAILY, BUND_DAILY, as_of_prices=AS_OF, as_of_bund=AS_OF)
    assert result.returns[GREEN].to_numpy() == pytest.approx([math.log(1.1), math.log(1.1)])
    assert result.returns[TWIN].to_numpy() == pytest.approx([math.log(0.99)])
    assert result.returns[GREEN].name == GREEN
    assert result.returns[TWIN].name == TWIN


def test_daily_returns_of_the_reference_are_zero_coupon_returns_with_five_years():
    result = daily_returns(GREEN_DAILY, TWIN_DAILY, BUND_DAILY, as_of_prices=AS_OF, as_of_bund=AS_OF)
    assert result.returns[BUND].to_numpy() == pytest.approx([0.0, -5 * math.log(1.01)])
    assert list(result.returns[BUND].index) == [pd.Timestamp("2024-01-03"), pd.Timestamp("2024-01-04")]
    assert result.returns[BUND].name == BUND


def test_each_daily_series_keeps_its_own_calendar():
    result = daily_returns(GREEN_DAILY, TWIN_DAILY, BUND_DAILY, as_of_prices=AS_OF, as_of_bund=AS_OF)
    assert {name: len(r) for name, r in result.returns.items()} == {GREEN: 2, TWIN: 1, BUND: 2}


def test_daily_returns_sort_by_date():
    result = daily_returns(GREEN_DAILY.iloc[::-1], TWIN_DAILY, BUND_DAILY.iloc[::-1], as_of_prices=AS_OF, as_of_bund=AS_OF)
    assert result.returns[GREEN].index.is_monotonic_increasing
    assert result.returns[BUND].to_numpy() == pytest.approx([0.0, -5 * math.log(1.01)])


def test_daily_returns_keep_data_states():
    result = daily_returns(GREEN_DAILY, TWIN_DAILY, BUND_DAILY, as_of_prices="2024-04-01", as_of_bund="2024-04-02 10:00")
    assert result.as_of == {
        GREEN: pd.Timestamp("2024-04-01"),
        TWIN: pd.Timestamp("2024-04-01"),
        BUND: pd.Timestamp("2024-04-02 10:00"),
    }


# --- build_datasets ------------------------------------------------------------------


def test_build_datasets_uses_the_data_state_of_each_source():
    fetched = pd.Timestamp("2024-04-02 10:15", tz="Europe/Berlin")
    sources = Sources(
        green=GREEN_DAILY,
        twin=TWIN_DAILY,
        bund_yield=BUND_DAILY,
        ecb_yield=YIELD_DAILY,
        cutoff=pd.Timestamp("2024-03-31"),
        as_of={SOURCE_PRICES: pd.Timestamp("2024-03-31"), SOURCE_BUND: fetched, SOURCE_ECB: fetched},
        months=("2024-01", "2024-03"),
        gaps=pd.DataFrame({"isin": [], "date": pd.to_datetime([])}),
    )
    regression, daily = build_datasets(sources)
    assert regression.as_of == {GREEN: pd.Timestamp("2024-03-31"), YIELD: fetched}
    assert daily.as_of[BUND] == fetched
    assert regression.data["green_log_return"].to_numpy() == pytest.approx([math.log(1.1), math.log(1.1)])
    assert set(daily.returns) == {GREEN, TWIN, BUND}


# --- summary and write_datasets ------------------------------------------------------

GAPS = pd.DataFrame({"isin": [GREEN_BOND, GREEN_BOND, TWIN_BOND], "date": pd.to_datetime(["2024-01-05", "2024-01-08", "2024-01-05"])})


@pytest.fixture
def datasets():
    regression = regression_dataset(GREEN_DAILY, YIELD_DAILY, as_of_green="2024-04-01", as_of_yield="2024-04-02")
    daily = daily_returns(GREEN_DAILY, TWIN_DAILY, BUND_DAILY, as_of_prices="2024-04-01", as_of_bund="2024-04-02")
    return regression, daily


def test_summary_lists_periods_counts_data_states_and_sources(datasets):
    info = summary(*datasets)
    assert info["as_of"][YIELD] == "2024-04-02T00:00:00"
    assert set(info["as_of"]) == {GREEN, TWIN, BUND, YIELD}
    assert set(info["sources"]) == {GREEN, TWIN, BUND, YIELD}
    assert "DE0001030708" in info["sources"][GREEN]
    assert info["regression"] == {
        "start": "2024-02-29",
        "end": "2024-03-31",
        "months": 2,
        "start_limited_by": [GREEN, YIELD],
        "end_limited_by": [GREEN, YIELD],
        "gaps": [],
    }
    assert info["daily"][TWIN] == {"start": "2024-01-03", "end": "2024-01-03", "returns": 1}
    assert "cutoff" not in info
    assert "missing_days" not in info


def test_summary_names_cutoff_and_missing_days_by_series(datasets):
    info = summary(*datasets, cutoff=pd.Timestamp("2024-03-31"), gaps=GAPS)
    assert info["cutoff"] == "2024-03-31"
    assert info["missing_days"] == {GREEN: ["2024-01-05", "2024-01-08"], TWIN: ["2024-01-05"]}


def test_summary_without_missing_days_has_an_empty_entry(datasets):
    info = summary(*datasets, gaps=GAPS.iloc[:0])
    assert info["missing_days"] == {}


def test_write_datasets_creates_csv_files_and_data_state(datasets, tmp_path):
    target = tmp_path / "ergebnis" / "datensatz"
    written = write_datasets(*datasets, target, cutoff=pd.Timestamp("2024-03-31"), gaps=GAPS)
    assert [p.name for p in written] == [REGRESSION_FILE, *DAILY_FILES.values(), STATE_FILE]

    regression = pd.read_csv(target / REGRESSION_FILE, index_col="month_end", parse_dates=True)
    assert list(regression.columns) == ["green_log_return", "yield_change_pp"]
    assert regression["yield_change_pp"].to_numpy() == pytest.approx([0.25, -0.35])

    for name in (GREEN, TWIN, BUND):
        daily = pd.read_csv(target / DAILY_FILES[name], index_col="date", parse_dates=True)
        assert list(daily.columns) == ["log_return"]
        assert np.allclose(daily["log_return"], datasets[1].returns[name])

    state = json.loads((target / STATE_FILE).read_text(encoding="utf-8"))
    assert state["regression"]["months"] == 2
    assert state["cutoff"] == "2024-03-31"
    assert state["as_of"][GREEN] == "2024-04-01T00:00:00"


def test_read_daily_returns_gives_back_what_was_written(datasets, tmp_path):
    write_datasets(*datasets, tmp_path, cutoff=pd.Timestamp("2024-03-31"))
    daily, cutoff = read_daily_returns(tmp_path)
    assert cutoff == pd.Timestamp("2024-03-31")
    assert list(daily.returns) == [GREEN, TWIN, BUND]
    for name in (GREEN, TWIN, BUND):
        written = datasets[1].returns[name]
        assert daily.returns[name].name == name
        assert list(daily.returns[name].index) == list(written.index)
        assert np.allclose(daily.returns[name], written)
    assert daily.as_of == datasets[1].as_of


def test_read_daily_returns_without_files(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_daily_returns(tmp_path)


def test_read_daily_returns_needs_the_cutoff(datasets, tmp_path):
    write_datasets(*datasets, tmp_path)  # without cutoff
    with pytest.raises(ValueError, match="cut-off"):
        read_daily_returns(tmp_path)


def test_read_regression_dataset_gives_back_what_was_written(datasets, tmp_path):
    write_datasets(*datasets, tmp_path, cutoff=pd.Timestamp("2024-03-31"))
    regression, cutoff = read_regression_dataset(tmp_path)
    written = datasets[0]
    assert cutoff == pd.Timestamp("2024-03-31")
    pd.testing.assert_frame_equal(regression.data, written.data, check_freq=False)
    assert list(regression.common.months) == list(written.common.months)
    assert (regression.common.start, regression.common.end) == (written.common.start, written.common.end)
    assert regression.common.start_limited_by == (GREEN, YIELD)
    assert regression.common.end_limited_by == (GREEN, YIELD)
    assert regression.common.gaps.empty
    assert regression.as_of == written.as_of


def test_read_regression_dataset_takes_gaps_from_the_data_state(tmp_path):
    # No yield at the end of March: no change for March and April, so the common months
    # are February and May, and March and April are gaps.
    green = series({"2024-01-31": 100, "2024-02-29": 110, "2024-03-28": 121, "2024-04-30": 133.1, "2024-05-31": 146.41})
    zins = series({"2024-01-31": 2.5, "2024-02-29": 2.6, "2024-04-30": 2.8, "2024-05-31": 2.9})
    regression = regression_dataset(green, zins, as_of_green=AS_OF, as_of_yield=AS_OF)
    daily = daily_returns(GREEN_DAILY, TWIN_DAILY, BUND_DAILY, as_of_prices=AS_OF, as_of_bund=AS_OF)
    write_datasets(regression, daily, tmp_path, cutoff=pd.Timestamp("2024-05-31"))

    result, _ = read_regression_dataset(tmp_path)
    assert list(result.common.months) == [pd.Timestamp("2024-02-29"), pd.Timestamp("2024-05-31")]
    assert list(result.common.gaps) == [pd.Timestamp("2024-03-31"), pd.Timestamp("2024-04-30")]


def test_read_regression_dataset_without_files(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_regression_dataset(tmp_path)


def test_read_regression_dataset_needs_the_cutoff(datasets, tmp_path):
    write_datasets(*datasets, tmp_path)  # without cutoff
    with pytest.raises(ValueError, match="cut-off"):
        read_regression_dataset(tmp_path)


def test_read_regression_dataset_needs_the_data_state_of_the_yield(datasets, tmp_path):
    write_datasets(*datasets, tmp_path, cutoff=pd.Timestamp("2024-03-31"))
    state = json.loads((tmp_path / STATE_FILE).read_text(encoding="utf-8"))
    del state["as_of"][YIELD]
    (tmp_path / STATE_FILE).write_text(json.dumps(state), encoding="utf-8")
    with pytest.raises(ValueError, match=f"no data state for {YIELD}"):
        read_regression_dataset(tmp_path)


def test_read_regression_dataset_rejects_a_file_that_does_not_fit_the_data_state(datasets, tmp_path):
    write_datasets(*datasets, tmp_path, cutoff=pd.Timestamp("2024-03-31"))
    path = tmp_path / REGRESSION_FILE
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")  # last month removed
    with pytest.raises(ValueError, match="do not fit"):
        read_regression_dataset(tmp_path)
