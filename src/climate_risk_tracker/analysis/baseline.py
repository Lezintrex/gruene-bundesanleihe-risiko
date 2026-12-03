"""Baseline risk measures for several value series, side by side (issue #15).

Each series is measured twice:

- over its full history, and
- over the common period of all series (latest start to earliest end).

The full history uses all available data (ADR-0005: no paired comparison). The common
period makes the numbers directly comparable, because all series then cover the same
market phases.

Baseline measures so far: annualised volatility and maximum drawdown (issue #11). VaR and
expected shortfall follow in milestone M2 and become further columns.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

import pandas as pd

from climate_risk_tracker.analysis.metrics import log_returns, max_drawdown, volatility

PERIOD_FULL = "full"
PERIOD_COMMON = "common"

COLUMNS = (
    "series",
    "period",
    "start",
    "end",
    "n_returns",
    "volatility",
    "max_drawdown",
    "drawdown_peak",
    "drawdown_trough",
    "drawdown_recovery",
)


class SeriesInput(NamedTuple):
    """A value series with the name the report shows for it.

    Attributes:
        name: Display name, e.g. ``"Grüne Bundesanleihe 2030"``. Must be unique within one table.
        values: Positive values indexed by date (see ``metrics``). All series of the project
            are in EUR (ADR-0010), so no currency is carried along (issue #102).
    """

    name: str
    values: pd.Series


def common_period(inputs: Sequence[SeriesInput]) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Latest first date and earliest last date of all series.

    Args:
        inputs: At least one series.

    Returns:
        ``(start, end)``, both inclusive.

    Raises:
        ValueError: No series, or the series do not overlap in at least two dates.
    """
    if not inputs:
        raise ValueError("need at least one series")
    start = max(s.values.index[0] for s in inputs)
    end = min(s.values.index[-1] for s in inputs)
    if start >= end:
        raise ValueError(f"series do not overlap: latest start {start.date()} is not before earliest end {end.date()}")
    return start, end


def baseline_metrics(values: pd.Series) -> dict:
    """Baseline measures of one value series over its whole length.

    Args:
        values: Positive values indexed by date, at least three (two returns).

    Returns:
        Dict with the keys of ``COLUMNS`` from ``start`` on.

    Raises:
        TypeError, ValueError: As in ``metrics`` for an invalid series.
    """
    returns = log_returns(values)
    drawdown = max_drawdown(values)
    return {
        "start": values.index[0],
        "end": values.index[-1],
        "n_returns": len(returns),
        "volatility": volatility(returns),
        "max_drawdown": drawdown.depth,
        "drawdown_peak": drawdown.peak,
        "drawdown_trough": drawdown.trough,
        "drawdown_recovery": drawdown.recovery,
    }


def baseline_table(inputs: Sequence[SeriesInput]) -> pd.DataFrame:
    """Baseline measures of every series, over its full history and over the common period.

    Args:
        inputs: Series in the order they should appear, names unique.

    Returns:
        DataFrame with columns ``COLUMNS``: first all series over ``PERIOD_FULL``, then all
        over ``PERIOD_COMMON``. ``drawdown_recovery`` is NaT where the series has not
        recovered within the period. If a series defines the common period itself (e.g.
        the shortest one), both of its rows hold the same numbers; that is intended.

    Raises:
        ValueError: Duplicate names, or the series do not overlap (see ``common_period``).
        TypeError, ValueError: As in ``metrics`` for an invalid series.
    """
    names = [s.name for s in inputs]
    if len(set(names)) != len(names):
        raise ValueError(f"series names must be unique, got {names}")
    start, end = common_period(inputs)

    rows = []
    for period in (PERIOD_FULL, PERIOD_COMMON):
        for s in inputs:
            values = s.values if period == PERIOD_FULL else s.values.loc[start:end]
            rows.append({"series": s.name, "period": period, **baseline_metrics(values)})
    return pd.DataFrame(rows, columns=list(COLUMNS))
