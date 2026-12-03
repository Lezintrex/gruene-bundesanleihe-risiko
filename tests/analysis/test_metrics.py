"""Unit tests for climate_risk_tracker.analysis.metrics.

Every expected value is calculated by hand; the calculation is written next to it.
Returns are chosen so that mean and standard deviation come out as round numbers.
"""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.metrics import (
    TRADING_DAYS_PER_YEAR,
    MaxDrawdown,
    log_returns,
    max_drawdown,
    rolling_volatility,
    volatility,
    zero_coupon_index,
    zero_coupon_returns,
)


def series(*values: float, start: str = "2024-01-01") -> pd.Series:
    """Values on consecutive business days."""
    return pd.Series(values, index=pd.bdate_range(start, periods=len(values)), dtype="float64")


def day(i: int) -> pd.Timestamp:
    """The i-th date of `series` (0-based)."""
    return pd.bdate_range("2024-01-01", periods=i + 1)[-1]


# --- log_returns -------------------------------------------------------------------


def test_log_returns_by_hand():
    # 100 -> 110: ln(110/100) = ln(1.1);  110 -> 99: ln(99/110) = ln(0.9)
    result = log_returns(series(100, 110, 99))
    expected = pd.Series([math.log(1.1), math.log(0.9)], index=[day(1), day(2)])
    pd.testing.assert_series_equal(result, expected, check_freq=False, check_names=False)


def test_log_returns_add_up_to_total_return():
    # Log returns are additive over time: sum = ln(last / first) = ln(99/100)
    assert log_returns(series(100, 110, 99)).sum() == pytest.approx(math.log(0.99))


def test_log_returns_drop_first_date():
    values = series(100, 110, 99)
    assert list(log_returns(values).index) == list(values.index[1:])


def test_log_returns_keep_a_gap_as_one_observation():
    # Missing valuation day 03.01.: the return 02.01. -> 04.01. is one observation ln(121/110) = ln(1.1)
    values = pd.Series([100.0, 110.0, 121.0], index=pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-04"]))
    result = log_returns(values)
    assert list(result.index) == list(pd.to_datetime(["2024-01-02", "2024-01-04"]))
    assert result.iloc[1] == pytest.approx(math.log(1.1))


# --- zero_coupon_returns (issue #99) ---------------------------------------------------
# Annual compounding: r_t = ln(1 + y_t-1) / 252 - T * (ln(1 + y_t) - ln(1 + y_t-1)), y as fraction.


def test_zero_coupon_returns_by_hand():
    # 2 % -> 2 %:   ln(1.02) / 252                              =  0.0000785819
    # 2 % -> 2.1 %: ln(1.02) / 252 - 5 * (ln(1.021) - ln(1.02)) = -0.0048209776
    result = zero_coupon_returns(series(2.0, 2.0, 2.1), maturity_years=5)
    expected = pd.Series([math.log(1.02) / 252, math.log(1.02) / 252 - 5 * math.log(1.021 / 1.02)], index=[day(1), day(2)])
    pd.testing.assert_series_equal(result, expected, check_freq=False, check_names=False)
    assert result.tolist() == pytest.approx([0.0000785819, -0.0048209776], abs=1e-10)


def test_zero_coupon_returns_at_zero_yield_are_zero():
    # ln(1 + 0) = 0: no carry and no price change
    assert zero_coupon_returns(series(0.0, 0.0, 0.0), maturity_years=5).tolist() == [0.0, 0.0]


def test_zero_coupon_returns_with_negative_yields():
    # -0.5 % -> -0.4 %: ln(0.995) / 252 - 5 * (ln(0.996) - ln(0.995)) = -0.0050424932
    # Negative carry, and the price falls because the yield rises.
    result = zero_coupon_returns(series(-0.5, -0.4), maturity_years=5)
    assert result.iloc[0] == pytest.approx(-0.0050424932, abs=1e-10)


def test_zero_coupon_returns_differ_from_continuous_compounding():
    # Continuous compounding would give 0.02 / 252 - 5 * 0.001 = -0.0049206349; annual gives
    # -0.0048209776 (by_hand test), smaller by about the factor 1 / (1 + y).
    result = zero_coupon_returns(series(2.0, 2.1), maturity_years=5)
    assert result.iloc[0] != pytest.approx(0.02 / 252 - 5 * 0.001, abs=1e-6)


def test_zero_coupon_returns_scale_the_price_change_with_maturity():
    # 1 % -> 1 %: carry only, independent of T. 1 % -> 2 %: price term doubles from T = 5 to T = 10.
    five = zero_coupon_returns(series(1.0, 1.0, 2.0), maturity_years=5)
    ten = zero_coupon_returns(series(1.0, 1.0, 2.0), maturity_years=10)
    carry = math.log(1.01) / 252
    assert ten.iloc[0] == pytest.approx(five.iloc[0]) == pytest.approx(carry)
    assert ten.iloc[1] - carry == pytest.approx(2 * (five.iloc[1] - carry))


def test_zero_coupon_returns_keep_a_gap_as_one_observation():
    # Holiday between the dates: still one return with one day of carry.
    yields = pd.Series([3.0, 3.0], index=pd.to_datetime(["2024-12-24", "2024-12-27"]))
    result = zero_coupon_returns(yields, maturity_years=5)
    assert result.index.tolist() == [pd.Timestamp("2024-12-27")]
    assert result.iloc[0] == pytest.approx(math.log(1.03) / 252)


@pytest.mark.parametrize("bad", [-100.0, -150.0])
def test_zero_coupon_returns_reject_yields_at_or_below_minus_100_percent(bad):
    with pytest.raises(ValueError, match="above -100"):
        zero_coupon_returns(series(1.0, bad), maturity_years=5)


@pytest.mark.parametrize("maturity", [0, -5])
def test_zero_coupon_returns_reject_maturity_not_positive(maturity):
    with pytest.raises(ValueError, match="maturity_years"):
        zero_coupon_returns(series(1.0, 1.1), maturity_years=maturity)


# --- zero_coupon_index (issue #101) ----------------------------------------------------


def test_zero_coupon_index_by_hand():
    # 0 % -> 0 % -> 1 %: returns 0 and -5 * ln(1.01); index 100, 100, 100 * 1.01^-5
    result = zero_coupon_index(series(0.0, 0.0, 1.0), maturity_years=5)
    assert result.index.equals(series(0.0, 0.0, 1.0).index)
    assert result.tolist() == pytest.approx([100.0, 100.0, 100 * 1.01**-5])


def test_zero_coupon_index_gives_back_the_returns():
    yields = series(2.0, 2.1, 1.9, -0.3, -0.2)
    index = zero_coupon_index(yields, maturity_years=5)
    pd.testing.assert_series_equal(log_returns(index), zero_coupon_returns(yields, maturity_years=5))


def test_zero_coupon_index_starts_at_base():
    assert zero_coupon_index(series(3.0, 3.0), maturity_years=5, base=1.0).iloc[0] == 1.0


@pytest.mark.parametrize("base", [0.0, -100.0])
def test_zero_coupon_index_rejects_base_not_positive(base):
    with pytest.raises(ValueError, match="base"):
        zero_coupon_index(series(1.0, 1.1), maturity_years=5, base=base)


# --- volatility ----------------------------------------------------------------------


def test_volatility_by_hand_mean_zero():
    # Returns 0.02, 0.00, -0.02: mean 0; squared deviations 0.0004 + 0 + 0.0004 = 0.0008;
    # sample variance 0.0008 / (3 - 1) = 0.0004; standard deviation sqrt(0.0004) = 0.02
    assert volatility(series(0.02, 0.00, -0.02), periods_per_year=1) == pytest.approx(0.02)


def test_volatility_by_hand_mean_not_zero():
    # Returns 0.01, 0.03: mean 0.02; squared deviations 0.0001 + 0.0001 = 0.0002;
    # sample variance 0.0002 / (2 - 1) = 0.0002; standard deviation sqrt(0.0002) = 0.01 * sqrt(2)
    assert volatility(series(0.01, 0.03), periods_per_year=1) == pytest.approx(0.01 * math.sqrt(2))


def test_volatility_annualises_with_sqrt_252():
    # Daily standard deviation 0.02 (see above) * sqrt(252) = 0.3175
    assert TRADING_DAYS_PER_YEAR == 252
    assert volatility(series(0.02, 0.00, -0.02)) == pytest.approx(0.02 * math.sqrt(252))


def test_volatility_of_constant_returns_is_zero():
    assert volatility(series(0.01, 0.01, 0.01)) == pytest.approx(0.0, abs=1e-15)


# --- rolling_volatility --------------------------------------------------------------


def test_rolling_volatility_by_hand():
    # Returns 0.02, 0.00, -0.02, 0.00, window 3:
    # day 0 and 1: window not full -> NaN
    # day 2: 0.02, 0.00, -0.02 -> 0.02 (see test_volatility_by_hand_mean_zero)
    # day 3: 0.00, -0.02, 0.00 -> mean -0.02/3;
    #        squared deviations (0.02/3)^2 + (0.04/3)^2 + (0.02/3)^2 = 0.0024/9;
    #        sample variance 0.0024/9 / 2 = 0.0004/3; standard deviation 0.02 / sqrt(3)
    result = rolling_volatility(series(0.02, 0.00, -0.02, 0.00), 3, periods_per_year=1)
    expected = pd.Series([np.nan, np.nan, 0.02, 0.02 / math.sqrt(3)], index=[day(i) for i in range(4)])
    pd.testing.assert_series_equal(result, expected, check_freq=False, check_names=False)


def test_rolling_volatility_annualises_with_sqrt_252():
    result = rolling_volatility(series(0.02, 0.00, -0.02), 3)
    assert result.iloc[-1] == pytest.approx(0.02 * math.sqrt(252))


def test_rolling_volatility_with_window_equal_to_length_matches_volatility():
    returns = series(0.013, -0.004, 0.021, -0.017, 0.002)
    assert rolling_volatility(returns, 5).iloc[-1] == pytest.approx(volatility(returns))


def test_rolling_volatility_keeps_the_index():
    returns = series(0.02, 0.00, -0.02, 0.00)
    assert rolling_volatility(returns, 2).index.equals(returns.index)


# --- max_drawdown --------------------------------------------------------------------


def test_max_drawdown_by_hand():
    # 100, 120, 90, 110, 130: peak 120 (day 1), trough 90 (day 2): 90/120 - 1 = -0.25;
    # back at or above 120 first on day 4 (130)
    assert max_drawdown(series(100, 120, 90, 110, 130)) == MaxDrawdown(-0.25, day(1), day(2), day(4))


def test_max_drawdown_uses_the_running_peak():
    # First drawdown 100 -> 80 = -0.20 (recovered on day 2);
    # second 110 -> 77 = 77/110 - 1 = -0.30 is deeper and not recovered
    assert max_drawdown(series(100, 80, 100, 110, 77)) == MaxDrawdown(pytest.approx(-0.30), day(3), day(4), None)


def test_max_drawdown_recovery_exactly_at_peak_counts():
    # 100, 90, 100: back exactly at the peak value on day 2
    assert max_drawdown(series(100, 90, 100)).recovery == day(2)


def test_max_drawdown_takes_the_first_of_equally_deep_troughs():
    # 100, 90, 100, 90: both troughs -0.10; the first counts
    result = max_drawdown(series(100, 90, 100, 90))
    assert result == MaxDrawdown(pytest.approx(-0.10), day(0), day(1), day(2))


def test_max_drawdown_peak_is_the_last_date_at_the_peak_value():
    # 100, 100, 90: the drawdown starts after day 1, so the peak date is day 1, not day 0
    assert max_drawdown(series(100, 100, 90)).peak == day(1)


def test_max_drawdown_without_loss_is_zero():
    assert max_drawdown(series(100, 101, 102)) == MaxDrawdown(0.0, day(0), day(0), None)


def test_max_drawdown_of_falling_series_is_not_recovered():
    # 100, 90, 80: 80/100 - 1 = -0.20
    assert max_drawdown(series(100, 90, 80)) == MaxDrawdown(pytest.approx(-0.20), day(0), day(2), None)


def test_max_drawdown_uses_values_not_summed_returns():
    # 100 -> 50 -> 100: drawdown -50 %; summing simple returns (-50 %, +100 %) would hide it
    assert max_drawdown(series(100, 50, 100)).depth == pytest.approx(-0.5)


# --- invalid input ---------------------------------------------------------------------

FUNCTIONS = {
    "log_returns": log_returns,
    "volatility": volatility,
    "rolling_volatility": lambda s: rolling_volatility(s, 2),
    "max_drawdown": max_drawdown,
    "zero_coupon_returns": lambda s: zero_coupon_returns(s, maturity_years=5),
    "zero_coupon_index": lambda s: zero_coupon_index(s, maturity_years=5),
}


@pytest.mark.parametrize("func", FUNCTIONS.values(), ids=FUNCTIONS.keys())
@pytest.mark.parametrize("bad", [np.inf, -np.inf])
def test_rejects_infinite_values(func, bad):
    """Without this check, an infinite value turns the volatility into NaN without an error."""
    with pytest.raises(ValueError, match="infinite"):
        func(series(100, bad, 120))


@pytest.mark.parametrize("func", FUNCTIONS.values(), ids=FUNCTIONS.keys())
@pytest.mark.parametrize("values", [["a", "b", "c"], [True, False, True]], ids=["text", "bool"])
def test_rejects_non_numeric_values(func, values):
    with pytest.raises(TypeError, match="numeric"):
        func(pd.Series(values, index=pd.bdate_range("2024-01-01", periods=3)))


def test_accepts_integer_values():
    # 100 -> 110 -> 121: two returns of ln(1.1)
    values = pd.Series([100, 110, 121], index=pd.bdate_range("2024-01-01", periods=3))
    assert log_returns(values).tolist() == pytest.approx([math.log(1.1)] * 2)


@pytest.mark.parametrize("func", FUNCTIONS.values(), ids=FUNCTIONS.keys())
def test_rejects_non_series(func):
    with pytest.raises(TypeError, match="pd.Series"):
        func([100.0, 110.0, 120.0])


@pytest.mark.parametrize("func", FUNCTIONS.values(), ids=FUNCTIONS.keys())
def test_rejects_index_without_dates(func):
    with pytest.raises(TypeError, match="DatetimeIndex"):
        func(pd.Series([100.0, 110.0, 120.0]))


@pytest.mark.parametrize("func", FUNCTIONS.values(), ids=FUNCTIONS.keys())
def test_rejects_unsorted_index(func):
    values = series(100, 110, 120).iloc[[1, 0, 2]]
    with pytest.raises(ValueError, match="ascending"):
        func(values)


@pytest.mark.parametrize("func", FUNCTIONS.values(), ids=FUNCTIONS.keys())
def test_rejects_duplicate_dates(func):
    values = pd.Series([100.0, 110.0, 120.0], index=pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-02"]))
    with pytest.raises(ValueError, match="unique"):
        func(values)


@pytest.mark.parametrize("func", FUNCTIONS.values(), ids=FUNCTIONS.keys())
def test_rejects_missing_values(func):
    with pytest.raises(ValueError, match="missing"):
        func(series(100, np.nan, 120))


@pytest.mark.parametrize("func", FUNCTIONS.values(), ids=FUNCTIONS.keys())
def test_rejects_too_short_series(func):
    with pytest.raises(ValueError, match="at least 2"):
        func(series(100))


@pytest.mark.parametrize("func", [log_returns, max_drawdown], ids=["log_returns", "max_drawdown"])
@pytest.mark.parametrize("bad", [0.0, -5.0])
def test_rejects_values_not_positive(func, bad):
    """A value <= 0 makes the log undefined and a drawdown meaningless."""
    with pytest.raises(ValueError, match="positive"):
        func(series(100, bad, 120))


def test_volatility_accepts_negative_returns():
    """Returns may be negative; only values must be positive."""
    assert volatility(series(-0.01, -0.03), periods_per_year=1) == pytest.approx(0.01 * math.sqrt(2))


@pytest.mark.parametrize("window", [0, 1])
def test_rolling_volatility_rejects_window_below_two(window):
    with pytest.raises(ValueError, match="window"):
        rolling_volatility(series(0.01, 0.02, 0.03), window)


def test_rolling_volatility_rejects_window_longer_than_series():
    with pytest.raises(ValueError, match="window"):
        rolling_volatility(series(0.01, 0.02, 0.03), 4)


def test_functions_do_not_change_their_input():
    values = series(100, 120, 90, 110)
    copy = values.copy()
    log_returns(values)
    max_drawdown(values)
    returns = series(0.02, 0.00, -0.02)
    returns_copy = returns.copy()
    volatility(returns)
    rolling_volatility(returns, 2)
    yields = series(2.0, 2.1, 1.9)
    yields_copy = yields.copy()
    zero_coupon_returns(yields, maturity_years=5)
    zero_coupon_index(yields, maturity_years=5)
    pd.testing.assert_series_equal(yields, yields_copy)
    pd.testing.assert_series_equal(values, copy)
    pd.testing.assert_series_equal(returns, returns_copy)
