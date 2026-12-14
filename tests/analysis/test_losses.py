"""Unit tests for climate_risk_tracker.analysis.losses.

Every expected value is calculated by hand; the calculation is written next to it.
ln(1e-4) = -9.2103404, ln(2e-4) = -8.5171932, ln(4e-4) = -7.8240460.
"""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.losses import LOSSES, LossComparison, compare, mse, qlike

DAYS = pd.bdate_range("2024-01-01", periods=6)


def series(values, start: int = 0) -> pd.Series:
    """Values on the business days DAYS[start], DAYS[start + 1], ..."""
    return pd.Series(values, index=DAYS[start : start + len(values)], dtype="float64")


# --- qlike and mse: hand-calculated values ------------------------------------------


def test_qlike_by_hand():
    returns = series([0.01, 0.0, -0.02])
    variance = series([1e-4, 1e-4, 4e-4])
    # r^2 / h + ln(h): 1e-4/1e-4 + ln(1e-4) = 1 - 9.2103404; 0 + ln(1e-4); 4e-4/4e-4 + ln(4e-4) = 1 - 7.8240460
    expected = [1 - 9.2103404, -9.2103404, 1 - 7.8240460]
    assert qlike(returns, variance).to_list() == pytest.approx(expected, abs=1e-7)


def test_mse_by_hand():
    returns = series([0.01, 0.0, -0.02])
    variance = series([1e-4, 1e-4, 2e-4])
    # (r^2 - h)^2: (1e-4 - 1e-4)^2 = 0; (0 - 1e-4)^2 = 1e-8; (4e-4 - 2e-4)^2 = 4e-8
    assert mse(returns, variance).to_list() == pytest.approx([0.0, 1e-8, 4e-8], abs=1e-15)


def test_zero_return_is_allowed():
    # r_t = 0: QLIKE = ln(h), MSE = h^2
    returns = series([0.0, 0.0])
    variance = series([1e-4, 2e-4])
    assert qlike(returns, variance).to_list() == pytest.approx([-9.2103404, -8.5171932], abs=1e-7)
    assert mse(returns, variance).to_list() == pytest.approx([1e-8, 4e-8], abs=1e-15)


def test_qlike_is_smallest_when_forecast_equals_squared_return():
    # d/dh (r^2/h + ln h) = 0 at h = r^2; r = 0.01, so h = 1e-4 beats 0.5e-4 and 2e-4
    returns = series([0.01])
    losses = [qlike(returns, series([h])).iloc[0] for h in (0.5e-4, 1e-4, 2e-4)]
    assert losses[1] < losses[0] and losses[1] < losses[2]


def test_losses_only_on_forecast_days():
    # Returns from day 0, forecasts from day 2: the losses cover days 2 to 5
    returns = series([0.01] * 6)
    variance = series([1e-4] * 4, start=2)
    result = qlike(returns, variance)
    assert result.index.equals(DAYS[2:])


def test_leading_missing_forecasts_are_skipped():
    # A forecast series on all return days with NaN before the first forecast
    returns = series([0.01] * 4)
    variance = series([np.nan, np.nan, 1e-4, 1e-4])
    assert qlike(returns, variance).index.equals(DAYS[2:4])


def test_losses_lists_qlike_first():
    assert list(LOSSES) == ["QLIKE", "MSE"]
    assert LOSSES["QLIKE"] is qlike and LOSSES["MSE"] is mse


# --- invalid forecasts and returns --------------------------------------------------


@pytest.mark.parametrize("value", [0.0, -1e-4])
def test_forecast_not_positive(value):
    with pytest.raises(ValueError, match="must be > 0"):
        qlike(series([0.01, 0.01]), series([1e-4, value]))


@pytest.mark.parametrize("value", [np.nan, np.inf])
def test_missing_forecast_after_first(value):
    with pytest.raises(ValueError, match="after the first forecast"):
        qlike(series([0.01] * 3), series([1e-4, value, 1e-4]))


def test_gap_in_forecast_dates():
    # Forecasts on days 0, 1 and 3: day 2 is missing
    variance = pd.Series([1e-4] * 3, index=DAYS[[0, 1, 3]])
    with pytest.raises(ValueError, match=f"no forecast for {DAYS[2].date()}"):
        qlike(series([0.01] * 4), variance)


def test_forecast_on_a_day_without_return():
    variance = pd.Series([1e-4], index=pd.DatetimeIndex(["2024-01-06"]))  # a Saturday
    with pytest.raises(ValueError, match="is not a return day"):
        qlike(series([0.01] * 6), variance)


def test_only_missing_forecasts():
    with pytest.raises(ValueError, match="no forecast"):
        qlike(series([0.01] * 2), series([np.nan, np.nan]))


def test_missing_return():
    with pytest.raises(ValueError, match="returns: missing"):
        qlike(series([0.01, np.nan]), series([1e-4, 1e-4]))


def test_unsorted_dates():
    variance = pd.Series([1e-4, 1e-4], index=DAYS[[1, 0]])
    with pytest.raises(ValueError, match="ascending"):
        qlike(series([0.01] * 2), variance)


@pytest.mark.parametrize(
    "variance",
    [
        [1e-4, 1e-4],
        pd.Series([1e-4, 1e-4]),
        pd.Series(["a", "b"], index=DAYS[:2]),
        pd.Series([True, False], index=DAYS[:2]),
    ],
)
def test_invalid_types(variance):
    with pytest.raises(TypeError):
        qlike(series([0.01] * 2), variance)


# --- compare -------------------------------------------------------------------------


def test_compare_by_hand():
    # r = 0.01 on all days, r^2 = 1e-4. Baseline h = 2e-4 from day 1, model h = 1e-4 from day 3.
    # Common days: 3, 4, 5.
    # QLIKE baseline: 1e-4/2e-4 + ln(2e-4) = 0.5 - 8.5171932 = -8.0171932
    # QLIKE model:    1e-4/1e-4 + ln(1e-4) = 1 - 9.2103404   = -8.2103404
    # Improvement = baseline - model = 0.1931472 > 0: the model is better
    returns = series([0.01] * 6)
    baseline = series([2e-4] * 5, start=1)
    model = series([1e-4] * 3, start=3)
    result = compare(returns, model, baseline)
    assert isinstance(result, LossComparison)
    assert (result.start, result.end, result.days) == (DAYS[3], DAYS[5], 3)
    assert result.model == pytest.approx(-8.2103404, abs=1e-7)
    assert result.baseline == pytest.approx(-8.0171932, abs=1e-7)
    assert result.improvement == pytest.approx(0.1931472, abs=1e-7)


def test_compare_with_mse():
    # Same data: MSE baseline (1e-4 - 2e-4)^2 = 1e-8, model 0; improvement 1e-8
    returns = series([0.01] * 6)
    result = compare(returns, series([1e-4] * 3, start=3), series([2e-4] * 5, start=1), loss=mse)
    assert (result.model, result.baseline) == pytest.approx((0.0, 1e-8), abs=1e-15)
    assert result.improvement == pytest.approx(1e-8, abs=1e-15)


def test_compare_negative_improvement_when_baseline_is_better():
    # Swapped roles of test_compare_by_hand on days 3 to 5
    returns = series([0.01] * 6)
    result = compare(returns, series([2e-4] * 3, start=3), series([1e-4] * 3, start=3))
    assert result.improvement == pytest.approx(-0.1931472, abs=1e-7)


def test_compare_equal_forecasts():
    returns = series([0.01] * 6)
    forecast = series([1e-4] * 6)
    assert compare(returns, forecast, forecast).improvement == 0.0


def test_compare_ends_at_the_earlier_last_forecast():
    # Baseline days 0-5, model days 1-3: common days 1 to 3
    returns = series([0.01] * 6)
    result = compare(returns, series([1e-4] * 3, start=1), series([1e-4] * 6))
    assert (result.start, result.end, result.days) == (DAYS[1], DAYS[3], 3)


def test_compare_with_own_loss_function():
    # Absolute error of the volatility: |r| - sqrt(h); r = 0.01
    # baseline sqrt(4e-4) = 0.02 -> 0.01; model sqrt(1e-4) = 0.01 -> 0; improvement 0.01
    def volatility_error(returns: pd.Series, variance: pd.Series) -> pd.Series:
        return (returns.abs() - np.sqrt(variance)).abs()

    returns = series([0.01] * 6)
    result = compare(returns, series([1e-4] * 6), series([4e-4] * 6), loss=volatility_error)
    assert result.improvement == pytest.approx(0.01, abs=1e-12)


def test_compare_without_common_days():
    returns = series([0.01] * 6)
    with pytest.raises(ValueError, match="no common forecast day"):
        compare(returns, series([1e-4] * 2, start=4), series([1e-4] * 2))


def test_compare_names_the_invalid_forecast():
    returns = series([0.01] * 3)
    with pytest.raises(ValueError, match="baseline: forecast must be > 0"):
        compare(returns, series([1e-4] * 3), series([1e-4, 0.0, 1e-4]))


def test_compare_rejects_loss_with_missing_values():
    def broken(returns: pd.Series, variance: pd.Series) -> pd.Series:
        return returns * math.nan

    with pytest.raises(ValueError, match="one finite value"):
        compare(series([0.01] * 2), series([1e-4] * 2), series([1e-4] * 2), loss=broken)


def test_compare_rejects_loss_without_series():
    with pytest.raises(TypeError, match="loss must return a pd.Series"):
        compare(series([0.01] * 2), series([1e-4] * 2), series([1e-4] * 2), loss=lambda r, h: 0.0)
