"""Unit tests for climate_risk_tracker.analysis.backtest.

Every expected value is calculated by hand; the calculation is written next to it.
``MODELS`` lists every volatility model of the project. The tests in the section
"No look-ahead" run for each of them: EWMA (#47) and GARCH (#48) only add an entry.
"""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.backtest import ESTIMATION_WINDOW, HistoricalVolatility, walk_forward
from climate_risk_tracker.analysis.volatility_models import EWMAVolatility, GARCHVolatility

MODELS = {
    "baseline": HistoricalVolatility,
    "ewma": EWMAVolatility,
    "garch": GARCHVolatility,
}
"""Model factories by name; each call returns a fresh model (models may keep state)."""


def series(*values: float, start: str = "2024-01-01") -> pd.Series:
    """Returns on consecutive business days."""
    return pd.Series(values, index=pd.bdate_range(start, periods=len(values)), dtype="float64")


def random_returns(n: int, seed: int = 13) -> pd.Series:
    """Normal returns with 0.4 % daily volatility on business days."""
    values = np.random.default_rng(seed).normal(0.0, 0.004, size=n)
    return pd.Series(values, index=pd.bdate_range("2020-01-01", periods=n))


def clustered_returns(n: int, seed: int = 13) -> pd.Series:
    """GARCH(1,1) returns (alpha 0.10, beta 0.85, 0.4 % daily volatility) on business days.

    Volatility clusters, so a fitted GARCH reacts to the last return; with the independent
    ``random_returns`` it estimates alpha close to zero and ignores a changed return.
    """
    rng = np.random.default_rng(seed)
    alpha, beta, variance = 0.10, 0.85, 0.004**2
    omega = variance * (1 - alpha - beta)
    values = np.empty(n)
    for i in range(n):
        values[i] = math.sqrt(variance) * rng.standard_normal()
        variance = omega + alpha * values[i] ** 2 + beta * variance
    return pd.Series(values, index=pd.bdate_range("2020-01-01", periods=n))


class Recorder:
    """Fake model that remembers what the frame hands it and forecasts 1.0."""

    def __init__(self, min_history: int) -> None:
        self.min_history = min_history
        self.calls: list[tuple[pd.Series, pd.Timestamp]] = []

    def forecast_variance(self, history: pd.Series, date: pd.Timestamp) -> float:
        self.calls.append((history.copy(), date))
        return 1.0


class Constant:
    """Fake model that always forecasts ``variance``."""

    min_history = 2

    def __init__(self, variance: float) -> None:
        self.variance = variance

    def forecast_variance(self, history: pd.Series, date: pd.Timestamp) -> float:
        return self.variance


# --- Frame: what a model gets ----------------------------------------------------


def test_model_gets_all_returns_up_to_the_day_before():
    returns = series(0.01, 0.02, 0.03, 0.04, 0.05)
    model = Recorder(min_history=2)
    walk_forward(returns, model)
    # Forecasts for positions 2, 3, 4; history = positions 0 .. i-1, date = date of position i
    assert [date for _, date in model.calls] == list(returns.index[2:])
    for position, (history, date) in enumerate(model.calls, start=2):
        pd.testing.assert_series_equal(history, returns.iloc[:position])
        assert history.index[-1] < date


def test_result_columns_and_values():
    returns = series(0.01, 0.02, 0.03, 0.04)
    result = walk_forward(returns, Constant(0.0004))
    assert list(result.columns) == ["log_return", "variance", "sigma"]
    assert result.index.name == "date"
    assert list(result.index) == list(returns.index[2:])
    assert list(result["log_return"]) == [0.03, 0.04]
    # sigma = sqrt(0.0004) = 0.02
    assert list(result["sigma"]) == pytest.approx([0.02, 0.02])


# --- Baseline ---------------------------------------------------------------------


def test_baseline_by_hand_with_window_3():
    # Window 3, returns 0.01, -0.01, 0.03, 0.01, -0.02, 0.00
    # t = 4th return:  window (0.01, -0.01, 0.03), mean 0.01, deviations 0, -0.02, 0.02 -> (0 + 4 + 4) e-4 / 2 = 4e-4
    # t = 5th return:  window (-0.01, 0.03, 0.01), mean 0.01, deviations -0.02, 0.02, 0 -> 4e-4
    # t = 6th return:  window (0.03, 0.01, -0.02), mean 0.02/3, deviations 7, 1, -8 in units of 1/300
    #                  -> (49 + 1 + 64) / 90000 / 2 = 57 / 90000 = 0.0019 / 3
    returns = series(0.01, -0.01, 0.03, 0.01, -0.02, 0.00)
    result = walk_forward(returns, HistoricalVolatility(window=3))
    assert list(result["variance"]) == pytest.approx([4e-4, 4e-4, 0.0019 / 3])
    assert result["sigma"].iloc[0] == pytest.approx(0.02)


def test_baseline_first_forecast_is_for_the_251st_return():
    returns = random_returns(300)
    result = walk_forward(returns, HistoricalVolatility())
    assert ESTIMATION_WINDOW == 250
    assert result.index[0] == returns.index[250]
    assert len(result) == 300 - 250


def test_baseline_matches_rolling_variance_of_the_previous_window():
    # Forecast for t = sample variance of t-250 .. t-1 = rolling(250).var() shifted by one day
    returns = random_returns(400)
    result = walk_forward(returns, HistoricalVolatility())
    expected = returns.rolling(250).var(ddof=1).shift(1).iloc[250:]
    np.testing.assert_allclose(result["variance"].to_numpy(), expected.to_numpy(), rtol=1e-12)


@pytest.mark.parametrize("window", [0, 1])
def test_baseline_rejects_window_below_2(window):
    with pytest.raises(ValueError, match="window"):
        HistoricalVolatility(window=window)


# --- Restriction to a period ----------------------------------------------------------


def test_restricted_period_equals_cut_of_full_run():
    returns = random_returns(400)
    full = walk_forward(returns, HistoricalVolatility())
    start, end = returns.index[300], returns.index[350]
    restricted = walk_forward(returns, HistoricalVolatility(), start=start, end=end)
    pd.testing.assert_frame_equal(restricted, full.loc[start:end])
    assert len(restricted) == 51


def test_estimation_window_may_lie_before_start():
    # Evaluation starts at position 260; its window, positions 10..259, lies before the start
    returns = random_returns(300)
    start = returns.index[260]
    result = walk_forward(returns, HistoricalVolatility(), start=start)
    assert result.index[0] == start
    assert result["variance"].iloc[0] == pytest.approx(returns.iloc[10:260].var(ddof=1))


def test_start_before_first_forecast_begins_at_first_forecast():
    returns = random_returns(300)
    result = walk_forward(returns, HistoricalVolatility(), start="2000-01-01")
    assert result.index[0] == returns.index[250]


def test_start_and_end_accept_strings():
    returns = series(0.01, 0.02, 0.03, 0.04, 0.05)  # 01.01. to 05.01.2024
    result = walk_forward(returns, Constant(1.0), start="2024-01-04", end="2024-01-04")
    assert list(result.index) == [pd.Timestamp("2024-01-04")]


class Gaps:
    """Fake model without a forecast (None) on the given positions, else 1.0."""

    min_history = 2

    def __init__(self, *gaps: int) -> None:
        self.gaps = set(gaps)

    def forecast_variance(self, history: pd.Series, date: pd.Timestamp) -> float | None:
        return None if len(history) in self.gaps else 1.0


def test_days_without_forecast_are_left_out():
    # Positions 2 to 5 get a forecast except 3 and 4: the result holds the days of 2 and 5
    returns = series(0.01, 0.02, 0.03, 0.04, 0.05, 0.06)
    result = walk_forward(returns, Gaps(3, 4))
    assert list(result.index) == [returns.index[2], returns.index[5]]
    assert result["log_return"].tolist() == [0.03, 0.06]


def test_model_without_any_forecast():
    with pytest.raises(ValueError, match="no forecast"):
        walk_forward(series(0.01, 0.02, 0.03, 0.04), Gaps(2, 3))


# --- No look-ahead (for every model in MODELS) ----------------------------------------


@pytest.mark.parametrize("make_model", MODELS.values(), ids=MODELS.keys())
@pytest.mark.parametrize("offset", [0, 1, 150, 348])
def test_changing_returns_from_t_keeps_forecasts_up_to_t(make_model, offset):
    # Returns from position `cut` on are replaced; forecasts up to and including that day must stay,
    # the forecast for the next day must change (otherwise the test could not fail).
    # `cut` counts from the first forecast, so every model is tested on its own first days
    # (baseline and EWMA: positions 250, 251, 400, 598 of 600; GARCH: 500, 501, 650, 848 of 850).
    first = make_model().min_history
    cut = first + offset
    returns = clustered_returns(first + 350)
    changed = returns.copy()
    changed.iloc[cut:] = changed.iloc[cut:] * 10 + 0.01
    before = walk_forward(returns, make_model())
    after = walk_forward(changed, make_model())
    t = returns.index[cut]
    pd.testing.assert_series_equal(before.loc[:t, "variance"], after.loc[:t, "variance"])
    next_day = returns.index[cut + 1]
    assert before.loc[next_day, "variance"] != after.loc[next_day, "variance"]


# --- Errors -------------------------------------------------------------------------


def test_too_few_returns():
    with pytest.raises(ValueError, match="more than 250"):
        walk_forward(random_returns(250), HistoricalVolatility())


def test_start_after_end():
    with pytest.raises(ValueError, match="after end"):
        walk_forward(random_returns(300), HistoricalVolatility(), start="2020-12-01", end="2020-11-01")


def test_period_without_forecast_day():
    # Business days from 01.01.2020: the 251st return falls in December 2020; January 2020 has no forecast
    with pytest.raises(ValueError, match="no forecast day"):
        walk_forward(random_returns(300), HistoricalVolatility(), start="2020-01-01", end="2020-01-31")


@pytest.mark.parametrize("variance", [-1e-6, math.nan, math.inf])
def test_invalid_forecast_from_model(variance):
    with pytest.raises(ValueError, match="variance"):
        walk_forward(series(0.01, 0.02, 0.03), Constant(variance))


def test_returns_without_date_index():
    with pytest.raises(TypeError, match="DatetimeIndex"):
        walk_forward(pd.Series([0.01, 0.02, 0.03]), Constant(1.0))


@pytest.mark.parametrize(
    "returns",
    [
        pd.Series([0.01, math.nan, 0.03], index=pd.bdate_range("2024-01-01", periods=3)),
        pd.Series([0.01, 0.02, 0.03], index=pd.to_datetime(["2024-01-03", "2024-01-02", "2024-01-04"])),
        pd.Series([0.01, 0.02, 0.03], index=pd.to_datetime(["2024-01-02", "2024-01-02", "2024-01-04"])),
    ],
    ids=["nan", "not-ascending", "duplicate"],
)
def test_invalid_returns(returns):
    with pytest.raises(ValueError, match="returns"):
        walk_forward(returns, Constant(1.0))
