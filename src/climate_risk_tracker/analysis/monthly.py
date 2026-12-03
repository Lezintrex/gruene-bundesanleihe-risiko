"""Month-end values and monthly changes for the factor regression (issue #45, ADR-0006).

Rules from ADR-0006:

- The month-end value is the last observation of the month, but only if it lies at most
  ``MAX_DAYS_BEFORE_MONTH_END`` calendar days before the last day of the month. Otherwise
  the month is missing. Nothing is carried forward or interpolated.
- Month-end values are stamped with the last calendar day of the month.
- A monthly return (bond price) or change (yield) exists only between two neighbouring months that both have a month-end value.

In addition, a month whose last day lies after ``as_of`` is not complete yet and counts
as missing, even if its last observation is recent enough.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import NamedTuple

import numpy as np
import pandas as pd

MAX_DAYS_BEFORE_MONTH_END = 7


def month_end_values(values: pd.Series, *, as_of: str | pd.Timestamp) -> pd.Series:
    """Month-end values of a daily series.

    Args:
        values: Daily observations indexed by date, finite.
        as_of: Date of the data. Months ending after it are incomplete and missing.

    Returns:
        One entry per calendar month from the first to the last month of ``values``,
        indexed by the last day of the month. NaN where the month has no valid value.

    Raises:
        TypeError: The index is not a DatetimeIndex.
        ValueError: Empty series, duplicate dates or values that are not finite.
    """
    _check(values, "values")
    values = values.sort_index()
    months = values.index.to_period("M")
    last_date = pd.Series(values.index, index=values.index).groupby(months).max()
    last_value = values.groupby(months).last()

    month_end = last_date.index.to_timestamp(how="end").normalize()
    valid = (last_date.to_numpy() >= (month_end - pd.Timedelta(days=MAX_DAYS_BEFORE_MONTH_END))) & (month_end <= pd.Timestamp(as_of))
    result = pd.Series(np.where(valid, last_value.to_numpy(), np.nan), index=month_end, name=values.name)

    all_months = pd.period_range(months.min(), months.max(), freq="M").to_timestamp(how="end").normalize()
    return result.reindex(all_months)


def monthly_log_returns(month_end: pd.Series) -> pd.Series:
    """Log returns between neighbouring month-end values (prices, e.g. of the green Federal bond).

    Args:
        month_end: Result of ``month_end_values`` for a series of positive values.

    Returns:
        Same index; NaN for the first month and wherever one of the two months is missing.

    Raises:
        ValueError: Index is not one entry per consecutive month end, or a value is not positive.
    """
    _check_monthly(month_end)
    present = month_end.dropna()
    if (present <= 0).any():
        raise ValueError("month-end values for log returns must be positive")
    return np.log(month_end).diff()


def monthly_changes(month_end: pd.Series) -> pd.Series:
    """Differences between neighbouring month-end values (yield, in percentage points).

    Args:
        month_end: Result of ``month_end_values``, e.g. a yield in percent.

    Returns:
        Same index; NaN for the first month and wherever one of the two months is missing.

    Raises:
        ValueError: Index is not one entry per consecutive month end.
    """
    _check_monthly(month_end)
    return month_end.diff()


class CommonMonths(NamedTuple):
    """Result of ``common_months``.

    Attributes:
        months: Month ends where every series has a value.
        start, end: First and last of ``months``.
        start_limited_by: Series whose first value is the latest (they set ``start``).
        end_limited_by: Series whose last value is the earliest (they set ``end``).
        gaps: Month ends between ``start`` and ``end`` that are missing in at least one series.
    """

    months: pd.DatetimeIndex
    start: pd.Timestamp
    end: pd.Timestamp
    start_limited_by: tuple[str, ...]
    end_limited_by: tuple[str, ...]
    gaps: pd.DatetimeIndex


def common_months(series: Mapping[str, pd.Series]) -> CommonMonths:
    """Months in which every series has a value, and which series limit start and end.

    Args:
        series: Monthly series by name, e.g. bond returns and yield changes. NaN = missing.

    Returns:
        ``CommonMonths``.

    Raises:
        ValueError: No series, a series without any value, or no common month.
    """
    if not series:
        raise ValueError("need at least one series")
    present = {name: s.dropna().index for name, s in series.items()}
    empty = [name for name, idx in present.items() if idx.empty]
    if empty:
        raise ValueError(f"series without any value: {empty}")

    months = None
    for idx in present.values():
        months = idx if months is None else months.intersection(idx)
    months = months.sort_values()
    if months.empty:
        raise ValueError("the series have no month in common")

    first = {name: idx.min() for name, idx in present.items()}
    last = {name: idx.max() for name, idx in present.items()}
    latest_start, earliest_end = max(first.values()), min(last.values())
    span = pd.period_range(months[0], months[-1], freq="M").to_timestamp(how="end").normalize()
    return CommonMonths(
        months=months,
        start=months[0],
        end=months[-1],
        start_limited_by=tuple(name for name, d in first.items() if d == latest_start),
        end_limited_by=tuple(name for name, d in last.items() if d == earliest_end),
        gaps=span.difference(months),
    )


def _check(values: pd.Series, name: str) -> None:
    if not isinstance(values.index, pd.DatetimeIndex):
        raise TypeError(f"{name} must be indexed by date, got {type(values.index).__name__}")
    if values.empty:
        raise ValueError(f"{name} is empty")
    if not values.index.is_unique:
        raise ValueError(f"{name} has duplicate dates")
    if not np.isfinite(values.to_numpy(dtype="float64")).all():
        raise ValueError(f"{name} must hold only finite values")


def _check_monthly(month_end: pd.Series) -> None:
    index = month_end.index
    if not isinstance(index, pd.DatetimeIndex) or index.empty:
        raise ValueError("month_end must be a non-empty series indexed by month-end dates")
    expected = pd.period_range(index[0], index[-1], freq="M").to_timestamp(how="end").normalize()
    if not index.equals(expected):
        raise ValueError("month_end must have one entry per consecutive month end (use month_end_values)")
