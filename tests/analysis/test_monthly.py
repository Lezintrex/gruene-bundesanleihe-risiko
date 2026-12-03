"""Unit tests for climate_risk_tracker.analysis.monthly. Values are calculated by hand."""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.monthly import (
    common_months,
    month_end_values,
    monthly_changes,
    monthly_log_returns,
)

AS_OF = "2030-01-01"  # far in the future: every month in the tests is complete


def daily(values: dict[str, float], name: str = "value") -> pd.Series:
    return pd.Series(values, name=name, dtype="float64").rename(index=pd.Timestamp)


def month_ends(*months: str) -> pd.DatetimeIndex:
    return pd.DatetimeIndex([pd.Period(m, "M").to_timestamp(how="end").normalize() for m in months])


# --- month_end_values: seven-day rule (ADR-0006) -------------------------------------


def test_last_value_of_the_month_is_taken_and_stamped_with_the_last_calendar_day():
    # January: values on 29.01. and 31.01. -> 31.01. counts, stamp 31.01.
    result = month_end_values(daily({"2024-01-29": 100, "2024-01-31": 102}), as_of=AS_OF)
    assert result.index.equals(month_ends("2024-01"))
    assert result.iloc[0] == 102


def test_value_on_a_friday_counts_for_a_weekend_month_end():
    # 30.11.2024 is a Saturday, last value on Friday 29.11. -> one day before month end, valid.
    result = month_end_values(daily({"2024-11-29": 2.1}), as_of=AS_OF)
    assert result.loc["2024-11-30"] == 2.1


@pytest.mark.parametrize(("last_day", "valid"), [("2024-11-23", True), ("2024-11-22", False)])
def test_seven_day_limit_in_a_month_with_30_days(last_day, valid):
    # Month end 30.11.: 30 - 7 = 23. A value on the 23rd is valid, on the 22nd not (ADR-0006).
    result = month_end_values(daily({last_day: 2.5}), as_of=AS_OF)
    assert bool(result.notna().loc["2024-11-30"]) == valid


def test_seven_day_limit_in_a_month_with_31_days():
    # Month end 31.10.: earliest valid day is the 24th.
    assert month_end_values(daily({"2024-10-24": 1.0}), as_of=AS_OF).notna().all()
    assert month_end_values(daily({"2024-10-23": 1.0}), as_of=AS_OF).isna().all()


def test_old_value_is_not_carried_into_the_next_month():
    # Values in January and March, none in February: February is missing, not filled with January.
    result = month_end_values(daily({"2024-01-31": 100, "2024-03-29": 110}), as_of=AS_OF)
    assert result.index.equals(month_ends("2024-01", "2024-02", "2024-03"))
    assert result.isna().tolist() == [False, True, False]


def test_incomplete_month_with_old_last_value_is_missing():
    # Example from issue #45: last value on 12.11.2026 -> November is missing.
    result = month_end_values(daily({"2026-10-30": 100, "2026-11-12": 101}), as_of="2026-11-13")
    assert result.loc["2026-10-31"] == 100
    assert math.isnan(result.loc["2026-11-30"])


def test_incomplete_month_with_recent_last_value_is_missing_too():
    # Data as of 27.11.2026, last value 26.11.: within seven days, but November is not over yet.
    result = month_end_values(daily({"2026-10-30": 2.0, "2026-11-26": 2.1}), as_of="2026-11-27")
    assert result.loc["2026-10-31"] == 2.0
    assert math.isnan(result.loc["2026-11-30"])


def test_month_ending_on_as_of_is_complete():
    result = month_end_values(daily({"2026-11-30": 2.1}), as_of="2026-11-30")
    assert result.loc["2026-11-30"] == 2.1


def test_unsorted_input_gives_the_same_result():
    a = month_end_values(daily({"2024-01-29": 100, "2024-01-31": 102}), as_of=AS_OF)
    b = month_end_values(daily({"2024-01-31": 102, "2024-01-29": 100}), as_of=AS_OF)
    pd.testing.assert_series_equal(a, b)


def test_name_is_kept():
    assert month_end_values(daily({"2024-01-31": 1.0}, name="anleihe"), as_of=AS_OF).name == "anleihe"


@pytest.mark.parametrize(
    ("series", "error", "message"),
    [
        (pd.Series([1.0]), TypeError, "indexed by date"),
        (pd.Series([], dtype="float64", index=pd.DatetimeIndex([])), ValueError, "empty"),
        (pd.Series([1.0, 2.0], index=pd.to_datetime(["2024-01-31", "2024-01-31"])), ValueError, "duplicate"),
        (daily({"2024-01-31": np.nan}), ValueError, "finite"),
    ],
    ids=["no_dates", "empty", "duplicates", "nan"],
)
def test_invalid_input_is_rejected(series, error, message):
    with pytest.raises(error, match=message):
        month_end_values(series, as_of=AS_OF)


# --- monthly returns and changes -----------------------------------------------------


def test_log_returns_between_neighbouring_months():
    # 100 -> 110 -> 99: ln(1.1) and ln(0.9).
    month_end = pd.Series([100.0, 110.0, 99.0], index=month_ends("2024-01", "2024-02", "2024-03"))
    result = monthly_log_returns(month_end)
    assert math.isnan(result.iloc[0])
    assert result.iloc[1:].to_numpy() == pytest.approx([math.log(1.1), math.log(0.9)])


def test_no_return_across_a_missing_month():
    # February missing: no return for February and none for March (no two-month return, ADR-0006).
    month_end = pd.Series([100.0, np.nan, 121.0, 133.1], index=month_ends("2024-01", "2024-02", "2024-03", "2024-04"))
    result = monthly_log_returns(month_end)
    assert result.isna().tolist() == [True, True, True, False]
    assert result.iloc[3] == pytest.approx(math.log(1.1))


def test_yield_changes_are_differences_in_percentage_points():
    # 2.50 % -> 2.75 % -> 2.40 %: +0.25 and -0.35 percentage points.
    month_end = pd.Series([2.50, 2.75, 2.40], index=month_ends("2024-01", "2024-02", "2024-03"))
    result = monthly_changes(month_end)
    assert result.iloc[1:].to_numpy() == pytest.approx([0.25, -0.35])


def test_yield_changes_work_with_negative_yields():
    month_end = pd.Series([-0.40, -0.10], index=month_ends("2021-01", "2021-02"))
    assert monthly_changes(month_end).iloc[1] == pytest.approx(0.30)


def test_no_change_across_a_missing_month():
    month_end = pd.Series([2.5, np.nan, 2.7], index=month_ends("2024-01", "2024-02", "2024-03"))
    assert monthly_changes(month_end).isna().all()


def test_log_returns_need_positive_values():
    month_end = pd.Series([100.0, 0.0], index=month_ends("2024-01", "2024-02"))
    with pytest.raises(ValueError, match="positive"):
        monthly_log_returns(month_end)


@pytest.mark.parametrize("func", [monthly_log_returns, monthly_changes])
def test_monthly_functions_need_consecutive_month_ends(func):
    # January and March without February: a skipped month would hide a two-month change.
    gapped = pd.Series([100.0, 110.0], index=month_ends("2024-01", "2024-03"))
    with pytest.raises(ValueError, match="consecutive month end"):
        func(gapped)


def test_monthly_functions_reject_an_empty_series():
    with pytest.raises(ValueError, match="non-empty"):
        monthly_changes(pd.Series([], dtype="float64", index=pd.DatetimeIndex([])))


def test_monthly_functions_reject_daily_dates():
    not_month_ends = pd.Series([100.0, 110.0], index=pd.to_datetime(["2024-01-15", "2024-02-15"]))
    with pytest.raises(ValueError, match="consecutive month end"):
        monthly_changes(not_month_ends)


# --- common_months -------------------------------------------------------------------


def monthly(values: list[float], start: str) -> pd.Series:
    index = pd.period_range(start, periods=len(values), freq="M").to_timestamp(how="end").normalize()
    return pd.Series(values, index=index, dtype="float64")


def test_common_months_and_limiting_series():
    # bond from April (first return), yield from February; bond ends in October, yield in November.
    anleihe = monthly([np.nan, 0.01, 0.02, -0.01, 0.0, 0.01, 0.02, 0.01], start="2021-03")  # Mar..Oct
    zins = monthly([0.1] * 10, start="2021-02")  # Feb..Nov
    result = common_months({"anleihe": anleihe, "zins": zins})
    assert result.start == pd.Timestamp("2021-04-30")
    assert result.end == pd.Timestamp("2021-10-31")
    assert len(result.months) == 7
    assert result.start_limited_by == ("anleihe",)
    assert result.end_limited_by == ("anleihe",)
    assert result.gaps.empty


def test_gap_in_one_series_is_reported_and_excluded():
    anleihe = monthly([0.01, np.nan, 0.02, 0.03], start="2024-01")
    zins = monthly([0.1, 0.2, 0.3, 0.4], start="2024-01")
    result = common_months({"anleihe": anleihe, "zins": zins})
    assert list(result.gaps) == [pd.Timestamp("2024-02-29")]
    assert len(result.months) == 3


def test_both_series_can_limit_the_same_end():
    a = monthly([1.0, 2.0], start="2024-01")
    b = monthly([1.0, 2.0], start="2024-01")
    assert common_months({"a": a, "b": b}).end_limited_by == ("a", "b")


@pytest.mark.parametrize(
    ("series", "message"),
    [
        ({}, "at least one series"),
        ({"a": monthly([np.nan], start="2024-01")}, "without any value"),
        ({"a": monthly([1.0], start="2024-01"), "b": monthly([1.0], start="2024-02")}, "no month in common"),
    ],
    ids=["none", "empty_series", "disjoint"],
)
def test_common_months_errors(series, message):
    with pytest.raises(ValueError, match=message):
        common_months(series)


# --- whole chain ---------------------------------------------------------------------


def test_chain_from_daily_values_to_common_months():
    # Prices start on 25.03.2021 (March valid: 31.03. is within seven days), last value 12.11.2026
    # -> November missing. Yield: daily from 04.01.2021 to 26.11.2026, data as of 27.11.2026.
    days = pd.bdate_range("2021-03-25", "2026-11-12")
    anleihe = pd.Series(np.linspace(100, 120, len(days)), index=days)
    ydays = pd.bdate_range("2021-01-04", "2026-11-26")
    zins = pd.Series(np.linspace(-0.6, 2.4, len(ydays)), index=ydays)

    anleihe_r = monthly_log_returns(month_end_values(anleihe, as_of="2026-11-27"))
    zins_d = monthly_changes(month_end_values(zins, as_of="2026-11-27"))
    result = common_months({"Anleihe": anleihe_r, "Zins": zins_d})

    # Month ends March 2021 to October 2026: 68 values, 67 returns from April 2021.
    assert (result.start, result.end) == (pd.Timestamp("2021-04-30"), pd.Timestamp("2026-10-31"))
    assert len(result.months) == 67
    assert result.start_limited_by == ("Anleihe",)
    assert result.end_limited_by == ("Anleihe", "Zins")
