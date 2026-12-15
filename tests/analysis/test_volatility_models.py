"""Unit tests for climate_risk_tracker.analysis.volatility_models.

Every expected value is calculated by hand; the calculation is written next to it.
The look-ahead test for EWMA runs in test_backtest.py (entry "ewma" in MODELS).
"""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.backtest import ESTIMATION_WINDOW, HistoricalVolatility, walk_forward
from climate_risk_tracker.analysis.volatility_models import EWMA_DECAY, EWMAVolatility


def series(*values: float) -> pd.Series:
    """Returns on consecutive business days."""
    return pd.Series(values, index=pd.bdate_range("2024-01-01", periods=len(values)), dtype="float64")


DAY = pd.Timestamp("2025-01-01")


# --- Parameters and weights ---------------------------------------------------------


def test_defaults():
    model = EWMAVolatility()
    assert (model.decay, model.window, model.min_history) == (0.94, 250, 250)
    assert EWMA_DECAY == 0.94 and ESTIMATION_WINDOW == 250


def test_weights_by_hand():
    # lambda = 0.5, n = 3: (0.5, 0.25, 0.125) / (1 - 0.125) = 4/7, 2/7, 1/7
    weights = EWMAVolatility(decay=0.5, window=3).weights()
    assert weights.tolist() == pytest.approx([4 / 7, 2 / 7, 1 / 7])


def test_default_weights_sum_to_one_and_fall_geometrically():
    weights = EWMAVolatility().weights()
    assert weights.sum() == pytest.approx(1.0)
    # w_1 = 0.06 / (1 - 0.94^250) = 0.06000001; each further weight is 0.94 times the previous
    assert weights[0] == pytest.approx(0.06, abs=1e-7)
    assert weights[1:] / weights[:-1] == pytest.approx(np.full(249, 0.94))


def test_weight_beyond_the_window_is_negligible():
    # Share of the unbounded weights after 250 days: 0.94^250 = 1.9e-7
    assert EWMA_DECAY**ESTIMATION_WINDOW < 2e-7


def test_half_life_is_about_eleven_days():
    # ln 0.5 / ln 0.94 = 11.2: after 11 days more than half the weight is left, after 12 less
    assert EWMA_DECAY**11 > 0.5 > EWMA_DECAY**12


# --- Forecast -------------------------------------------------------------------------


def test_forecast_by_hand():
    # lambda = 0.5, n = 3, history ..., 0.03 (t-3), 0.02 (t-2), 0.01 (t-1); 0.05 is outside the window
    # h = 4/7 * 0.01^2 + 2/7 * 0.02^2 + 1/7 * 0.03^2 = (4 + 8 + 9) / 7 * 1e-4 = 3e-4
    model = EWMAVolatility(decay=0.5, window=3)
    assert model.forecast_variance(series(0.05, 0.03, 0.02, 0.01), DAY) == pytest.approx(3e-4)


def test_newest_return_has_the_largest_weight():
    # A shock of 0.03 yesterday counts more than the same shock three days ago
    model = EWMAVolatility(decay=0.5, window=3)
    recent = model.forecast_variance(series(0.0, 0.0, 0.03), DAY)  # 4/7 * 9e-4
    old = model.forecast_variance(series(0.03, 0.0, 0.0), DAY)  # 1/7 * 9e-4
    assert recent == pytest.approx(4 / 7 * 9e-4) and old == pytest.approx(1 / 7 * 9e-4)


def test_constant_variance_is_kept():
    # r^2 = 1e-4 on every day: the normalised weights give exactly 1e-4
    assert EWMAVolatility().forecast_variance(series(*([0.01, -0.01] * 125)), DAY) == pytest.approx(1e-4)


def test_mean_zero_unlike_the_baseline():
    # Constant returns of 0.01: EWMA (mean zero) forecasts r^2 = 1e-4,
    # the baseline subtracts the window mean and forecasts 0
    history = series(*([0.01] * 250))
    assert EWMAVolatility().forecast_variance(history, DAY) == pytest.approx(1e-4)
    assert HistoricalVolatility().forecast_variance(history, DAY) == pytest.approx(0.0, abs=1e-20)


# --- In the walk-forward frame --------------------------------------------------------


def test_same_forecast_days_as_the_baseline():
    returns = pd.Series(np.random.default_rng(5).normal(0.0, 0.004, 300), index=pd.bdate_range("2020-01-01", periods=300))
    ewma = walk_forward(returns, EWMAVolatility())
    baseline = walk_forward(returns, HistoricalVolatility())
    assert ewma.index.equals(baseline.index)
    assert ewma.index[0] == returns.index[250]  # first forecast for the 251st return


def test_reacts_faster_to_a_shock_than_the_baseline():
    # 260 quiet days (0.1 %), then one shock of 3 %: the day after, EWMA forecasts more than the baseline
    returns = series(*([0.001, -0.001] * 130), 0.03, 0.001)
    day_after = returns.index[-1]
    ewma = walk_forward(returns, EWMAVolatility()).loc[day_after, "variance"]
    baseline = walk_forward(returns, HistoricalVolatility()).loc[day_after, "variance"]
    # EWMA: 0.06 * 0.03^2 + 0.94 * 0.001^2 = 5.5e-5; baseline: about (249 * 0.001^2 + 0.03^2) / 249 = 4.6e-6
    assert ewma == pytest.approx(0.06 * 9e-4 + 0.94 * 1e-6, rel=1e-3)
    assert ewma > 10 * baseline


# --- Errors -------------------------------------------------------------------------


@pytest.mark.parametrize("decay", [0.0, 1.0, -0.1, 1.5, math.nan])
def test_invalid_decay(decay):
    with pytest.raises(ValueError, match="decay"):
        EWMAVolatility(decay=decay)


def test_invalid_window():
    with pytest.raises(ValueError, match="window"):
        EWMAVolatility(window=0)
