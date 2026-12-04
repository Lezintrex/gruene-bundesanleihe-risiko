"""Unit tests for climate_risk_tracker.analysis.risk.

Every expected value is calculated by hand; the calculation is written next to it.
The historical examples use the returns -0.001, -0.002, ..., so the losses are 0.001 * k
and the k-th smallest loss is easy to read off.
"""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.risk import historical_es, historical_var, normal_es, normal_var


def losses_one_to(n: int) -> pd.Series:
    """Returns -0.001 * k for k = 1..n on business days, in shuffled order (the order must not matter)."""
    returns = -0.001 * np.arange(1, n + 1)
    np.random.default_rng(12).shuffle(returns)
    return pd.Series(returns, index=pd.bdate_range("2024-01-01", periods=n))


# --- normal_var and normal_es: known factors ----------------------------------------


@pytest.mark.parametrize(("level", "factor"), [(0.95, 1.645), (0.99, 2.326)])
def test_normal_var_factor(level, factor):
    # sigma = 1: VaR = z = Phi^-1(alpha)
    assert normal_var(1.0, level) == pytest.approx(factor, abs=5e-4)


@pytest.mark.parametrize(("level", "factor"), [(0.95, 2.063), (0.99, 2.665)])
def test_normal_es_factor(level, factor):
    # sigma = 1: ES = phi(z) / (1 - alpha)
    assert normal_es(1.0, level) == pytest.approx(factor, abs=5e-4)


def test_normal_var_and_es_scale_with_sigma():
    # sigma = 0.004 (0.4 % per day): VaR 99 % = 2.326 * 0.004 = 0.0093, ES 99 % = 2.665 * 0.004 = 0.0107
    assert normal_var(0.004, 0.99) == pytest.approx(0.004 * normal_var(1.0, 0.99))
    assert normal_es(0.004, 0.99) == pytest.approx(0.004 * normal_es(1.0, 0.99))
    assert normal_var(0.004, 0.99) == pytest.approx(0.0093, abs=1e-5)


def test_normal_with_zero_sigma_is_zero():
    assert normal_var(0.0, 0.99) == 0.0
    assert normal_es(0.0, 0.99) == 0.0


@pytest.mark.parametrize("level", [0.95, 0.99])
def test_normal_es_above_var(level):
    assert normal_es(0.01, level) > normal_var(0.01, level)


# --- historical_var and historical_es -----------------------------------------------


def test_historical_250_returns_at_99():
    # n * alpha = 247.5 -> position ceil(247.5) = 248 -> loss 0.248 (third largest)
    # ES = mean(0.248, 0.249, 0.250) = 0.249
    returns = losses_one_to(250)
    assert historical_var(returns, 0.99) == pytest.approx(0.248)
    assert historical_es(returns, 0.99) == pytest.approx(0.249)


def test_historical_250_returns_at_95():
    # n * alpha = 237.5 -> position 238 -> loss 0.238
    # ES = mean(0.238, ..., 0.250) = (0.238 + 0.250) / 2 = 0.244
    returns = losses_one_to(250)
    assert historical_var(returns, 0.95) == pytest.approx(0.238)
    assert historical_es(returns, 0.95) == pytest.approx(0.244)


def test_historical_small_window_by_hand():
    # Returns 1 %, -2 %, 0.5 %, -4 %, -1 %  ->  losses sorted: -0.01, -0.005, 0.01, 0.02, 0.04
    # alpha = 0.6: n * alpha = 3 -> position 3 -> VaR = 0.01; ES = mean(0.01, 0.02, 0.04) = 0.07 / 3
    returns = np.array([0.01, -0.02, 0.005, -0.04, -0.01])
    assert historical_var(returns, 0.6) == pytest.approx(0.01)
    assert historical_es(returns, 0.6) == pytest.approx(0.07 / 3)


def test_historical_whole_product_is_not_pushed_up_by_floating_point():
    # 100 * 0.07 = 7.000000000000001 in floating point; the position must still be 7 -> loss 0.007
    assert historical_var(losses_one_to(100), 0.07) == pytest.approx(0.007)


def test_historical_short_window_takes_largest_loss():
    # n = 50 < 1 / (1 - 0.99) = 100: n * alpha = 49.5 -> position 50 -> largest loss 0.050; ES the same
    returns = losses_one_to(50)
    assert historical_var(returns, 0.99) == pytest.approx(0.050)
    assert historical_es(returns, 0.99) == pytest.approx(0.050)


def test_historical_var_is_not_clipped_at_zero():
    # Only gains: returns 1 %, 2 %, 3 % -> losses -0.03, -0.02, -0.01; alpha = 0.95 -> position 3 -> VaR = -0.01
    assert historical_var(np.array([0.01, 0.02, 0.03]), 0.95) == pytest.approx(-0.01)


def test_historical_series_and_array_give_the_same():
    returns = losses_one_to(250)
    assert historical_var(returns, 0.99) == historical_var(returns.to_numpy(), 0.99)
    assert historical_es(returns, 0.99) == historical_es(returns.to_numpy(), 0.99)


def test_historical_does_not_change_the_input():
    returns = losses_one_to(20)
    before = returns.copy()
    historical_var(returns, 0.95)
    historical_es(returns, 0.95)
    pd.testing.assert_series_equal(returns, before)


# --- errors -------------------------------------------------------------------------


@pytest.mark.parametrize("function", [historical_var, historical_es])
@pytest.mark.parametrize(
    "returns",
    [np.array([]), np.array([0.01, math.nan]), np.array([0.01, math.inf]), np.zeros((2, 2))],
    ids=["empty", "nan", "inf", "two-dimensional"],
)
def test_historical_rejects_invalid_window(function, returns):
    with pytest.raises(ValueError, match="returns"):
        function(returns, 0.99)


@pytest.mark.parametrize("function", [historical_var, historical_es])
@pytest.mark.parametrize("level", [0.0, 1.0, -0.5, 1.5, math.nan])
def test_historical_rejects_level_outside_open_interval(function, level):
    with pytest.raises(ValueError, match="level"):
        function(np.array([0.01, -0.02]), level)


@pytest.mark.parametrize("function", [normal_var, normal_es])
@pytest.mark.parametrize("level", [0.0, 1.0, -0.5, 1.5, math.nan])
def test_normal_rejects_level_outside_open_interval(function, level):
    with pytest.raises(ValueError, match="level"):
        function(0.01, level)


@pytest.mark.parametrize("function", [normal_var, normal_es])
@pytest.mark.parametrize("sigma", [-0.01, math.nan, math.inf])
def test_normal_rejects_invalid_sigma(function, sigma):
    with pytest.raises(ValueError, match="sigma"):
        function(sigma, 0.99)
