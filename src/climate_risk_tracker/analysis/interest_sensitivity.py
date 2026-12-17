"""Interest-rate sensitivity of the green Federal bond 2030 (issue #50; ADR-0010 E3, ADR-0001).

Explanatory analysis, not a forecast. Ordinary least squares of the monthly log returns of
the green bond on the monthly change of the ECB 5-year AAA yield, matched by month without
lag (ADR-0008, E1):

    r_m = a + b * dy_m + e_m

Units: r_m is a log return (0.01 is about 1 %), dy_m a change in percentage points, so b is
the log return per percentage point. The ECB yields are continuously compounded. For a
zero-coupon bond with remaining maturity T, ln P = -T * y, so b is close to -T / 100 if the
yield of the bond moves one-to-one with the 5-year rate. That is an assumption (parallel
shift), not a property of the data; ``compare_with_duration`` only states the comparison.

Standard errors: heteroskedasticity-robust HC1 is the main one, because the duration of
the bond falls from about ten to about four years, so the slope is not constant over the
period and the residuals cannot be assumed to have one variance. The classic standard error
is returned for comparison. The 95 % interval uses the normal quantile, which fits the
asymptotic HC1 error.

Everything is computed with numpy in closed form, without rounding or scaling; the report
does that.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
import pandas as pd

from climate_risk_tracker.analysis.dataset import CHANGE_COLUMN, RETURN_COLUMN
from climate_risk_tracker.analysis.metrics import DAYS_PER_YEAR

MIN_MONTHS = 3  # two parameters need at least one degree of freedom for the standard errors
Z_95 = 1.959963984540054  # standard normal quantile for a two-sided 95 % interval


class RegressionResult(NamedTuple):
    """Result of ``fit``.

    Attributes:
        slope: b, log return per percentage point of yield change.
        intercept: a, log return in a month without yield change (mainly the carry).
        slope_se: HC1 standard error of the slope (main one).
        slope_se_classic: Classic standard error of the slope, assuming one residual variance.
        intercept_se: HC1 standard error of the intercept.
        r_squared: Share of the variance of the returns explained by the yield change.
        months: Number of months n.
        start, end: First and last month end.
        residuals: e_m by month end.
        residual_autocorrelation: Correlation of e_m with e_(m-1) over neighbouring months,
            NaN if there are fewer than three such pairs.
    """

    slope: float
    intercept: float
    slope_se: float
    slope_se_classic: float
    intercept_se: float
    r_squared: float
    months: int
    start: pd.Timestamp
    end: pd.Timestamp
    residuals: pd.Series
    residual_autocorrelation: float


class DurationComparison(NamedTuple):
    """Result of ``compare_with_duration``.

    Attributes:
        duration_years: D, mean remaining maturity at the start of the return months.
        expected_slope: -D / 100, the slope under a parallel shift.
        ratio: slope / expected_slope.
        implied_duration_years: -100 * slope, directly comparable with D.
        slope_low, slope_high: 95 % interval of the slope with the HC1 standard error.
        expected_inside: Whether expected_slope lies in the interval (bounds included).
    """

    duration_years: float
    expected_slope: float
    ratio: float
    implied_duration_years: float
    slope_low: float
    slope_high: float
    expected_inside: bool


def fit(data: pd.DataFrame) -> RegressionResult:
    """OLS of the monthly log return on the yield change, with intercept.

    Args:
        data: Columns ``green_log_return`` and ``yield_change_pp``, one row per month end
            (``RegressionDataset.data``).

    Returns:
        ``RegressionResult``.

    Raises:
        ValueError: A column is missing, a value is not finite, fewer than ``MIN_MONTHS``
            months, or the yield change does not vary.
    """
    missing = [c for c in (RETURN_COLUMN, CHANGE_COLUMN) if c not in data.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    y = data[RETURN_COLUMN].to_numpy(dtype="float64")
    x = data[CHANGE_COLUMN].to_numpy(dtype="float64")
    if not (np.isfinite(y).all() and np.isfinite(x).all()):
        raise ValueError("returns and yield changes must be finite")
    n = len(y)
    if n < MIN_MONTHS:
        raise ValueError(f"need at least {MIN_MONTHS} months, got {n}")
    if np.ptp(x) == 0:
        raise ValueError("the yield change does not vary, so the slope is not defined")

    design = np.column_stack([np.ones(n), x])
    xtx_inv = np.linalg.inv(design.T @ design)
    intercept, slope = xtx_inv @ design.T @ y
    residuals = y - design @ np.array([intercept, slope])

    dof = n - 2
    cov_classic = (residuals @ residuals / dof) * xtx_inv
    meat = design.T @ (design * residuals[:, None] ** 2)
    cov_hc1 = n / dof * xtx_inv @ meat @ xtx_inv

    centred = y - y.mean()
    r_squared = 1.0 - (residuals @ residuals) / (centred @ centred)

    index = pd.DatetimeIndex(data.index)
    residual_series = pd.Series(residuals, index=index, name="residual")
    return RegressionResult(
        slope=float(slope),
        intercept=float(intercept),
        slope_se=float(np.sqrt(cov_hc1[1, 1])),
        slope_se_classic=float(np.sqrt(cov_classic[1, 1])),
        intercept_se=float(np.sqrt(cov_hc1[0, 0])),
        r_squared=float(r_squared),
        months=n,
        start=index[0],
        end=index[-1],
        residuals=residual_series,
        residual_autocorrelation=_lag_one_correlation(residual_series),
    )


def remaining_maturity_years(month_ends: pd.DatetimeIndex, maturity: pd.Timestamp | str) -> pd.Series:
    """Remaining maturity at the start of each return month, in years.

    The return of month m runs from the end of month m-1 to the end of month m, so its
    duration is taken at the end of month m-1: (maturity - previous month end) / 365.25.

    Args:
        month_ends: Month ends of the return months (``RegressionDataset.data.index``).
        maturity: Maturity of the bond.

    Returns:
        Remaining maturity in years, indexed by ``month_ends``.

    Raises:
        ValueError: No month, or a return month starts on or after the maturity.
    """
    month_ends = pd.DatetimeIndex(month_ends)
    if month_ends.empty:
        raise ValueError("need at least one month")
    starts = (month_ends.to_period("M") - 1).to_timestamp(how="end").normalize()
    days = (pd.Timestamp(maturity) - starts).days
    if (days <= 0).any():
        raise ValueError("a return month starts on or after the maturity")
    return pd.Series(np.asarray(days) / DAYS_PER_YEAR, index=month_ends, name="remaining_years")


def compare_with_duration(result: RegressionResult, remaining_years: pd.Series) -> DurationComparison:
    """Compare the slope with -D / 100, D the mean remaining maturity of the return months.

    Args:
        result: Result of ``fit``.
        remaining_years: Result of ``remaining_maturity_years`` for the same months.

    Returns:
        ``DurationComparison``.

    Raises:
        ValueError: ``remaining_years`` does not cover exactly the months of the regression.
    """
    if not pd.DatetimeIndex(remaining_years.index).equals(pd.DatetimeIndex(result.residuals.index)):
        raise ValueError("remaining_years must have the same months as the regression")
    duration = float(remaining_years.mean())
    expected = -duration / 100
    low = result.slope - Z_95 * result.slope_se
    high = result.slope + Z_95 * result.slope_se
    return DurationComparison(
        duration_years=duration,
        expected_slope=expected,
        ratio=result.slope / expected,
        implied_duration_years=-100 * result.slope,
        slope_low=low,
        slope_high=high,
        expected_inside=bool(low <= expected <= high),
    )


def _lag_one_correlation(residuals: pd.Series) -> float:
    """Correlation of each residual with the one of the previous calendar month, if present."""
    by_month = residuals.copy()
    by_month.index = by_month.index.to_period("M")
    previous = by_month.reindex(by_month.index - 1).to_numpy()
    pairs = ~np.isnan(previous)
    if pairs.sum() < 3:
        return float("nan")
    return float(np.corrcoef(by_month.to_numpy()[pairs], previous[pairs])[0, 1])
