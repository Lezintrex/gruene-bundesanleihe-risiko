"""Walk-forward frame for one-day volatility forecasts (issue #13; ADR-0008, ADR-0009 E7).

For every day t the frame hands a model the returns up to and including t-1 and asks for
the forecast of the variance h_t of the return r_t. Which part of that history the model
uses (a rolling window, an expanding window) is the model's decision; the frame only makes
sure that nothing from t onwards reaches it.

A model is any object with
- ``min_history``: the number of returns it needs before its first forecast, and
- ``forecast_variance(history, date)``: the variance forecast for ``date`` from ``history``,
  the returns up to the day before ``date``. ``date`` itself is known in advance (it is a
  calendar date, not data); a model can use it to decide when to re-estimate (GARCH, #48).

- ``None`` means "no forecast for this day"; the frame leaves the day out of the result.
  GARCH returns ``None`` while no converged estimate exists (ADR-0009, amendment of
  03.12.2026, G4).

The first model is the baseline ``HistoricalVolatility``. EWMA (#47) and GARCH (#48) follow
the same interface. VaR and ES come from the variance forecast with ``risk.py`` (#12).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

import numpy as np
import pandas as pd

ESTIMATION_WINDOW = 250
"""Rolling estimation window in returns for baseline and EWMA (ADR-0009, E7)."""


class VolatilityModel(Protocol):
    """Interface of a model in the walk-forward frame (see the module docstring)."""

    @property
    def min_history(self) -> int: ...

    def forecast_variance(self, history: pd.Series, date: pd.Timestamp) -> float | None: ...


@dataclass(frozen=True)
class HistoricalVolatility:
    """Baseline: sample variance (ddof=1) of the last ``window`` returns before t.

    With the default window of 250 the first forecast is for the 251st return (ADR-0009, E7).
    The sample variance subtracts the window mean, as ``metrics.volatility`` (ADR-0009, E6).

    Attributes:
        window: Number of returns in the rolling window, at least 2.
    """

    window: int = ESTIMATION_WINDOW

    def __post_init__(self) -> None:
        if self.window < 2:
            raise ValueError(f"window must be at least 2, got {self.window}")

    @property
    def min_history(self) -> int:
        return self.window

    def forecast_variance(self, history: pd.Series, date: pd.Timestamp) -> float:
        """Sample variance of the last ``window`` returns in ``history``; ``date`` is not used."""
        return float(np.var(history.to_numpy()[-self.window :], ddof=1))


def walk_forward(
    returns: pd.Series,
    model: VolatilityModel,
    *,
    start: str | pd.Timestamp | None = None,
    end: str | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """One-day variance forecasts of ``model`` for every day with enough history.

    The forecast for the return at position i uses only the returns at positions 0 to i-1.
    The first forecast is at position ``model.min_history``.
    The first forecast is at position ``model.min_history``. Days for which the model gives
    ``None`` are left out of the result (no forecast, see the module docstring).

    ``start`` and ``end`` restrict the evaluation days t (both inclusive). The history before
    ``start`` is still used for estimation, so a series with a long history can be evaluated
    on the period of a shorter one (ADR-0009, E7 and amendment of 03.12.2026). The frame
    always runs over the whole series and cuts afterwards: the forecasts for a day are the
    same with and without restriction, also for models that keep state between days.

    Args:
        returns: Daily log returns indexed by date (ascending, unique, finite).
        model: Volatility model, e.g. ``HistoricalVolatility()``.
        start: First evaluation day, or None for the first day with a forecast.
        end: Last evaluation day, or None for the last return.

    Returns:
        DataFrame indexed by date t (name ``date``) with the columns ``log_return`` (observed
        r_t), ``variance`` (forecast h_t) and ``sigma`` (sqrt(h_t), daily, not annualised).

    Raises:
        TypeError: ``returns`` is not a Series with a DatetimeIndex.
        ValueError: Invalid series, not more returns than ``model.min_history``, ``start``
            after ``end``, no forecast day between ``start`` and ``end``, a forecast that is neither None nor a finite number >= 0
    """
    _check(returns)
    first = model.min_history
    if len(returns) <= first:
        raise ValueError(f"returns: need more than {first} returns for a forecast, got {len(returns)}")
    start = None if start is None else pd.Timestamp(start)
    end = None if end is None else pd.Timestamp(end)
    if start is not None and end is not None and start > end:
        raise ValueError(f"start {start.date()} is after end {end.date()}")

    dates, observed, variances = [], [], []
    for position in range(first, len(returns)):
        date = returns.index[position]
        variance = model.forecast_variance(returns.iloc[:position], date)
        if variance is None:
            continue
        if not (math.isfinite(variance) and variance >= 0):
            raise ValueError(f"model gave the variance {variance} for {date.date()}; must be finite and >= 0")
        dates.append(date)
        observed.append(returns.iloc[position])
        variances.append(variance)

    result = pd.DataFrame(
        {"log_return": observed, "variance": variances},
        index=pd.DatetimeIndex(dates, name="date"),
    )
    result["sigma"] = np.sqrt(result["variance"])
    result = result.loc[start:end]
    if result.empty:
        first_day = f"first forecast is for {dates[0].date()}" if dates else "the model gave no forecast"
        raise ValueError(f"no forecast day between {start} and {end}; {first_day}")
    return result


def _check(returns: pd.Series) -> None:
    """Raise if ``returns`` is not a valid date-indexed series of returns."""
    if not isinstance(returns, pd.Series) or not isinstance(returns.index, pd.DatetimeIndex):
        raise TypeError("returns must be a pd.Series with a DatetimeIndex")
    if not returns.index.is_unique:
        raise ValueError("returns: dates must be unique")
    if not returns.index.is_monotonic_increasing:
        raise ValueError("returns: dates must be ascending")
    if not np.isfinite(returns.to_numpy(dtype="float64")).all():
        raise ValueError("returns: missing or infinite values")
