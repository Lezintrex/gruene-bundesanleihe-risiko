"""One-day Value at Risk and Expected Shortfall, historical and normal (issue #12, ADR-0009).

Conventions (ADR-0009, E1, E5, E6):
- Input returns are daily log returns r. The loss is L = -r.
- VaR and ES are positive loss amounts for one trading day: a larger value means a larger
  forecast loss. Nothing is annualised. This deliberately differs from ``metrics.py``,
  where losses are negative numbers; that convention stays for returns and drawdown.
- ``level`` is the confidence level alpha, e.g. 0.95 or 0.99. A day is an exceedance if
  L > VaR.

Two methods:
- Historical simulation works on a window of returns. It makes no assumption about the
  distribution or the mean: the losses are taken as observed.
- The normal method works on a daily volatility forecast sigma, so it serves the baseline,
  EWMA and GARCH alike. The mean is zero (ADR-0009, amendment of 03.12.2026, G3): consistent
  with EWMA, GARCH and the variance proxy r^2, and the mean of daily returns is small
  compared with sigma and hard to estimate on a window.

Rolling over time is done by the backtest frame (#13); the functions here see one window
or one sigma.
"""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
import pandas as pd

_STANDARD_NORMAL = NormalDist()


def historical_var(returns: pd.Series | np.ndarray, level: float) -> float:
    """VaR by historical simulation: the empirical alpha-quantile of the losses in the window.

    Quantile method: the smallest observed loss l with F(l) >= alpha, where F is the empirical
    distribution function of the n losses (numpy ``method="inverted_cdf"``). With the losses
    sorted ascending, this is the loss at position k = ceil(n * alpha) (1-based). Example:
    n = 250 and alpha = 0.99 give k = 248, the third largest loss. No interpolation, so the
    VaR is always an observed loss. With fewer than 1 / (1 - alpha) returns the VaR is the
    largest loss in the window.

    The result is not clipped at zero: if even the quantile loss is a gain, the VaR is negative.

    Args:
        returns: Daily log returns of one window; the index, if any, is ignored.
        level: Confidence level alpha, strictly between 0 and 1.

    Returns:
        VaR as a loss amount for one trading day.

    Raises:
        ValueError: Empty window, not one-dimensional, missing or infinite values, or
            ``level`` not strictly between 0 and 1.
    """
    _check_level(level)
    losses = _sorted_losses(returns)
    return float(losses[_var_position(len(losses), level)])


def historical_es(returns: pd.Series | np.ndarray, level: float) -> float:
    """ES by historical simulation: the mean of the losses from the VaR upwards.

    Takes the VaR position from ``historical_var`` and averages that loss and all larger
    ones in the sorted window. Example: n = 250 and alpha = 0.99 give the mean of the three
    largest losses. The ES is therefore never below the VaR.

    Args:
        returns: Daily log returns of one window; the index, if any, is ignored.
        level: Confidence level alpha, strictly between 0 and 1.

    Returns:
        ES as a loss amount for one trading day.

    Raises:
        ValueError: As in ``historical_var``.
    """
    _check_level(level)
    losses = _sorted_losses(returns)
    return float(losses[_var_position(len(losses), level) :].mean())


def normal_var(sigma: float, level: float) -> float:
    """VaR under the normal distribution with mean zero: VaR = z * sigma, z = Phi^-1(alpha).

    z is 1.645 for 95 % and 2.326 for 99 % (``statistics.NormalDist``, no SciPy).

    Args:
        sigma: Daily volatility forecast (standard deviation of the log return), not
            annualised; >= 0.
        level: Confidence level alpha, strictly between 0 and 1.

    Returns:
        VaR as a loss amount for one trading day.

    Raises:
        ValueError: ``sigma`` negative or not finite, or ``level`` not strictly between 0 and 1.
    """
    _check_sigma(sigma)
    _check_level(level)
    return _STANDARD_NORMAL.inv_cdf(level) * sigma


def normal_es(sigma: float, level: float) -> float:
    """ES under the normal distribution with mean zero: ES = sigma * phi(z) / (1 - alpha).

    phi is the standard normal density and z = Phi^-1(alpha). The factor phi(z) / (1 - alpha)
    is 2.063 for 95 % and 2.665 for 99 %.

    Args:
        sigma: Daily volatility forecast, not annualised; >= 0.
        level: Confidence level alpha, strictly between 0 and 1.

    Returns:
        ES as a loss amount for one trading day.

    Raises:
        ValueError: As in ``normal_var``.
    """
    _check_sigma(sigma)
    _check_level(level)
    z = _STANDARD_NORMAL.inv_cdf(level)
    return sigma * _STANDARD_NORMAL.pdf(z) / (1 - level)


def _var_position(n: int, level: float) -> int:
    """0-based position of the VaR in ``n`` ascending losses: ceil(n * alpha) - 1.

    n * alpha is rounded to 9 decimals first, so that a product that should be a whole
    number is not pushed up by floating point (100 * 0.07 = 7.000000000000001).
    """
    return math.ceil(round(n * level, 9)) - 1


def _sorted_losses(returns: pd.Series | np.ndarray) -> np.ndarray:
    """Losses -r of the window, sorted ascending; raise if the window is invalid."""
    values = np.asarray(returns, dtype="float64")
    if values.ndim != 1:
        raise ValueError(f"returns must be one-dimensional, got {values.ndim} dimensions")
    if values.size == 0:
        raise ValueError("returns: window is empty")
    if not np.isfinite(values).all():
        raise ValueError("returns: missing or infinite values in the window")
    return np.sort(-values)


def _check_level(level: float) -> None:
    """Raise unless ``level`` lies strictly between 0 and 1 (also catches NaN)."""
    if not 0 < level < 1:
        raise ValueError(f"level must be strictly between 0 and 1, got {level}")


def _check_sigma(sigma: float) -> None:
    """Raise unless ``sigma`` is finite and >= 0."""
    if not (math.isfinite(sigma) and sigma >= 0):
        raise ValueError(f"sigma must be finite and >= 0, got {sigma}")
