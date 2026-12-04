"""Unit tests for climate_risk_tracker.analysis.var_backtest.

Every expected value is calculated by hand; the formula with the counts is written next to it.
Reference: the 5 % critical values of chi-squared are 3.841459 (1 df) and 5.991465 (2 df).
"""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.var_backtest import (
    SIGNIFICANCE,
    ZONE_GREEN,
    ZONE_RED,
    ZONE_YELLOW,
    LikelihoodRatio,
    christoffersen,
    exceedances,
    kupiec,
    traffic_light,
    var_backtest,
)


def hits_at(n: int, *positions: int) -> pd.Series:
    """n days without exceedance except at ``positions`` (0-based)."""
    values = np.zeros(n, dtype=bool)
    values[list(positions)] = True
    return pd.Series(values, index=pd.bdate_range("2024-01-01", periods=n))


# --- exceedances ----------------------------------------------------------------------


def test_exceedance_only_if_loss_above_var():
    # VaR 0.02 each day. Returns -3 %, -2 %, +5 %, -2.5 %  ->  losses 0.03, 0.02, -0.05, 0.025
    # 0.03 > 0.02 yes; 0.02 > 0.02 no (equal); -0.05 no; 0.025 yes
    index = pd.bdate_range("2024-01-01", periods=4)
    returns = pd.Series([-0.03, -0.02, 0.05, -0.025], index=index)
    var = pd.Series(0.02, index=index)
    assert list(exceedances(returns, var)) == [True, False, False, True]


def test_exceedances_need_the_same_index():
    returns = pd.Series([0.01, 0.02], index=pd.bdate_range("2024-01-01", periods=2))
    var = pd.Series([0.01, 0.02], index=pd.bdate_range("2024-01-02", periods=2))
    with pytest.raises(ValueError, match="same index"):
        exceedances(returns, var)


@pytest.mark.parametrize("bad", [math.nan, math.inf])
def test_exceedances_reject_missing_values(bad):
    index = pd.bdate_range("2024-01-01", periods=2)
    with pytest.raises(ValueError, match="var"):
        exceedances(pd.Series([0.01, 0.02], index=index), pd.Series([0.01, bad], index=index))


# --- p-values ---------------------------------------------------------------------------


def test_rejected_below_significance_only():
    # Rejected if p < 0.05; p = 0.05 exactly is not rejected
    assert SIGNIFICANCE == 0.05
    assert LikelihoodRatio(3.9, 0.0499).rejected is True
    assert LikelihoodRatio(3.8, 0.05).rejected is False
    assert LikelihoodRatio(None, None).rejected is None


# --- kupiec -------------------------------------------------------------------------------


def test_kupiec_rate_as_expected_gives_zero():
    # n = 100, alpha = 0.95, x = 5: pi = 0.05 = p -> both terms equal, LR = 0, p-value = 1
    result = kupiec(hits_at(100, 10, 30, 50, 70, 90), 0.95)
    assert result.lr == pytest.approx(0.0, abs=1e-12)
    assert result.p_value == pytest.approx(1.0)


def test_kupiec_without_exceedances():
    # n = 100, x = 0: LR = -2 * 100 * ln(0.95) + 2 * (100 * ln 1 + 0 * ln 0) = 10.2587; p = erfc(sqrt(5.1293)) = 0.00136
    result = kupiec(hits_at(100), 0.95)
    assert result.lr == pytest.approx(10.258659, abs=1e-6)
    assert result.p_value == pytest.approx(0.0013604, abs=1e-7)
    assert result.rejected is True


def test_kupiec_ten_of_hundred():
    # n = 100, x = 10, p = 0.05, pi = 0.10
    # LR = -2 (90 ln 0.95 + 10 ln 0.05) + 2 (90 ln 0.90 + 10 ln 0.10) = 4.1308; p = 0.0421 < 0.05
    result = kupiec(hits_at(100, *range(0, 100, 10)), 0.95)
    assert result.lr == pytest.approx(4.130844, abs=1e-6)
    assert result.p_value == pytest.approx(0.042108, abs=1e-6)
    assert result.rejected is True


def test_kupiec_all_days_exceedances():
    # n = x = 4, p = 0.05: LR = -2 * 4 ln 0.05 + 2 * (0 * ln 0 + 4 ln 1) = -8 ln 0.05 = 23.966
    result = kupiec(hits_at(4, 0, 1, 2, 3), 0.95)
    assert result.lr == pytest.approx(-8 * math.log(0.05))


@pytest.mark.parametrize("level", [0.0, 1.0, math.nan])
def test_kupiec_rejects_invalid_level(level):
    with pytest.raises(ValueError, match="level"):
        kupiec(hits_at(10, 1), level)


def test_kupiec_rejects_non_boolean_hits():
    with pytest.raises(ValueError, match="boolean"):
        kupiec(pd.Series([0.0, 1.0]), 0.95)


# --- christoffersen ---------------------------------------------------------------------


def test_christoffersen_by_hand():
    # 20 days, exceedances at positions 3, 4, 10; alpha = 0.90
    # Transitions: n00 = 14, n01 = 2, n10 = 2, n11 = 1 (19 in total)
    # pi01 = 2/16, pi11 = 1/3, pi = 3/19
    hits = hits_at(20, 3, 4, 10)
    lr_ind = -2 * (16 * math.log(16 / 19) + 3 * math.log(3 / 19)) + 2 * (
        14 * math.log(14 / 16) + 2 * math.log(2 / 16) + 2 * math.log(2 / 3) + 1 * math.log(1 / 3)
    )
    # Kupiec: n = 20, x = 3, p = 0.10, pi = 0.15
    lr_uc = -2 * (17 * math.log(0.9) + 3 * math.log(0.1)) + 2 * (17 * math.log(0.85) + 3 * math.log(0.15))
    independence, conditional = christoffersen(hits, 0.90)
    assert independence.lr == pytest.approx(lr_ind)
    assert independence.p_value == pytest.approx(math.erfc(math.sqrt(lr_ind / 2)))
    assert conditional.lr == pytest.approx(lr_uc + lr_ind)
    assert conditional.p_value == pytest.approx(math.exp(-(lr_uc + lr_ind) / 2))


def test_christoffersen_clustered_exceedances_are_rejected():
    # 250 days, alpha = 0.99, five exceedances in a row (days 100 to 104): expected 2.5
    # Kupiec does not reject the rate; independence clearly rejects the clustering
    hits = hits_at(250, 100, 101, 102, 103, 104)
    independence, conditional = christoffersen(hits, 0.99)
    assert kupiec(hits, 0.99).rejected is False
    assert independence.rejected is True
    assert conditional.rejected is True


def test_christoffersen_spread_exceedances_are_not_rejected():
    # Five exceedances 50 days apart: n11 = 0 -> 0 * ln 0 = 0 in the unrestricted term
    independence, _ = christoffersen(hits_at(250, 25, 75, 125, 175, 225), 0.99)
    assert independence.lr is not None
    assert independence.rejected is False


@pytest.mark.parametrize(
    "hits",
    [hits_at(50), hits_at(50, 49), hits_at(3, 0, 1, 2)],
    ids=["no-exceedance", "only-last-day", "only-exceedances"],
)
def test_christoffersen_not_computable(hits):
    independence, conditional = christoffersen(hits, 0.99)
    assert independence == LikelihoodRatio(None, None)
    assert conditional == LikelihoodRatio(None, None)
    assert independence.rejected is None


def test_christoffersen_needs_two_days():
    with pytest.raises(ValueError, match="two days"):
        christoffersen(hits_at(1), 0.99)


# --- var_backtest ---------------------------------------------------------------------


def test_var_backtest_summary():
    # 100 days, VaR 0.02, losses above 0.02 on 10 days (every 10th) -> as in test_kupiec_ten_of_hundred
    index = pd.bdate_range("2024-01-01", periods=100)
    returns = pd.Series(0.001, index=index)
    returns.iloc[::10] = -0.03
    result = var_backtest(returns, pd.Series(0.02, index=index), 0.95)
    assert (result.days, result.observed) == (100, 10)
    assert result.expected == pytest.approx(5.0)
    assert result.rate == pytest.approx(0.10)
    assert result.kupiec.lr == pytest.approx(4.130844, abs=1e-6)
    assert result.independence == christoffersen(hits_at(100, *range(0, 100, 10)), 0.95)[0]


# --- traffic_light ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("count", "zone"),
    [(0, ZONE_GREEN), (4, ZONE_GREEN), (5, ZONE_YELLOW), (9, ZONE_YELLOW), (10, ZONE_RED)],
)
def test_traffic_light_limits(count, zone):
    assert traffic_light(hits_at(250, *range(count))) == (count, zone)


def test_traffic_light_counts_only_the_last_250_days():
    # 300 days: 20 exceedances in the first 50 days do not count, 3 in the last 250 do
    hits = hits_at(300, *range(20), 100, 200, 299)
    assert traffic_light(hits) == (3, ZONE_GREEN)


def test_traffic_light_needs_250_days():
    with pytest.raises(ValueError, match="250"):
        traffic_light(hits_at(249))
