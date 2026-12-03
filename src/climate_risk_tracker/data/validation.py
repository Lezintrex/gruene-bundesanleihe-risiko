"""Plausibility checks for daily series. Findings are reported, never repaired (issue #9).

Checked series: bond prices from the Bundesbank monthly files (value), the Bundesbank
5-year spot rate BBSIS (rate) and the ECB yield YC (rate). Monthly and quarterly series
are out of scope.

Findings are a DataFrame with one row per finding:

- ``date``: date the finding refers to, NaT for findings about the whole series
- ``check``: name of the check, one of ``CHECKS``
- ``severity``: ``Severity.ERROR`` (data unusable), ``WARNING`` (probably a problem) or
  ``INFO`` (worth a look, often genuine)
- ``detail``: human-readable description with the values involved
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

import numpy as np
import pandas as pd

FINDING_COLUMNS = ("date", "check", "severity", "detail")
CHECKS = ("too_short", "duplicate_date", "unsorted", "not_finite", "not_positive", "gap", "jump", "stale")
KINDS = ("value", "rate")


class Severity(StrEnum):
    """How serious a finding is. Ordered from most to least serious."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


def validate_daily(
    series: pd.Series,
    *,
    kind: Literal["value", "rate"],
    long_gap: int = 4,
    jump_factor: float = 6.0,
    jump_window: int = 250,
    stale_run: int = 2,
) -> pd.DataFrame:
    """Check a daily series and return all findings. The series is not changed.

    Structural checks run first (too short, duplicate dates, unsorted dates, missing or
    infinite values, and for values: values <= 0). If any of them finds an error, only
    those errors are returned: gaps, jumps and stale values cannot be judged on broken data.

    Content checks:

    - gap: weekdays (Mon to Fri) without an observation. Every gap is INFO; a gap of
      ``long_gap`` or more consecutive weekdays is a WARNING. Holidays also show up as
      gaps; without an exchange calendar they cannot be told apart from missing data.
    - jump: a change whose absolute size is larger than ``jump_factor`` times the sample
      standard deviation (ddof = 1) of the ``jump_window`` changes before it (INFO). The
      window ends the day before, so a jump does not inflate its own yardstick. Changes are
      log returns for values and differences for rates. The first ``jump_window`` changes
      cannot be checked; one INFO finding without date says so. Windows without any
      movement (standard deviation 0) are left to the stale check.
    - stale: ``stale_run`` or more zero changes in a row, i.e. at least ``stale_run + 1``
      equal values (INFO, dated at the first of the equal values). Single zero changes are
      counted in one INFO finding without date.

    Args:
        series: Daily observations indexed by date.
        kind: ``"value"`` for prices and index levels (must be positive; changes are log
            returns), ``"rate"`` for interest rates (may be zero or negative; changes are
            differences). No default: a wrong default would hide negative values or apply
            logs to rates.
        long_gap: Consecutive missing weekdays from which a gap is a WARNING. Default 4:
            longer than any regular holiday sequence in the Bundesbank series, which is
            24 to 26 December (3 weekdays) in years where all three are weekdays (issue #101).
        jump_factor: Multiple of the trailing standard deviation from which a change is
            reported. Default 6: practically impossible under a normal distribution, so
            every hit is worth a look.
        jump_window: Number of preceding changes for the standard deviation. Default 250,
            the window of the baseline model (ADR-0001).
        stale_run: Number of consecutive zero changes from which they are reported.
            Default 2, i.e. three equal values in a row.

    Returns:
        Findings with columns ``FINDING_COLUMNS``, sorted by date (NaT first) and severity.
        Empty if nothing was found.

    Raises:
        TypeError: ``series`` is not a numeric Series with a DatetimeIndex.
        ValueError: ``kind`` is unknown or a threshold is out of range.
    """
    _check_call(series, kind, long_gap, jump_factor, jump_window, stale_run)
    findings = _structural_findings(series, kind)
    if not findings:
        changes = _changes(series, kind)
        findings = [
            *_gap_findings(series.index, long_gap),
            *_jump_findings(changes, jump_factor, jump_window),
            *_stale_findings(series, changes, stale_run),
        ]
    return _to_frame(findings)


def format_report(findings: pd.DataFrame, name: str, *, max_lines_per_check: int = 10) -> str:
    """Render findings as plain text for reading in a terminal or a report.

    Errors and warnings are listed in full. Undated INFO findings (about the whole series)
    are always listed; dated INFO findings up to ``max_lines_per_check`` per check, followed
    by the number of further findings.

    Args:
        findings: Result of ``validate_daily``.
        name: Name of the series for the heading, e.g. ``"Grüne Bundesanleihe 2030"``.
        max_lines_per_check: Maximum number of dated INFO lines per check.

    Returns:
        Multi-line text. States explicitly when there are no findings.
    """
    counts = {severity: int((findings["severity"] == severity).sum()) for severity in Severity}
    lines = [
        f"Validation report: {name}",
        f"Findings: {_plural(counts[Severity.ERROR], 'error')}, {_plural(counts[Severity.WARNING], 'warning')}, {counts[Severity.INFO]} info",
    ]
    if findings.empty:
        lines.append("No findings.")
        return "\n".join(lines)

    for severity in Severity:
        for check in CHECKS:
            group = findings[(findings["severity"] == severity) & (findings["check"] == check)]
            if group.empty:
                continue
            if severity == Severity.INFO:
                undated = group[group["date"].isna()]
                shown = pd.concat([undated, group[group["date"].notna()].head(max_lines_per_check)])
            else:
                shown = group
            lines.append("")
            lines.append(f"[{severity}] {check}")
            for date, detail in zip(shown["date"], shown["detail"], strict=True):
                label = "(series)  " if pd.isna(date) else date.date().isoformat()
                lines.append(f"  {label}  {detail}")
            if len(group) > len(shown):
                lines.append(f"  ... and {len(group) - len(shown)} more")
    return "\n".join(lines)


_SEVERITY_ORDER = {severity: rank for rank, severity in enumerate(Severity)}


def _check_call(series: pd.Series, kind: str, long_gap: int, jump_factor: float, jump_window: int, stale_run: int) -> None:
    if not isinstance(series, pd.Series):
        raise TypeError(f"series must be a pd.Series, got {type(series).__name__}")
    if not isinstance(series.index, pd.DatetimeIndex):
        raise TypeError(f"series must have a DatetimeIndex, got {type(series.index).__name__}")
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        raise TypeError(f"series must have numeric values, got dtype {series.dtype}")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}, got {kind!r}")
    if long_gap < 1:
        raise ValueError(f"long_gap must be at least 1, got {long_gap}")
    if not jump_factor > 0:
        raise ValueError(f"jump_factor must be positive, got {jump_factor}")
    if jump_window < 2:
        raise ValueError(f"jump_window must be at least 2, got {jump_window}")
    if stale_run < 1:
        raise ValueError(f"stale_run must be at least 1, got {stale_run}")


def _finding(date: pd.Timestamp | None, check: str, severity: Severity, detail: str) -> tuple:
    return (pd.NaT if date is None else date, check, severity, detail)


def _structural_findings(series: pd.Series, kind: str) -> list[tuple]:
    if len(series) < 2:
        return [_finding(None, "too_short", Severity.ERROR, f"{len(series)} observation(s), at least 2 needed")]
    findings = []
    index = series.index
    for date in index[index.duplicated()].unique():
        findings.append(_finding(date, "duplicate_date", Severity.ERROR, f"date occurs {int((index == date).sum())} times"))
    previous = index[:-1]
    for before, date in zip(previous[index[1:] < previous], index[1:][index[1:] < previous], strict=True):
        findings.append(_finding(date, "unsorted", Severity.ERROR, f"follows the later date {before.date().isoformat()}"))
    not_finite = ~np.isfinite(series)
    for date, value in series[not_finite].items():
        findings.append(_finding(date, "not_finite", Severity.ERROR, f"value is {value}"))
    if kind == "value":
        for date, value in series[(series <= 0) & ~not_finite].items():
            findings.append(_finding(date, "not_positive", Severity.ERROR, f"value {value} <= 0"))
    return findings


def _gap_findings(index: pd.DatetimeIndex, long_gap: int) -> list[tuple]:
    findings = []
    days = index.values.astype("datetime64[D]")
    missing = np.busday_count(days[:-1], days[1:]) - 1
    for start, end, count in zip(index[:-1], index[1:], missing, strict=True):
        if count < 1:
            continue
        first = start + pd.offsets.BDay(1)
        last = end - pd.offsets.BDay(1)
        severity = Severity.WARNING if count >= long_gap else Severity.INFO
        noun = "weekday" if count == 1 else "weekdays"
        period = "" if count == 1 else f" ({first.date().isoformat()} to {last.date().isoformat()})"
        findings.append(_finding(first, "gap", severity, f"{count} missing {noun}{period}"))
    return findings


def _changes(series: pd.Series, kind: str) -> pd.Series:
    """Day-to-day changes: log returns for values, differences for rates. First date dropped."""
    if kind == "value":
        return np.log(series / series.shift(1)).iloc[1:]
    return series.diff().iloc[1:]


def _jump_findings(changes: pd.Series, jump_factor: float, jump_window: int) -> list[tuple]:
    if len(changes) <= jump_window:
        return [_finding(None, "jump", Severity.INFO, f"not checked: {len(changes)} changes, a window of {jump_window} is needed")]
    last_unchecked = changes.index[jump_window - 1].date().isoformat()
    findings = [_finding(None, "jump", Severity.INFO, f"first {jump_window} changes (up to {last_unchecked}) not checked: no full window")]
    trailing_std = changes.rolling(jump_window, min_periods=jump_window).std(ddof=1).shift(1)
    # A window without any movement (std 0) is left to the stale check; dividing by 0 says nothing.
    is_jump = (trailing_std > 0) & (changes.abs() > jump_factor * trailing_std)
    for date, change in changes[is_jump].items():
        std = trailing_std.loc[date]
        findings.append(_finding(date, "jump", Severity.INFO, f"change {change:+.4f} is {abs(change) / std:.1f} x the trailing std {std:.4f}"))
    return findings


def _stale_findings(series: pd.Series, changes: pd.Series, stale_run: int) -> list[tuple]:
    is_zero = (changes == 0).to_numpy()
    findings = []
    singles = 0
    run_start = None
    for position, zero in enumerate([*is_zero, False]):
        if zero and run_start is None:
            run_start = position
        elif not zero and run_start is not None:
            length = position - run_start
            if length >= stale_run:
                first, last = series.index[run_start], series.index[position]
                period = f"{first.date().isoformat()} to {last.date().isoformat()}"
                findings.append(_finding(first, "stale", Severity.INFO, f"{length + 1} equal values {series.iloc[run_start]} from {period}"))
            else:
                singles += length
            run_start = None
    if singles:
        findings.append(_finding(None, "stale", Severity.INFO, f"{singles} single unchanged value(s) not reported individually"))
    return findings


def _to_frame(findings: list[tuple]) -> pd.DataFrame:
    frame = pd.DataFrame(findings, columns=list(FINDING_COLUMNS))
    frame["date"] = pd.to_datetime(frame["date"])
    order = frame["severity"].map(_SEVERITY_ORDER)
    frame = frame.assign(_dated=frame["date"].notna(), _order=order)  # False (undated) sorts first
    frame = frame.sort_values(["_dated", "date", "_order"], kind="stable").drop(columns=["_dated", "_order"])
    return frame.reset_index(drop=True)


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"
