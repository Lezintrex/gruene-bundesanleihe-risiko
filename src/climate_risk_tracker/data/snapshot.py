"""Local snapshots of ECB series and their comparison (issue #43, ADR-0008).

Every request of a series can be stored as a snapshot: ``date``, ``value`` and
``status`` (``OBS_STATUS``) as returned at that time. Comparing a snapshot with the
previous one shows revised values, status changes (e.g. ``P`` -> ``A``) and periods
that were added or removed. Revisions become visible from the first snapshot on; earlier
states cannot be reconstructed (ADR-0008, E2).

Snapshots are stored as CSV under ``snapshots/ezb/<series name>/``, one file per request,
named after the request time in UTC (``2026-11-29T124357Z.csv``). ``snapshots/`` is
ignored by git.
"""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from climate_risk_tracker.data.ecb_client import DEFAULT_TIMEOUT, fetch
from climate_risk_tracker.data.series import EcbSeries

SNAPSHOT_DIR = Path("snapshots/ezb")
_STAMP = "%Y-%m-%dT%H%M%SZ"
_COLUMNS = ["date", "value", "status"]


def take_snapshot(series: EcbSeries, *, timeout: float = DEFAULT_TIMEOUT) -> pd.DataFrame:
    """Request a series with its observation status.

    Returns:
        DataFrame with columns ``date``, ``value`` and ``status``.

    Raises:
        EcbError and subclasses: As in ``ecb_client.fetch``.
    """
    return fetch(series.dataflow, series.key, series.start, timeout=timeout, with_status=True)[_COLUMNS]


def save_snapshot(frame: pd.DataFrame, name: str, as_of: pd.Timestamp, directory: Path = SNAPSHOT_DIR) -> Path:
    """Store a snapshot as ``directory/name/<as_of in UTC>.csv``.

    Args:
        frame: Result of ``take_snapshot``.
        name: Series name, e.g. ``EcbSeries.name``.
        as_of: Time of the request, with time zone.

    Returns:
        Path of the written file.

    Raises:
        ValueError: ``as_of`` has no time zone, or a snapshot with this time exists.
    """
    if as_of.tzinfo is None:
        raise ValueError("as_of needs a time zone, so snapshot times can be ordered")
    path = directory / name / f"{as_of.tz_convert('UTC').strftime(_STAMP)}.csv"
    if path.exists():
        raise ValueError(f"snapshot already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    frame[_COLUMNS].to_csv(path, index=False, date_format="%Y-%m-%d")
    return path


def snapshot_time(path: Path) -> pd.Timestamp:
    """Request time of a snapshot, read from its file name (UTC)."""
    return pd.Timestamp(pd.to_datetime(path.stem, format=_STAMP), tz="UTC")


def list_snapshots(name: str, directory: Path = SNAPSHOT_DIR) -> list[Path]:
    """Snapshots of a series, oldest first."""
    return sorted((directory / name).glob("*.csv"), key=snapshot_time)


def load_snapshot(path: Path) -> pd.DataFrame:
    """Read a snapshot written by ``save_snapshot``."""
    frame = pd.read_csv(path, parse_dates=["date"], dtype={"value": "float64", "status": "string"})
    return frame[_COLUMNS]


class Comparison(NamedTuple):
    """Result of ``compare_snapshots``.

    Attributes:
        changed_values: Periods present in both snapshots whose value changed, with
            columns ``old``, ``new`` and ``difference`` (new - old), indexed by date.
        changed_status: Periods present in both snapshots whose status changed, with
            columns ``old`` and ``new``, indexed by date.
        added: Periods only in the new snapshot.
        removed: Periods only in the old snapshot.
    """

    changed_values: pd.DataFrame
    changed_status: pd.DataFrame
    added: pd.DatetimeIndex
    removed: pd.DatetimeIndex

    @property
    def max_abs_difference(self) -> float:
        """Largest absolute change of a value, 0.0 if no value changed."""
        return float(self.changed_values["difference"].abs().max()) if len(self.changed_values) else 0.0

    @property
    def unchanged(self) -> bool:
        """True if no value or status changed and no period was added or removed."""
        return self.changed_values.empty and self.changed_status.empty and self.added.empty and self.removed.empty


def compare_snapshots(old: pd.DataFrame, new: pd.DataFrame) -> Comparison:
    """Compare two snapshots of the same series period by period.

    Values count as changed if they differ by more than floating-point noise. A missing
    status counts as its own value, so ``<NA>`` -> ``A`` is a status change.

    Args:
        old, new: Snapshots with columns ``date``, ``value`` and ``status``.

    Returns:
        ``Comparison``.

    Raises:
        ValueError: A snapshot has duplicate dates.
    """
    old_i, new_i = _indexed(old, "old"), _indexed(new, "new")
    common = old_i.index.intersection(new_i.index)
    o, n = old_i.loc[common], new_i.loc[common]

    value_changed = ~np.isclose(o["value"], n["value"], rtol=1e-12, atol=0.0)
    changed_values = pd.DataFrame(
        {"old": o["value"][value_changed], "new": n["value"][value_changed]},
    )
    changed_values["difference"] = changed_values["new"] - changed_values["old"]

    status_changed = o["status"].fillna("<NA>") != n["status"].fillna("<NA>")
    changed_status = pd.DataFrame({"old": o["status"][status_changed], "new": n["status"][status_changed]})

    return Comparison(
        changed_values=changed_values,
        changed_status=changed_status,
        added=new_i.index.difference(old_i.index),
        removed=old_i.index.difference(new_i.index),
    )


def format_comparison(name: str, comparison: Comparison, old_time: pd.Timestamp, new_time: pd.Timestamp) -> str:
    """Readable summary of a comparison, one block per series."""
    lines = [f"{name}: Abruf {old_time:%Y-%m-%d %H:%M} UTC verglichen mit {new_time:%Y-%m-%d %H:%M} UTC"]
    if comparison.unchanged:
        return "\n".join([*lines, "  keine Änderungen"])
    cv, cs = comparison.changed_values, comparison.changed_status
    if len(cv):
        largest = cv["difference"].abs().idxmax()
        lines.append(f"  geänderte Werte: {len(cv)}, größte Abweichung {comparison.max_abs_difference:g} am {largest.date()}")
        lines += [f"    {d.date()}: {row.old:g} -> {row.new:g} ({row.difference:+g})" for d, row in cv.iterrows()]
    if len(cs):
        lines.append(f"  geänderter Status: {len(cs)}")
        lines += [f"    {d.date()}: {_s(row.old)} -> {_s(row.new)}" for d, row in cs.iterrows()]
    if len(comparison.added):
        lines.append(f"  neue Perioden: {len(comparison.added)} ({_span(comparison.added)})")
    if len(comparison.removed):
        lines.append(f"  weggefallene Perioden: {len(comparison.removed)} ({_span(comparison.removed)})")
    return "\n".join(lines)


def _indexed(frame: pd.DataFrame, label: str) -> pd.DataFrame:
    indexed = frame.set_index("date")[["value", "status"]]
    if not indexed.index.is_unique:
        raise ValueError(f"{label} snapshot has duplicate dates")
    return indexed.sort_index()


def _span(dates: pd.DatetimeIndex) -> str:
    first, last = dates.min().date(), dates.max().date()
    return str(first) if first == last else f"{first} bis {last}"


def _s(status: object) -> str:
    return "<NA>" if pd.isna(status) else str(status)
