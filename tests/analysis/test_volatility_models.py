"""Unit tests for climate_risk_tracker.analysis.volatility_models.

Every expected value is calculated by hand; the calculation is written next to it.
The look-ahead tests for EWMA and GARCH run in test_backtest.py (entries in MODELS).
The GARCH tests replace the estimation by ``Scripted`` wherever the daily update, the
schedule or the handling of problem estimates is tested; only the tests in the section
"GARCH: estimation with arch" call ``arch``.
"""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.backtest import ESTIMATION_WINDOW, HistoricalVolatility, walk_forward
from climate_risk_tracker.analysis.volatility_models import (
    EWMA_DECAY,
    GARCH_MIN_HISTORY,
    EWMAVolatility,
    GarchEstimate,
    GARCHVolatility,
    estimate_garch,
)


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


# --- GARCH: helpers -------------------------------------------------------------------


def simulate_garch(n: int, alpha: float, beta: float, sigma: float, seed: int) -> pd.Series:
    """GARCH(1,1) returns with mean zero and long-run daily volatility ``sigma`` on business days."""
    rng = np.random.default_rng(seed)
    omega = sigma**2 * (1 - alpha - beta)
    variance = sigma**2
    values = np.empty(n)
    for i in range(n):
        values[i] = math.sqrt(variance) * rng.standard_normal()
        variance = omega + alpha * values[i] ** 2 + beta * variance
    return pd.Series(values, index=pd.bdate_range("2000-01-03", periods=n))


def estimate(omega=1e-6, alpha=0.1, beta=0.8, last_variance=4e-6, converged=True) -> GarchEstimate:
    return GarchEstimate(omega=omega, alpha=alpha, beta=beta, last_variance=last_variance, converged=converged)


FAILED = estimate(omega=9.0, alpha=0.5, beta=0.5, last_variance=9.0, converged=False)
"""Non-converged estimate with absurd values: any forecast that used them would show."""


class Scripted:
    """Replaces ``estimate_garch``: gives the estimates in order and keeps the histories it got."""

    def __init__(self, *estimates: GarchEstimate) -> None:
        self.estimates = list(estimates)
        self.histories: list[pd.Series] = []

    def __call__(self, history: pd.Series) -> GarchEstimate:
        self.histories.append(history)
        return self.estimates[len(self.histories) - 1]


def january_to_february(*values: float) -> pd.Series:
    """Returns on business days from Wed 24.01.2024: 24., 25., 26., 29., 30., 31.01., 01.02., 02.02., ..."""
    return pd.Series(values, index=pd.bdate_range("2024-01-24", periods=len(values)), dtype="float64")


# --- GARCH: parameters ----------------------------------------------------------------


def test_garch_defaults():
    model = GARCHVolatility()
    assert model.min_history == GARCH_MIN_HISTORY == 500
    assert model.days_without_forecast == 0
    assert model.estimates().empty


def test_garch_invalid_min_history():
    with pytest.raises(ValueError, match="min_history"):
        GARCHVolatility(min_history=1)


@pytest.mark.parametrize(
    ("alpha", "beta", "boundary"),
    [
        (0.0009, 0.9, True),  # alpha < 0.001
        (0.05, 0.9495, True),  # alpha + beta = 0.9995 > 0.999
        (0.001, 0.998, False),  # both limits exactly met: 0.001 and 0.999 are not boundary
        (0.05, 0.93, False),
    ],
)
def test_garch_boundary_solution(alpha, beta, boundary):
    assert estimate(alpha=alpha, beta=beta).boundary is boundary


# --- GARCH: daily update --------------------------------------------------------------


def test_garch_daily_update_by_hand():
    # omega 1e-6, alpha 0.1, beta 0.8, last variance in the window 4e-6; all days in January
    # 29.01. (estimate): h = 1e-6 + 0.1 * 0.01^2 + 0.8 * 4e-6 = 1e-6 + 1e-5 + 3.2e-6 = 1.42e-5
    # 30.01. (update):   h = 1e-6 + 0.1 * 0.02^2 + 0.8 * 1.42e-5 = 1e-6 + 4e-5 + 1.136e-5 = 5.236e-5
    # 31.01. (update):   h = 1e-6 + 0.1 * 0 + 0.8 * 5.236e-5 = 4.2888e-5
    returns = january_to_february(0.03, 0.05, 0.01, -0.02, 0.0, 0.04)
    result = walk_forward(returns, GARCHVolatility(min_history=3, estimator=Scripted(estimate())))
    assert result["variance"].tolist() == pytest.approx([1.42e-5, 5.236e-5, 4.2888e-5])


def test_garch_estimates_first_and_on_first_trading_day_of_month():
    # min_history 3: first estimate for 29.01. on the returns of 24. to 26.01., the next for
    # 01.02. (previous trading day 31.01. is in January) on the returns up to 31.01.; none on 02.02.
    returns = january_to_february(*([0.01] * 8))
    scripted = Scripted(estimate(), estimate())
    model = GARCHVolatility(min_history=3, estimator=scripted)
    walk_forward(returns, model)
    assert model.estimates()["date"].tolist() == [pd.Timestamp("2024-01-29"), pd.Timestamp("2024-02-01")]
    assert [h.index[-1] for h in scripted.histories] == [pd.Timestamp("2024-01-26"), pd.Timestamp("2024-01-31")]
    assert [len(h) for h in scripted.histories] == [3, 6]  # expanding window (G1)


def test_garch_new_estimate_restarts_from_its_own_last_variance():
    # 01.02. with the second estimate (omega 2e-6, alpha 0.2, beta 0.7, last variance 1e-5):
    # h = 2e-6 + 0.2 * 0.01^2 + 0.7 * 1e-5 = 2e-6 + 2e-5 + 7e-6 = 2.9e-5, whatever the first estimate gave
    returns = january_to_february(*([0.01] * 7))
    second = estimate(omega=2e-6, alpha=0.2, beta=0.7, last_variance=1e-5)
    result = walk_forward(returns, GARCHVolatility(min_history=3, estimator=Scripted(estimate(), second)))
    assert result.loc["2024-02-01", "variance"] == pytest.approx(2.9e-5)


def test_garch_estimates_table():
    model = GARCHVolatility(min_history=3, estimator=Scripted(estimate(omega=2.5e-6, alpha=0.05, beta=0.93)))
    walk_forward(january_to_february(*([0.01] * 4)), model)
    row = model.estimates().iloc[0]
    # omega in percent^2: 2.5e-6 * 100^2 = 0.025
    assert row["omega_pct2"] == pytest.approx(0.025)
    assert (row["returns"], row["alpha"], row["beta"]) == (3, 0.05, 0.93)
    assert row["persistence"] == pytest.approx(0.98)
    assert (row["converged"], row["boundary"], row["used"]) == (True, False, True)


# --- GARCH: problem estimates (G4) ----------------------------------------------------


def test_garch_keeps_last_converged_parameters():
    # 01.02.: the estimate fails, so the update goes on with the first parameters:
    # 29.01.: 1e-6 + 0.1 * 1e-4 + 0.8 * 4e-6 = 1.42e-5; 30.01.: 1e-6 + 1e-5 + 0.8 * 1.42e-5 = 2.236e-5
    # 31.01.: 1e-6 + 1e-5 + 0.8 * 2.236e-5 = 2.8888e-5; 01.02.: 1e-6 + 1e-5 + 0.8 * 2.8888e-5 = 3.41104e-5
    returns = january_to_february(*([0.01] * 7))
    model = GARCHVolatility(min_history=3, estimator=Scripted(estimate(), FAILED))
    result = walk_forward(returns, model)
    assert result["variance"].tolist() == pytest.approx([1.42e-5, 2.236e-5, 2.8888e-5, 3.41104e-5])
    table = model.estimates()
    assert table["converged"].tolist() == [True, False]
    assert table["used"].tolist() == [True, False]


def test_garch_no_forecast_before_first_converged_estimate():
    # The first estimate (29.01.) fails: no forecast for 29., 30., 31.01.; the frame leaves them out.
    # 01.02. converges: h = 1e-6 + 0.1 * 0.01^2 + 0.8 * 4e-6 = 1.42e-5
    returns = january_to_february(*([0.01] * 8))
    model = GARCHVolatility(min_history=3, estimator=Scripted(FAILED, estimate()))
    result = walk_forward(returns, model)
    assert list(result.index) == [pd.Timestamp("2024-02-01"), pd.Timestamp("2024-02-02")]
    assert result.loc["2024-02-01", "variance"] == pytest.approx(1.42e-5)
    assert model.days_without_forecast == 3


def test_garch_boundary_solution_is_used():
    # alpha 0, beta 0.9995: boundary, but converged, so it is used and counted, not replaced.
    # h = 1e-6 + 0 + 0.9995 * 4e-6 = 4.998e-6
    returns = january_to_february(*([0.01] * 4))
    model = GARCHVolatility(min_history=3, estimator=Scripted(estimate(alpha=0.0, beta=0.9995)))
    result = walk_forward(returns, model)
    assert result["variance"].iloc[0] == pytest.approx(4.998e-6)
    assert model.estimates()[["boundary", "used"]].iloc[0].tolist() == [True, True]


# --- GARCH: state between days --------------------------------------------------------


def test_garch_second_run_needs_a_fresh_model():
    returns = january_to_february(*([0.01] * 4))
    model = GARCHVolatility(min_history=3, estimator=Scripted(estimate(), estimate()))
    walk_forward(returns, model)
    with pytest.raises(ValueError, match="fresh model"):
        walk_forward(returns, model)


def test_garch_first_call_must_be_the_first_forecast():
    returns = january_to_february(*([0.01] * 5))
    model = GARCHVolatility(min_history=3, estimator=Scripted(estimate()))
    with pytest.raises(ValueError, match="first call"):
        model.forecast_variance(returns.iloc[:4], returns.index[4])


def test_garch_skipped_day():
    # Forecast for 29.01., then straight to 31.01.: the update for 30.01. would be missing
    returns = january_to_february(*([0.01] * 6))
    model = GARCHVolatility(min_history=3, estimator=Scripted(estimate()))
    model.forecast_variance(returns.iloc[:3], returns.index[3])
    with pytest.raises(ValueError, match="expected the history to end"):
        model.forecast_variance(returns.iloc[:5], returns.index[5])


# --- GARCH: estimation with arch ------------------------------------------------------


def test_estimate_garch_recovers_simulated_parameters():
    # 3,000 returns, alpha 0.05, beta 0.93, long-run volatility 0.4 % per day.
    # Tolerances fixed in advance from 100 simulated paths (seeds 0 to 99): alpha within
    # 0.03 in all of them, alpha + beta within 0.03 and the long-run volatility within 10 %
    # in at least 97.5 %. The fixed seed only makes the test repeatable.
    result = estimate_garch(simulate_garch(3_000, alpha=0.05, beta=0.93, sigma=0.004, seed=42))
    assert result.converged
    assert result.alpha == pytest.approx(0.05, abs=0.03)
    assert result.persistence == pytest.approx(0.98, abs=0.03)
    # omega comes back on the return scale: sqrt(omega / (1 - alpha - beta)) is the daily volatility
    assert math.sqrt(result.omega / (1 - result.persistence)) == pytest.approx(0.004, rel=0.10)
    assert result.last_variance > 0


def test_estimate_garch_gives_the_same_shape_for_scaled_returns():
    # G7: alpha and beta do not depend on the scale, omega scales with its square.
    # Returns times 10 must give the same alpha and beta and 100 times omega (up to the optimiser).
    returns = simulate_garch(1_000, alpha=0.08, beta=0.9, sigma=0.004, seed=7)
    small, large = estimate_garch(returns), estimate_garch(returns * 10)
    assert large.alpha == pytest.approx(small.alpha, abs=1e-3)
    assert large.beta == pytest.approx(small.beta, abs=1e-3)
    assert large.omega == pytest.approx(100 * small.omega, rel=0.02)


def test_garch_in_the_walk_forward_frame():
    # 700 returns: first estimate after 500 returns, first forecast for the 501st (G1)
    returns = simulate_garch(700, alpha=0.08, beta=0.9, sigma=0.004, seed=3)
    model = GARCHVolatility()
    result = walk_forward(returns, model)
    assert result.index[0] == returns.index[500]
    assert len(result) == 200 and (result["variance"] > 0).all()
    # One estimate on the first forecast day plus one on every later first trading day of a month
    months = result.index.to_period("M")
    month_starts = int((months[1:] != months[:-1]).sum())
    assert len(model.estimates()) == 1 + month_starts
    assert model.days_without_forecast == 0
