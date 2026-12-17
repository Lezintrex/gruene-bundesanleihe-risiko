"""Unit tests for climate_risk_tracker.analysis.interest_sensitivity. Values are calculated by hand."""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.dataset import CHANGE_COLUMN, RETURN_COLUMN
from climate_risk_tracker.analysis.interest_sensitivity import (
    Z_95,
    _lag_one_correlation,
    compare_with_duration,
    fit,
    remaining_maturity_years,
)

MONTHS = pd.DatetimeIndex(["2024-01-31", "2024-02-29", "2024-03-31", "2024-04-30"])


def frame(returns, changes, index=MONTHS) -> pd.DataFrame:
    data = pd.DataFrame({RETURN_COLUMN: returns, CHANGE_COLUMN: changes}, index=pd.DatetimeIndex(index))
    data.index.name = "month_end"
    return data


# Hand example: x = -1, 0, 1, 2 (mean 0.5, Sxx = 5); y = 3, 1, 0, -2 (mean 0.5, SST = 13).
# Sxy = -8, so b = -1.6 and a = 0.5 + 1.6 * 0.5 = 1.3.
# Fitted 2.9, 1.3, -0.3, -1.9; residuals 0.1, -0.3, 0.3, -0.1; SSR = 0.2; R² = 1 - 0.2 / 13.
# Classic: s² = 0.2 / 2 = 0.1, Var(b) = 0.1 / 5 = 0.02.
# HC0: Var(b) = sum((x - 0.5)² e²) / Sxx² = (4 * 0.0225) / 25 = 0.0036; HC1 = 0.0036 * 4 / 2 = 0.0072.
# Intercept weights w = 1/4 - 0.5 (x - 0.5) / 5 = 0.4, 0.3, 0.2, 0.1;
# HC0: Var(a) = sum(w² e²) = 0.0016 + 0.0081 + 0.0036 + 0.0001 = 0.0134; HC1 = 0.0268.
HAND = frame([3.0, 1.0, 0.0, -2.0], [-1.0, 0.0, 1.0, 2.0])


# --- fit ------------------------------------------------------------------------------


def test_fit_matches_the_hand_example():
    result = fit(HAND)
    assert result.slope == pytest.approx(-1.6)
    assert result.intercept == pytest.approx(1.3)
    assert result.r_squared == pytest.approx(1 - 0.2 / 13)
    assert result.slope_se_classic == pytest.approx(math.sqrt(0.02))
    assert result.slope_se == pytest.approx(math.sqrt(0.0072))
    assert result.intercept_se == pytest.approx(math.sqrt(0.0268))
    assert result.months == 4
    assert (result.start, result.end) == (MONTHS[0], MONTHS[-1])
    assert result.residuals.to_numpy() == pytest.approx([0.1, -0.3, 0.3, -0.1])
    assert list(result.residuals.index) == list(MONTHS)


def test_fit_recovers_a_known_slope_exactly_without_noise():
    rng = np.random.default_rng(50)
    months = pd.date_range("2020-10-31", periods=74, freq="ME")
    changes = rng.normal(0.0, 0.2, size=74)
    returns = 0.001 - 0.07 * changes
    result = fit(frame(returns, changes, months))
    assert result.slope == pytest.approx(-0.07)
    assert result.intercept == pytest.approx(0.001)
    assert result.r_squared == pytest.approx(1.0)
    assert result.slope_se == pytest.approx(0.0, abs=1e-12)


def test_fit_estimates_a_known_slope_with_noise_within_its_interval():
    # Same setting as on real data: 74 months, slope -0.07 (duration about 7 years).
    rng = np.random.default_rng(7)
    months = pd.date_range("2020-10-31", periods=74, freq="ME")
    changes = rng.normal(0.0, 0.2, size=74)
    returns = 0.001 - 0.07 * changes + rng.normal(0.0, 0.003, size=74)
    result = fit(frame(returns, changes, months))
    assert abs(result.slope + 0.07) < Z_95 * result.slope_se
    assert 0.9 < result.r_squared < 1.0


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (HAND.drop(columns=CHANGE_COLUMN), "missing columns"),
        (frame([3.0, 1.0, np.nan, -2.0], [-1.0, 0.0, 1.0, 2.0]), "finite"),
        (frame([3.0, 1.0], [-1.0, 0.0], MONTHS[:2]), "at least 3"),
        (frame([3.0, 1.0, 0.0, -2.0], [0.5, 0.5, 0.5, 0.5]), "does not vary"),
    ],
)
def test_fit_rejects_unusable_data(data, message):
    with pytest.raises(ValueError, match=message):
        fit(data)


# --- residual autocorrelation ---------------------------------------------------------


def test_lag_one_correlation_of_a_rising_series_is_one():
    residuals = pd.Series([1.0, 2.0, 3.0, 4.0], index=MONTHS)
    assert _lag_one_correlation(residuals) == pytest.approx(1.0)


def test_lag_one_correlation_uses_only_neighbouring_months():
    # March is missing: the pairs are Feb/Jan, May/Apr and Jun/May, not Apr/Feb.
    index = pd.DatetimeIndex(["2024-01-31", "2024-02-29", "2024-04-30", "2024-05-31", "2024-06-30"])
    residuals = pd.Series([1.0, 2.0, 100.0, 3.0, 4.0], index=index)
    # Pairs (now, before): (2, 1), (3, 100), (4, 3)
    expected = np.corrcoef([2.0, 3.0, 4.0], [1.0, 100.0, 3.0])[0, 1]
    assert _lag_one_correlation(residuals) == pytest.approx(expected)


def test_lag_one_correlation_needs_three_pairs():
    index = pd.DatetimeIndex(["2024-01-31", "2024-02-29", "2024-04-30", "2024-05-31"])
    assert math.isnan(_lag_one_correlation(pd.Series([1.0, 2.0, 3.0, 4.0], index=index)))


def test_fit_reports_the_residual_autocorrelation():
    result = fit(HAND)
    # Residuals 0.1, -0.3, 0.3, -0.1: pairs (now, before) (-0.3, 0.1), (0.3, -0.3), (-0.1, 0.3)
    expected = np.corrcoef([-0.3, 0.3, -0.1], [0.1, -0.3, 0.3])[0, 1]
    assert result.residual_autocorrelation == pytest.approx(expected)


# --- remaining maturity ---------------------------------------------------------------


def test_remaining_maturity_is_taken_at_the_previous_month_end():
    months = pd.DatetimeIndex(["2025-01-31", "2025-02-28"])
    remaining = remaining_maturity_years(months, "2025-12-31")
    # Starts 31.12.2024 (365 days before maturity) and 31.01.2025 (334 days)
    assert remaining.to_numpy() == pytest.approx([365 / 365.25, 334 / 365.25])
    assert list(remaining.index) == list(months)


def test_remaining_maturity_of_the_green_bond_2030_over_the_regression_period():
    months = pd.date_range("2020-10-31", "2026-11-30", freq="ME")
    remaining = remaining_maturity_years(months, "2030-08-15")
    assert len(remaining) == 74
    # 30.09.2020 to 15.08.2030 is 3.606 days; 31.10.2026 to 15.08.2030 is 1.384 days
    assert remaining.iloc[0] == pytest.approx(3606 / 365.25)
    assert remaining.iloc[-1] == pytest.approx(1384 / 365.25)


def test_remaining_maturity_rejects_a_month_starting_at_maturity():
    with pytest.raises(ValueError, match="maturity"):
        remaining_maturity_years(pd.DatetimeIndex(["2025-02-28"]), "2025-01-31")


def test_remaining_maturity_needs_a_month():
    with pytest.raises(ValueError, match="at least one month"):
        remaining_maturity_years(pd.DatetimeIndex([]), "2030-08-15")


# --- comparison with the duration -----------------------------------------------------


def test_compare_with_duration_when_the_slope_equals_minus_d_over_100():
    result = fit(HAND)  # slope -1.6
    comparison = compare_with_duration(result, pd.Series([100.0, 200.0, 140.0, 200.0], index=MONTHS))  # D = 160
    assert comparison.duration_years == pytest.approx(160.0)
    assert comparison.expected_slope == pytest.approx(-1.6)
    assert comparison.ratio == pytest.approx(1.0)
    assert comparison.implied_duration_years == pytest.approx(160.0)
    assert comparison.slope_low == pytest.approx(-1.6 - Z_95 * math.sqrt(0.0072))
    assert comparison.slope_high == pytest.approx(-1.6 + Z_95 * math.sqrt(0.0072))
    assert comparison.expected_inside


def test_compare_with_duration_when_minus_d_over_100_is_outside_the_interval():
    result = fit(HAND)  # interval about -1.77 to -1.43
    comparison = compare_with_duration(result, pd.Series(100.0, index=MONTHS))  # D = 100
    assert comparison.expected_slope == pytest.approx(-1.0)
    assert comparison.ratio == pytest.approx(1.6)
    assert not comparison.expected_inside


def test_compare_with_duration_needs_the_same_months():
    with pytest.raises(ValueError, match="same months"):
        compare_with_duration(fit(HAND), pd.Series(100.0, index=MONTHS[:3]))
