"""Loss functions for daily variance forecasts (issue #96, ADR-0009 E4).

Conventions:
- A forecast is the predicted daily variance h_t of the log return: decimal, not annualised,
  not a volatility. The observed value is the squared daily log return r_t^2. It is a noisy
  proxy for the variance, not a measurement of it (E4).
- Values stay on the decimal scale (h_t around 1e-5, MSE around 1e-10). Scaling for
  display is left to the report (#49), so no comparison has to undo it.
- A lower loss means a better forecast. ``compare`` reports the improvement of a model over
  the baseline as baseline loss minus model loss: positive means the model is better.

Days without a forecast: a model has no forecast before it has enough history (250 returns
for the baseline, 500 for GARCH). These days are simply not in its forecast series, or are
missing at its start. From the first forecast on, every return day must have a finite
forecast h_t > 0; a gap or a missing value is an error, not a day to skip.

Extensibility: a loss function has the signature ``loss(returns, variance) -> pd.Series``.
``compare`` checks and aligns the inputs once and passes the loss two series with the same
dates, finite returns and finite variances > 0. A new loss can therefore be passed to
``compare`` without changing it. ``LOSSES`` lists the losses used in the project, the main
criterion first.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

import numpy as np
import pandas as pd

LossFunction = Callable[[pd.Series, pd.Series], pd.Series]


class LossComparison(NamedTuple):
    """Mean loss of a model and the baseline on their common forecast days.

    Attributes:
        start: First common forecast day.
        end: Last common forecast day.
        days: Number of common forecast days.
        model: Mean loss of the model.
        baseline: Mean loss of the baseline.
        improvement: ``baseline - model``. Positive: the model has the lower loss and is
            better; zero: equal; negative: the baseline is better.
    """

    start: pd.Timestamp
    end: pd.Timestamp
    days: int
    model: float
    baseline: float
    improvement: float


def qlike(returns: pd.Series, variance: pd.Series) -> pd.Series:
    """QLIKE loss per forecast day: QLIKE_t = r_t^2 / h_t + ln(h_t).

    Main criterion (ADR-0009, E4): it ranks models consistently with the noisy proxy r_t^2
    (Patton 2011) and reacts less to single extreme days than MSE. Defined for r_t = 0.
    The values are usually negative (ln of a small variance); only differences between
    models are meaningful.

    Args:
        returns: Daily log returns indexed by date; must cover every forecast day.
        variance: Forecast daily variance h_t indexed by date (see the module docstring).

    Returns:
        Series of losses on the forecast days.

    Raises:
        TypeError, ValueError: See ``compare``.
    """
    r, h = _align(returns, variance, "variance")
    return r**2 / h + np.log(h)


def mse(returns: pd.Series, variance: pd.Series) -> pd.Series:
    """Squared error per forecast day on the variance scale: MSE_t = (r_t^2 - h_t)^2.

    Supplementary criterion (ADR-0009, E4). It weights extreme days strongly because the
    error is squared.

    Args, Returns, Raises: As in ``qlike``.
    """
    r, h = _align(returns, variance, "variance")
    return (r**2 - h) ** 2


LOSSES: dict[str, LossFunction] = {"QLIKE": qlike, "MSE": mse}


def compare(returns: pd.Series, model: pd.Series, baseline: pd.Series, loss: LossFunction = qlike) -> LossComparison:
    """Mean loss of ``model`` and ``baseline`` on their common forecast days.

    The common days run from the later first forecast to the earlier last forecast, e.g.
    from day 501 when GARCH is compared with the baseline (ADR-0009, amendment of
    03.12.2026, G5). Both models are evaluated on exactly the same days.

    Args:
        returns: Daily log returns indexed by date (ascending, unique, finite).
        model: Forecast daily variance of the model to evaluate.
        baseline: Forecast daily variance of the baseline.
        loss: Loss function, ``qlike`` by default (see the module docstring).

    Returns:
        ``LossComparison`` with the common period, the mean losses and the improvement.

    Raises:
        TypeError: An input is not a numeric Series with a DatetimeIndex, or the loss does
            not return a Series.
        ValueError: Invalid returns; a forecast series that is empty, unsorted, has a date
            that is not a return day, a gap or a missing value after its first forecast,
            or a value <= 0; no common forecast day; or a loss with missing values.
    """
    r_model, h_model = _align(returns, model, "model")
    r_base, h_base = _align(returns, baseline, "baseline")
    start = max(h_model.index[0], h_base.index[0])
    end = min(h_model.index[-1], h_base.index[-1])
    if start > end:
        raise ValueError(
            f"no common forecast day: model {h_model.index[0].date()} to {h_model.index[-1].date()}, "
            f"baseline {h_base.index[0].date()} to {h_base.index[-1].date()}"
        )
    model_loss = _apply(loss, r_model.loc[start:end], h_model.loc[start:end])
    base_loss = _apply(loss, r_base.loc[start:end], h_base.loc[start:end])
    model_mean = float(model_loss.mean())
    base_mean = float(base_loss.mean())
    return LossComparison(start, end, len(model_loss), model_mean, base_mean, base_mean - model_mean)


def _apply(loss: LossFunction, returns: pd.Series, variance: pd.Series) -> pd.Series:
    """Call ``loss`` and check that it gives one finite value per day."""
    values = loss(returns, variance)
    if not isinstance(values, pd.Series):
        raise TypeError(f"loss must return a pd.Series, got {type(values).__name__}")
    if not values.index.equals(variance.index) or not np.isfinite(values.to_numpy(dtype="float64")).all():
        raise ValueError("loss must return one finite value for every forecast day")
    return values


def _align(returns: pd.Series, variance: pd.Series, name: str) -> tuple[pd.Series, pd.Series]:
    """Check both series and return the returns and forecasts on the forecast days."""
    _check_series(returns, "returns")
    _check_series(variance, name)
    if not np.isfinite(returns.to_numpy(dtype="float64")).all():
        raise ValueError("returns: missing or infinite values")

    first = variance.first_valid_index()
    if first is None:
        raise ValueError(f"{name}: no forecast")
    variance = variance.loc[first:]
    values = variance.to_numpy(dtype="float64")
    missing = ~np.isfinite(values)
    if missing.any():
        raise ValueError(f"{name}: missing or infinite forecast on {variance.index[missing][0].date()} after the first forecast")
    not_positive = values <= 0
    if not_positive.any():
        raise ValueError(f"{name}: forecast must be > 0, found {values[not_positive][0]} on {variance.index[not_positive][0].date()}")

    positions = returns.index.get_indexer(variance.index)
    if (positions < 0).any():
        raise ValueError(f"{name}: {variance.index[positions < 0][0].date()} is not a return day")
    gaps = np.flatnonzero(np.diff(positions) != 1)
    if len(gaps):
        raise ValueError(f"{name}: no forecast for {returns.index[positions[gaps[0]] + 1].date()} after the first forecast")
    return returns.loc[variance.index], variance


def _check_series(series: pd.Series, name: str) -> None:
    """Raise if ``series`` is not a numeric, date-indexed, sorted series."""
    if not isinstance(series, pd.Series) or not isinstance(series.index, pd.DatetimeIndex):
        raise TypeError(f"{name} must be a pd.Series with a DatetimeIndex")
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        raise TypeError(f"{name} must have numeric values, got dtype {series.dtype}")
    if not series.index.is_unique:
        raise ValueError(f"{name}: dates must be unique")
    if not series.index.is_monotonic_increasing:
        raise ValueError(f"{name}: dates must be ascending")
