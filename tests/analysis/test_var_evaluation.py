"""Unit tests for climate_risk_tracker.analysis.var_evaluation.

Forecasts are checked against the functions of ``risk.py`` on the window they must see;
the evaluation is checked with a small frame whose exceedances are set by hand.
"""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.baseline import PERIOD_FULL
from climate_risk_tracker.analysis.risk import historical_es, historical_var, normal_es, normal_var
from climate_risk_tracker.analysis.var_backtest import ZONE_GREEN
from climate_risk_tracker.analysis.var_evaluation import (
    LEVELS,
    METHOD_HISTORICAL,
    METHOD_NORMAL,
    METHODS,
    PERIOD_PAIR,
    backtest_tables,
    evaluate,
    var_es_forecasts,
)


def random_returns(n: int, *, end: str = "2024-11-29", seed: int = 7) -> pd.Series:
    """Normal returns with 0.4 % daily volatility on business days ending on ``end``."""
    values = np.random.default_rng(seed).normal(0.0, 0.004, size=n)
    return pd.Series(values, index=pd.bdate_range(end=end, periods=n))


@pytest.fixture(scope="module")
def returns():
    return random_returns(400)


@pytest.fixture(scope="module")
def forecasts(returns):
    return var_es_forecasts(returns)


# --- var_es_forecasts -------------------------------------------------------------------


def test_forecasts_for_every_method_and_level(forecasts, returns):
    assert set(forecasts) == {(m, a) for m in METHODS for a in LEVELS}
    for frame in forecasts.values():
        assert list(frame.columns) == ["log_return", "var", "es"]
        assert frame.index[0] == returns.index[250]  # first forecast for the 251st return
        assert len(frame) == 150
        assert not frame.isna().any().any()
        pd.testing.assert_series_equal(frame["log_return"], returns.iloc[250:], check_names=False, check_freq=False)


@pytest.mark.parametrize("position", [250, 251, 399])
@pytest.mark.parametrize("level", LEVELS)
def test_historical_forecast_uses_the_250_returns_before_t(forecasts, returns, position, level):
    window = returns.iloc[position - 250 : position]
    t = returns.index[position]
    assert forecasts[METHOD_HISTORICAL, level].loc[t, "var"] == pytest.approx(historical_var(window, level))
    assert forecasts[METHOD_HISTORICAL, level].loc[t, "es"] == pytest.approx(historical_es(window, level))


@pytest.mark.parametrize("position", [250, 399])
@pytest.mark.parametrize("level", LEVELS)
def test_normal_forecast_uses_the_baseline_sigma(forecasts, returns, position, level):
    sigma = returns.iloc[position - 250 : position].std(ddof=1)
    t = returns.index[position]
    assert forecasts[METHOD_NORMAL, level].loc[t, "var"] == pytest.approx(normal_var(sigma, level))
    assert forecasts[METHOD_NORMAL, level].loc[t, "es"] == pytest.approx(normal_es(sigma, level))


@pytest.mark.parametrize("cut", [250, 300, 398])
def test_changing_returns_from_t_keeps_forecasts_up_to_t(returns, cut):
    changed = returns.copy()
    changed.iloc[cut:] = changed.iloc[cut:] * 10 - 0.02
    before, after = var_es_forecasts(returns), var_es_forecasts(changed)
    t = returns.index[cut]
    for key in before:
        pd.testing.assert_frame_equal(before[key].loc[:t, ["var", "es"]], after[key].loc[:t, ["var", "es"]])


# --- evaluate -----------------------------------------------------------------------------


def frame_by_hand() -> pd.DataFrame:
    # 20 days, VaR 0.02 and ES 0.03 every day; losses above 0.02 on days 3 (0.04) and 10 (0.025)
    index = pd.bdate_range("2024-01-01", periods=20)
    returns = pd.Series(0.001, index=index)
    returns.iloc[3], returns.iloc[10] = -0.04, -0.025
    return pd.DataFrame({"log_return": returns, "var": 0.02, "es": 0.03})


def test_evaluate_by_hand():
    result = evaluate(frame_by_hand(), 0.90)
    assert (result["days"], result["observed"], result["es_days"]) == (20, 2, 2)
    assert result["expected"] == pytest.approx(2.0)
    assert result["rate"] == pytest.approx(0.10)
    # Rate equals 1 - alpha: Kupiec LR = 0
    assert result["kupiec_lr"] == pytest.approx(0.0, abs=1e-12)
    # Mean loss on the two days = (0.04 + 0.025) / 2 = 0.0325; mean ES forecast = 0.03
    assert result["mean_loss"] == pytest.approx(0.0325)
    assert result["mean_es"] == pytest.approx(0.03)
    assert (result["start"], result["end"]) == (frame_by_hand().index[0], frame_by_hand().index[-1])


def test_evaluate_without_exceedances():
    frame = frame_by_hand()
    frame["log_return"] = 0.001
    result = evaluate(frame, 0.90)
    assert result["observed"] == 0
    assert result["independence_lr"] is None
    assert math.isnan(result["mean_loss"]) and math.isnan(result["mean_es"])


def test_evaluate_rejects_empty_frame():
    with pytest.raises(ValueError, match="no backtest day"):
        evaluate(frame_by_hand().iloc[:0], 0.90)


# --- backtest_tables ----------------------------------------------------------------------


@pytest.fixture(scope="module")
def tables():
    series = {"Referenz": random_returns(700, seed=1), "Paar": random_returns(520, seed=2), "Zwilling": random_returns(524, seed=3)}
    return series, *backtest_tables(series, reference="Referenz", pair="Paar")


def test_table_rows_in_order(tables):
    _, table, _ = tables
    expected = [("Referenz", PERIOD_FULL), ("Referenz", PERIOD_PAIR), ("Paar", PERIOD_FULL), ("Zwilling", PERIOD_FULL)]
    blocks = list(dict.fromkeys(zip(table["series"], table["period"], strict=True)))
    assert blocks == expected
    assert len(table) == len(expected) * len(METHODS) * len(LEVELS)


def test_reference_on_pair_period_uses_the_pair_days(tables):
    series, table, _ = tables
    pair_days = series["Paar"].index[250:]
    restricted = table[(table["series"] == "Referenz") & (table["period"] == PERIOD_PAIR)]
    assert (restricted["start"] == pair_days[0]).all()
    assert (restricted["end"] == pair_days[-1]).all()
    assert (restricted["days"] == 270).all()


def test_reference_on_pair_period_equals_cut_of_full_forecasts(tables):
    series, table, _ = tables
    pair_days = series["Paar"].index[250:]
    full = var_es_forecasts(series["Referenz"])[METHOD_NORMAL, 0.99]
    expected = evaluate(full.loc[pair_days[0] : pair_days[-1]], 0.99)
    row = table[(table["series"] == "Referenz") & (table["period"] == PERIOD_PAIR) & (table["method"] == METHOD_NORMAL) & (table["level"] == 0.99)]
    assert row["observed"].iloc[0] == expected["observed"]
    assert row["kupiec_lr"].iloc[0] == pytest.approx(expected["kupiec_lr"])


def test_traffic_lights_over_the_last_250_days(tables):
    series, _, lights = tables
    assert list(zip(lights["series"], lights["method"], strict=True)) == [(s, m) for s in series for m in METHODS]
    for row in lights.itertuples(index=False):
        days = series[row.series].index
        assert row.end == days[-1]
        assert row.start == days[-250]
        assert 0 <= row.exceedances <= 250
    assert set(lights["zone"]) <= {ZONE_GREEN, "gelb", "rot"}


def test_unknown_reference_or_pair():
    series = {"Referenz": random_returns(300)}
    with pytest.raises(KeyError, match="Paar"):
        backtest_tables(series, reference="Referenz", pair="Paar")
