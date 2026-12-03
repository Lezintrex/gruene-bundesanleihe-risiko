"""Unit tests for climate_risk_tracker.analysis.synthetic."""

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.metrics import log_returns, volatility
from climate_risk_tracker.analysis.synthetic import random_walk


def test_same_seed_gives_same_series():
    a = random_walk("2020-01-01", "2020-12-31", annual_volatility=0.1, seed=7)
    b = random_walk("2020-01-01", "2020-12-31", annual_volatility=0.1, seed=7)
    pd.testing.assert_series_equal(a, b)


def test_other_seed_gives_other_series():
    a = random_walk("2020-01-01", "2020-12-31", annual_volatility=0.1, seed=7)
    b = random_walk("2020-01-01", "2020-12-31", annual_volatility=0.1, seed=8)
    assert not a.equals(b)


def test_series_covers_business_days_and_starts_at_start_value():
    values = random_walk("2024-01-01", "2024-01-31", annual_volatility=0.1, seed=1, start_value=50)
    assert values.index.equals(pd.bdate_range("2024-01-01", "2024-01-31"))
    assert values.iloc[0] == 50
    assert (values > 0).all()
    assert values.name == "value"


def test_zero_volatility_and_drift_gives_constant_series():
    values = random_walk("2024-01-01", "2024-03-31", annual_volatility=0.0, seed=1)
    assert (values == 100).all()


def test_volatility_is_close_to_target():
    # 20 years of business days: the estimate lies within a few percent of the target.
    values = random_walk("2000-01-01", "2019-12-31", annual_volatility=0.15, seed=3)
    assert volatility(log_returns(values)) == pytest.approx(0.15, rel=0.05)


def test_phase_adds_drift_only_inside_the_phase():
    # Without noise, a phase with drift -25.2 % p.a. lowers each log return inside it by 0.1 %.
    values = random_walk("2024-01-01", "2024-01-31", annual_volatility=0.0, seed=1, phases=[("2024-01-08", "2024-01-12", -0.252)])
    returns = log_returns(values)
    inside = (returns.index >= "2024-01-08") & (returns.index <= "2024-01-12")
    assert returns[inside].to_numpy() == pytest.approx(np.full(5, -0.001))
    assert (returns[~inside] == 0).all()


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"annual_volatility": -0.1}, "negative"),
        ({"annual_volatility": 0.1, "start_value": 0}, "positive"),
    ],
)
def test_invalid_parameters_raise(kwargs, message):
    with pytest.raises(ValueError, match=message):
        random_walk("2024-01-01", "2024-12-31", seed=1, **kwargs)


def test_needs_two_business_days():
    with pytest.raises(ValueError, match="two business days"):
        random_walk("2024-01-06", "2024-01-07", annual_volatility=0.1, seed=1)  # Saturday and Sunday
