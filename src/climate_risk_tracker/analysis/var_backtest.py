"""Statistical tests of one-day VaR forecasts (issue #14; ADR-0009, E2 and E5).

A day is an exceedance if the loss L_t = -r_t is larger than the forecast VaR_t (E5). On the
series of exceedances the module computes
- the Kupiec test (unconditional coverage): is the exceedance rate compatible with 1 - alpha?
- the Christoffersen independence test: does an exceedance today make one tomorrow more likely?
- the Christoffersen conditional coverage test: both together.
The two Christoffersen results are reported separately (E2), so that a wrong rate and
clustering can be told apart. The Basel traffic light is descriptive context only.

p-values come from the chi-squared distribution without SciPy: with 1 degree of freedom
P(X > x) = erfc(sqrt(x / 2)), with 2 degrees of freedom P(X > x) = exp(-x / 2).
Terms of the form 0 * ln(0) count as 0 (ADR-0009, implementation notes).
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
import pandas as pd

SIGNIFICANCE = 0.05
"""Significance level of all tests (ADR-0009, E2)."""

BASEL_DAYS = 250
BASEL_LEVEL = 0.99
ZONE_GREEN = "grün"
ZONE_YELLOW = "gelb"
ZONE_RED = "rot"


class LikelihoodRatio(NamedTuple):
    """Result of a likelihood ratio test.

    Attributes:
        lr: Test statistic, or None if the test cannot be computed.
        p_value: p-value from the chi-squared distribution, or None if not computable.
    """

    lr: float | None
    p_value: float | None

    @property
    def rejected(self) -> bool | None:
        """True if p < ``SIGNIFICANCE``, None if the test cannot be computed."""
        return None if self.p_value is None else self.p_value < SIGNIFICANCE


class VarBacktest(NamedTuple):
    """Result of ``var_backtest`` for one series, method and level.

    Attributes:
        days: Number of backtest days.
        expected: Expected number of exceedances, days * (1 - level).
        observed: Observed number of exceedances.
        rate: Observed exceedance rate, observed / days.
        kupiec: Unconditional coverage.
        independence: Christoffersen independence.
        conditional_coverage: Christoffersen conditional coverage.
    """

    days: int
    expected: float
    observed: int
    rate: float
    kupiec: LikelihoodRatio
    independence: LikelihoodRatio
    conditional_coverage: LikelihoodRatio


class TrafficLight(NamedTuple):
    """Basel traffic light over the last 250 days (descriptive only).

    Attributes:
        exceedances: Number of exceedances in the last ``BASEL_DAYS`` days.
        zone: ``ZONE_GREEN`` (0 to 4), ``ZONE_YELLOW`` (5 to 9) or ``ZONE_RED`` (10 or more).
    """

    exceedances: int
    zone: str


def exceedances(log_returns: pd.Series, var: pd.Series) -> pd.Series:
    """True on every day with L_t = -r_t > VaR_t (ADR-0009, E5).

    A loss equal to the VaR is not an exceedance.

    Args:
        log_returns: Observed daily log returns r_t, indexed by date.
        var: VaR forecasts for the same days, positive loss amounts (``risk.py``).

    Returns:
        Boolean Series with the index of ``log_returns``.

    Raises:
        ValueError: The indices differ, a series is empty, or a value is missing or infinite.
    """
    if not log_returns.index.equals(var.index):
        raise ValueError("log_returns and var must have the same index")
    if log_returns.empty:
        raise ValueError("log_returns is empty")
    for name, values in (("log_returns", log_returns), ("var", var)):
        if not np.isfinite(values.to_numpy(dtype="float64")).all():
            raise ValueError(f"{name}: missing or infinite values")
    return (-log_returns > var).rename("exceedance")


def kupiec(hits: pd.Series, level: float) -> LikelihoodRatio:
    """Kupiec test of unconditional coverage.

    With n days, x exceedances, p = 1 - alpha and the observed rate pi = x / n:

        LR_uc = -2 [ (n - x) ln(1 - p) + x ln(p) ] + 2 [ (n - x) ln(1 - pi) + x ln(pi) ]

    chi-squared with 1 degree of freedom. Days without any exceedance are covered (0 * ln 0 = 0).

    Args:
        hits: Exceedance indicator per day (``exceedances``).
        level: VaR confidence level alpha, strictly between 0 and 1.

    Returns:
        LikelihoodRatio; always computable.

    Raises:
        ValueError: ``hits`` empty or ``level`` not strictly between 0 and 1.
    """
    values = _check_hits(hits)
    if not 0 < level < 1:
        raise ValueError(f"level must be strictly between 0 and 1, got {level}")
    n, x = len(values), int(values.sum())
    p, pi = 1 - level, x / n
    lr = -2 * (_xlog(n - x, 1 - p) + _xlog(x, p)) + 2 * (_xlog(n - x, 1 - pi) + _xlog(x, pi))
    return _chi2(lr, degrees=1)


def christoffersen(hits: pd.Series, level: float) -> tuple[LikelihoodRatio, LikelihoodRatio]:
    """Christoffersen tests of independence and of conditional coverage.

    Counts the transitions n_ij from state i on day t-1 to state j on day t (1 = exceedance).
    With pi_01 = n01 / (n00 + n01), pi_11 = n11 / (n10 + n11) and the pooled rate
    pi = (n01 + n11) / (n - 1):

        LR_ind = -2 [ (n00 + n10) ln(1 - pi) + (n01 + n11) ln(pi) ]
                 + 2 [ n00 ln(1 - pi_01) + n01 ln(pi_01) + n10 ln(1 - pi_11) + n11 ln(pi_11) ]

    chi-squared with 1 degree of freedom. LR_cc = LR_uc + LR_ind, chi-squared with 2 degrees of
    freedom; LR_uc is the Kupiec statistic over all n days, as usual in the literature.

    Without transitions out of an exceedance day (n10 + n11 = 0, e.g. no exceedance at all or
    only one on the last day) pi_11 is undefined: both results are "not computable" (None),
    as is the case without transitions out of a day without exceedance (n00 + n01 = 0).

    Args:
        hits: Exceedance indicator per day (``exceedances``), at least two days.
        level: VaR confidence level alpha, strictly between 0 and 1.

    Returns:
        (independence, conditional coverage).

    Raises:
        ValueError: Fewer than two days or ``level`` not strictly between 0 and 1.
    """
    values = _check_hits(hits)
    if len(values) < 2:
        raise ValueError("hits: need at least two days for transitions")
    previous, current = values[:-1], values[1:]
    n00 = int((~previous & ~current).sum())
    n01 = int((~previous & current).sum())
    n10 = int((previous & ~current).sum())
    n11 = int((previous & current).sum())
    uc = kupiec(hits, level)
    if n10 + n11 == 0 or n00 + n01 == 0:
        not_computable = LikelihoodRatio(None, None)
        return not_computable, not_computable

    pi01, pi11 = n01 / (n00 + n01), n11 / (n10 + n11)
    pi = (n01 + n11) / (n00 + n01 + n10 + n11)
    restricted = _xlog(n00 + n10, 1 - pi) + _xlog(n01 + n11, pi)
    unrestricted = _xlog(n00, 1 - pi01) + _xlog(n01, pi01) + _xlog(n10, 1 - pi11) + _xlog(n11, pi11)
    independence = _chi2(-2 * restricted + 2 * unrestricted, degrees=1)
    return independence, _chi2(uc.lr + independence.lr, degrees=2)


def var_backtest(log_returns: pd.Series, var: pd.Series, level: float) -> VarBacktest:
    """All VaR tests for one series, method and level on the given backtest days.

    Args:
        log_returns: Observed daily log returns r_t on the backtest days.
        var: VaR forecasts for the same days at ``level``.
        level: VaR confidence level alpha.

    Returns:
        VarBacktest.

    Raises:
        ValueError: As in ``exceedances``, ``kupiec`` and ``christoffersen``.
    """
    hits = exceedances(log_returns, var)
    independence, conditional = christoffersen(hits, level)
    days, observed = len(hits), int(hits.sum())
    return VarBacktest(
        days=days,
        expected=days * (1 - level),
        observed=observed,
        rate=observed / days,
        kupiec=kupiec(hits, level),
        independence=independence,
        conditional_coverage=conditional,
    )


def traffic_light(hits: pd.Series) -> TrafficLight:
    """Basel traffic light for a 99 % VaR over the last 250 days (ADR-0009, E2).

    Only descriptive: it replaces no test. The caller is responsible for passing the
    exceedances of a 99 % VaR (``BASEL_LEVEL``); only the last ``BASEL_DAYS`` days count.

    Args:
        hits: Exceedance indicator per day, at least ``BASEL_DAYS`` days.

    Returns:
        TrafficLight.

    Raises:
        ValueError: Fewer than ``BASEL_DAYS`` days.
    """
    values = _check_hits(hits)
    if len(values) < BASEL_DAYS:
        raise ValueError(f"hits: need at least {BASEL_DAYS} days, got {len(values)}")
    count = int(values[-BASEL_DAYS:].sum())
    zone = ZONE_GREEN if count <= 4 else ZONE_YELLOW if count <= 9 else ZONE_RED
    return TrafficLight(count, zone)


def _check_hits(hits: pd.Series) -> np.ndarray:
    """Exceedance indicator as a boolean array; raise if empty or not boolean."""
    values = np.asarray(hits)
    if values.size == 0:
        raise ValueError("hits is empty")
    if values.dtype != bool:
        raise ValueError(f"hits must be boolean, got dtype {values.dtype}")
    return values


def _xlog(count: int, probability: float) -> float:
    """count * ln(probability), with 0 * ln(0) = 0."""
    return 0.0 if count == 0 else count * math.log(probability)


def _chi2(lr: float, *, degrees: int) -> LikelihoodRatio:
    """p-value of ``lr`` under chi-squared with 1 or 2 degrees of freedom.

    Rounding can make a statistic that is 0 in theory slightly negative; it is set to 0.
    """
    lr = max(lr, 0.0)
    p_value = math.erfc(math.sqrt(lr / 2)) if degrees == 1 else math.exp(-lr / 2)
    return LikelihoodRatio(lr, p_value)
