"""Synthetic value series for examples and documentation (issue #15).

The licensed ETF data and everything derived from it stay local (ADR-0003). Examples that
go into the repository therefore run on invented series from this module. They are
reproducible through a fixed seed and say nothing about any real fund.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from climate_risk_tracker.analysis.metrics import TRADING_DAYS_PER_YEAR


def random_walk(
    start: str,
    end: str,
    *,
    annual_volatility: float,
    seed: int,
    annual_drift: float = 0.0,
    phases: Sequence[tuple[str, str, float]] = (),
    start_value: float = 100.0,
) -> pd.Series:
    """Values of a geometric random walk on business days.

    Daily log returns are normal with mean ``annual_drift / 252`` and standard deviation
    ``annual_volatility / sqrt(252)``. The first value is ``start_value``.

    Args:
        start, end: First and last date, inclusive.
        annual_volatility: Annualised volatility of the log returns, e.g. 0.05.
        seed: Seed of the random generator; the same seed gives the same series.
        annual_drift: Annualised mean of the log returns.
        phases: ``(start, end, annual_drift)`` periods with an additional drift, e.g. a
            falling phase to produce a visible drawdown.
        start_value: First value, positive.

    Returns:
        Positive float values indexed by business day, named ``"value"``.

    Raises:
        ValueError: Fewer than two business days, negative volatility or a start value
            that is not positive.
    """
    if annual_volatility < 0:
        raise ValueError(f"annual_volatility must not be negative, got {annual_volatility}")
    if start_value <= 0:
        raise ValueError(f"start_value must be positive, got {start_value}")
    days = pd.bdate_range(start, end)
    if len(days) < 2:
        raise ValueError(f"need at least two business days between {start} and {end}")

    rng = np.random.default_rng(seed)
    scale = np.sqrt(TRADING_DAYS_PER_YEAR)
    returns = rng.normal(annual_drift / TRADING_DAYS_PER_YEAR, annual_volatility / scale, len(days))
    for phase_start, phase_end, drift in phases:
        returns[(days >= phase_start) & (days <= phase_end)] += drift / TRADING_DAYS_PER_YEAR
    returns[0] = 0.0  # the first value is the start value itself
    return pd.Series(start_value * np.exp(np.cumsum(returns)), index=days, name="value")
