"""Descriptive risk measures on daily value series: returns, volatility, drawdown.

Also returns of a constant-maturity zero-coupon bond from its yield (issue #99).
Conventions (issue #11):
- Input is a numeric ``pd.Series`` indexed by date (DatetimeIndex, ascending, unique,
  no missing or infinite values). From a loader frame: ``df.set_index("date")["value"]``.
- Returns are log returns. Losses are negative numbers, also for the drawdown.
- Annualisation uses a fixed 252 observations per year.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR = 252


class MaxDrawdown(NamedTuple):
    """Largest peak-to-trough loss of a value series.

    Attributes:
        depth: Loss from peak to trough as a fraction, <= 0 (-0.25 = minus 25 %).
        peak: Last date before the trough on which the series stood at its running
            maximum, i.e. where the drawdown starts.
        trough: Date of the lowest value relative to that peak.
        recovery: First date after the trough on which the value is back at or above
            the peak value, or None if it has not recovered by the end of the series.
    """

    depth: float
    peak: pd.Timestamp
    trough: pd.Timestamp
    recovery: pd.Timestamp | None


def log_returns(values: pd.Series) -> pd.Series:
    """Daily log returns ln(V_t / V_t-1).

    The first date has no return and is dropped. A return after a missing valuation day
    spans two days; it is kept as one observation (gaps are reported by issue #9).

    Args:
        values: Positive values indexed by date.

    Returns:
        Series indexed by date, one entry shorter than ``values``.

    Raises:
        TypeError: ``values`` is not a numeric Series with a DatetimeIndex.
        ValueError: Index not ascending or not unique, missing or infinite values, values <= 0,
            or fewer than two values.
    """
    _check(values, "values", positive=True)
    return np.log(values / values.shift(1)).iloc[1:]


def zero_coupon_returns(yields_pct: pd.Series, *, maturity_years: float, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> pd.Series:
    """Daily log returns of a zero-coupon bond with constant maturity, from its yield.

    The yield is annually compounded, as the Bundesbank spot rates (ADR-0010, amendment of
    issue #99): ln P_t = -T * ln(1 + y_t). The return on day t is

        r_t = ln(1 + y_t-1) * D - T * (ln(1 + y_t) - ln(1 + y_t-1)),   D = 1 / periods_per_year

    i.e. one day of carry at the yield known on t-1 (ADR-0008) plus the price change from the
    yield change. Neglected: the roll-down (after one day the bond is D years shorter and would
    be priced at the yield for T - D) and the convexity of the price beyond the log form. The
    bond is constructed, not a tradable security; it serves as a reference with long history.
    A return after a missing day spans two days but gets one day of carry (as in ``log_returns``).

    Args:
        yields_pct: Yields in percent p. a. (2.5 = 2.5 %), indexed by date; may be negative.
        maturity_years: Constant maturity T in years. No default: it belongs to the series
            (5 for ``series.BUND_SPOT_5Y``).
        periods_per_year: Observations per year; D = 1 / periods_per_year.

    Returns:
        Series indexed by date, one entry shorter than ``yields_pct``.

    Raises:
        TypeError: ``yields_pct`` is not a numeric Series with a DatetimeIndex.
        ValueError: Invalid series (see ``log_returns``, but values may be <= 0), a yield of
            -100 % or below, or ``maturity_years`` <= 0.
    """
    _check(yields_pct, "yields_pct")
    if maturity_years <= 0:
        raise ValueError(f"maturity_years must be positive, got {maturity_years}")
    too_low = yields_pct[yields_pct <= -100]
    if len(too_low):
        raise ValueError(f"yields_pct: yield must be above -100 %, found {too_low.iloc[0]} on {too_low.index[0].date()}")
    log_growth = np.log1p(yields_pct / 100)
    previous = log_growth.shift(1)
    return (previous / periods_per_year - maturity_years * (log_growth - previous)).iloc[1:]


def zero_coupon_index(
    yields_pct: pd.Series, *, maturity_years: float, base: float = 100.0, periods_per_year: int = TRADING_DAYS_PER_YEAR
) -> pd.Series:
    """Value index of the constant-maturity zero-coupon bond from ``zero_coupon_returns``.

    The first date gets ``base``; every later value is ``base * exp(sum of the returns up to
    that date)``. ``log_returns`` of the index gives back ``zero_coupon_returns`` exactly, so
    volatility and drawdown can be computed with the functions for value series. The index
    is a calculation aid, not a price.

    Args:
        yields_pct: Yields in percent p. a., indexed by date (see ``zero_coupon_returns``).
        maturity_years: Constant maturity T in years.
        base: Value on the first date, positive.
        periods_per_year: As in ``zero_coupon_returns``.

    Returns:
        Series with the same index as ``yields_pct``.

    Raises:
        TypeError, ValueError: As in ``zero_coupon_returns``, or ``base`` <= 0.
    """
    if not base > 0:
        raise ValueError(f"base must be positive, got {base}")
    returns = zero_coupon_returns(yields_pct, maturity_years=maturity_years, periods_per_year=periods_per_year)
    cumulative = pd.concat([pd.Series([0.0], index=yields_pct.index[:1]), returns.cumsum()])
    return base * np.exp(cumulative)


def volatility(returns: pd.Series, *, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    """Annualised volatility over the whole series: sample standard deviation x sqrt(periods_per_year).

    Args:
        returns: Daily log returns indexed by date.
        periods_per_year: Observations per year for annualisation.

    Returns:
        Annualised volatility as a fraction (0.06 = 6 %).

    Raises:
        TypeError: ``returns`` is not a numeric Series with a DatetimeIndex.
        ValueError: Index not ascending or not unique, missing or infinite values, or fewer than two returns.
    """
    _check(returns, "returns")
    return float(returns.std(ddof=1) * np.sqrt(periods_per_year))


def rolling_volatility(returns: pd.Series, window: int, *, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> pd.Series:
    """Annualised volatility over a rolling window of ``window`` returns.

    Dates before the first full window are NaN; partial windows are not estimated.

    Args:
        returns: Daily log returns indexed by date.
        window: Number of returns per window, at least 2. No default: the window length
            is a methodological choice of the caller (ADR-0001: 250 for the baseline model).
        periods_per_year: Observations per year for annualisation.

    Returns:
        Series with the same index as ``returns``.

    Raises:
        TypeError: ``returns`` is not a numeric Series with a DatetimeIndex.
        ValueError: Invalid series (see ``volatility``), or ``window`` < 2 or longer than the series.
    """
    _check(returns, "returns")
    if not 2 <= window <= len(returns):
        raise ValueError(f"window must be between 2 and the series length {len(returns)}, got {window}")
    return returns.rolling(window, min_periods=window).std(ddof=1) * np.sqrt(periods_per_year)


def max_drawdown(values: pd.Series) -> MaxDrawdown:
    """Largest relative loss from a running peak, computed on values (not on returns).

    If several troughs have the same depth, the first one counts.

    Args:
        values: Positive values indexed by date.

    Returns:
        MaxDrawdown. A series that never falls below its running peak has depth 0.0,
        with peak and trough both on the first date and recovery None.

    Raises:
        TypeError: ``values`` is not a numeric Series with a DatetimeIndex.
        ValueError: Index not ascending or not unique, missing or infinite values, values <= 0,
            or fewer than two values.
    """
    _check(values, "values", positive=True)
    running_peak = values.cummax()
    drawdown = values / running_peak - 1
    trough = drawdown.idxmin()
    if drawdown.loc[trough] == 0:
        return MaxDrawdown(0.0, values.index[0], values.index[0], None)
    before = values.loc[:trough]
    peak = before[before == running_peak.loc[trough]].index[-1]
    after = values.loc[trough:].iloc[1:]
    recovered = after[after >= values.loc[peak]]
    recovery = recovered.index[0] if len(recovered) else None
    return MaxDrawdown(float(drawdown.loc[trough]), peak, trough, recovery)


def _check(series: pd.Series, name: str, *, positive: bool = False) -> None:
    """Raise if ``series`` is not a valid date-indexed series (see the module docstring)."""
    if not isinstance(series, pd.Series):
        raise TypeError(f"{name} must be a pd.Series, got {type(series).__name__}")
    if not isinstance(series.index, pd.DatetimeIndex):
        raise TypeError(f"{name} must have a DatetimeIndex, got {type(series.index).__name__}")
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        raise TypeError(f"{name} must have numeric values, got dtype {series.dtype}")
    if len(series) < 2:
        raise ValueError(f"{name} needs at least 2 entries, got {len(series)}")
    if not series.index.is_unique:
        raise ValueError(f"{name}: dates must be unique")
    if not series.index.is_monotonic_increasing:
        raise ValueError(f"{name}: dates must be ascending")
    not_finite = ~np.isfinite(series)
    if not_finite.any():
        raise ValueError(f"{name}: missing or infinite values on {list(series.index[not_finite].date)}")
    not_positive = series[series <= 0]
    if positive and len(not_positive):
        raise ValueError(f"{name}: values must be positive, found {not_positive.iloc[0]} on {not_positive.index[0].date()}")
