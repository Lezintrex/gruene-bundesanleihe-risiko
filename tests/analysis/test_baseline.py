"""Unit tests for climate_risk_tracker.analysis.baseline.

Expected values are calculated by hand; the calculation is written next to them.
The measures themselves are tested in test_metrics.py; here the point is which data
goes into them (full history vs. common period) and how the table is put together.
"""

import math

import pandas as pd
import pytest

from climate_risk_tracker.analysis.baseline import (
    COLUMNS,
    PERIOD_COMMON,
    PERIOD_FULL,
    SeriesInput,
    baseline_metrics,
    baseline_table,
    common_period,
)
from climate_risk_tracker.analysis.metrics import TRADING_DAYS_PER_YEAR


def series(*values: float, start: str = "2024-01-01") -> pd.Series:
    """Values on consecutive business days."""
    return pd.Series(values, index=pd.bdate_range(start, periods=len(values)), dtype="float64")


def day(i: int) -> pd.Timestamp:
    """The i-th business day from 2024-01-01 (0-based)."""
    return pd.bdate_range("2024-01-01", periods=i + 1)[-1]


UP = 100 * math.exp(0.01)

# A: days 0-5, B: days 2-7. Common period: days 2-5.
A = SeriesInput("A", series(100, 110, 121, 110, 121, 133.1))
B = SeriesInput("B", series(50, 50, 50, 40, 60, 60, start=str(day(2).date())))


# --- common_period -----------------------------------------------------------------


def test_common_period_is_latest_start_to_earliest_end():
    assert common_period([A, B]) == (day(2), day(5))


def test_common_period_of_one_series_is_its_full_range():
    assert common_period([A]) == (day(0), day(5))


def test_common_period_needs_a_series():
    with pytest.raises(ValueError, match="at least one series"):
        common_period([])


@pytest.mark.parametrize("b_start", [6, 5], ids=["disjoint", "one_shared_date"])
def test_common_period_needs_an_overlap(b_start):
    # A ends on day 5. B starting on day 6 does not overlap; starting on day 5 shares only one date.
    late = SeriesInput("late", series(1, 2, 3, start=str(day(b_start).date())))
    with pytest.raises(ValueError, match="do not overlap"):
        common_period([A, late])


# --- baseline_metrics --------------------------------------------------------------


def test_baseline_metrics_by_hand():
    # Values 100, 100e^0.01, 100: returns +0.01, -0.01, mean 0.
    # Sample std (ddof=1) = sqrt((0.01^2 + 0.01^2) / 1) = 0.01 * sqrt(2); annualised x sqrt(252).
    # Drawdown: peak 100e^0.01 on day 1, trough 100 on day 2, depth e^-0.01 - 1, not recovered.
    result = baseline_metrics(series(100, UP, 100))
    assert result["start"] == day(0)
    assert result["end"] == day(2)
    assert result["n_returns"] == 2
    assert result["volatility"] == pytest.approx(0.01 * math.sqrt(2) * math.sqrt(TRADING_DAYS_PER_YEAR))
    assert result["max_drawdown"] == pytest.approx(math.exp(-0.01) - 1)
    assert (result["drawdown_peak"], result["drawdown_trough"], result["drawdown_recovery"]) == (day(1), day(2), None)


def test_baseline_metrics_keys_match_table_columns():
    # COLUMNS starts with series and period; the measures follow.
    assert list(baseline_metrics(series(100, UP, 100))) == list(COLUMNS[2:])


def test_baseline_metrics_reject_invalid_values():
    with pytest.raises(ValueError, match="positive"):
        baseline_metrics(series(100, 0, 100))


# --- baseline_table ----------------------------------------------------------------


def test_table_has_full_rows_first_then_common_rows_in_input_order():
    table = baseline_table([A, B])
    assert list(table.columns) == list(COLUMNS)
    assert list(zip(table["series"], table["period"], strict=True)) == [
        ("A", PERIOD_FULL),
        ("B", PERIOD_FULL),
        ("A", PERIOD_COMMON),
        ("B", PERIOD_COMMON),
    ]


def test_table_has_no_currency_column():
    # All series are in EUR since ADR-0010; the currency column was removed in issue #102.
    assert "currency" not in baseline_table([A, B]).columns


def test_full_rows_use_the_whole_history():
    full = baseline_table([A, B]).set_index("series").query("period == @PERIOD_FULL")
    # A: 6 values -> 5 returns, day 0 to 5. B: 6 values -> 5 returns, day 2 to 7.
    assert (full.loc["A", "start"], full.loc["A", "end"], full.loc["A", "n_returns"]) == (day(0), day(5), 5)
    assert (full.loc["B", "start"], full.loc["B", "end"], full.loc["B", "n_returns"]) == (day(2), day(7), 5)


def test_common_rows_use_only_the_common_period():
    common = baseline_table([A, B]).set_index("series").query("period == @PERIOD_COMMON")
    # Days 2-5: 4 values -> 3 returns for both series.
    for name in ("A", "B"):
        assert (common.loc[name, "start"], common.loc[name, "end"], common.loc[name, "n_returns"]) == (day(2), day(5), 3)


def test_common_period_changes_the_numbers():
    # A full: peak 121 on day 2, trough 110 on day 3 -> 110/121 - 1, recovered on day 4 (121).
    # A common (days 2-5: 121, 110, 121, 133.1): same drawdown, but volatility on 3 instead of 5 returns.
    # B full (days 2-7: 50, 50, 50, 40, 60, 60): peak 50 on day 4 (last 50), trough 40 on day 5: -20 %,
    #   recovered on day 6.
    # B common (days 2-5: 50, 50, 50, 40): same drawdown, but the recovery on day 6 lies outside -> NaT.
    table = baseline_table([A, B]).set_index(["series", "period"])
    assert table.loc[("A", PERIOD_FULL), "max_drawdown"] == pytest.approx(110 / 121 - 1)
    assert table.loc[("A", PERIOD_COMMON), "max_drawdown"] == pytest.approx(110 / 121 - 1)
    assert table.loc[("A", PERIOD_FULL), "volatility"] != pytest.approx(table.loc[("A", PERIOD_COMMON), "volatility"])
    for period in (PERIOD_FULL, PERIOD_COMMON):
        assert table.loc[("B", period), "max_drawdown"] == pytest.approx(-0.2)
        assert (table.loc[("B", period), "drawdown_peak"], table.loc[("B", period), "drawdown_trough"]) == (day(4), day(5))
    assert table.loc[("B", PERIOD_FULL), "drawdown_recovery"] == day(6)
    assert pd.isna(table.loc[("B", PERIOD_COMMON), "drawdown_recovery"])


def test_shortest_series_has_equal_rows_for_both_periods():
    # S lies inside A, so it defines the common period and both of its rows are the same.
    short = SeriesInput("S", series(10, 11, 10, 12, start=str(day(1).date())))
    table = baseline_table([A, short]).set_index(["series", "period"])
    full, common = table.loc[("S", PERIOD_FULL)], table.loc[("S", PERIOD_COMMON)]
    pd.testing.assert_series_equal(full, common, check_names=False)


def test_table_rejects_duplicate_names():
    with pytest.raises(ValueError, match="unique"):
        baseline_table([A, A._replace(values=A.values * 2)])
