"""Link from a generated report to its hand-written, dated interpretation (issue #143).

Interpretations are written by hand, kept next to the report and never overwritten by a
script (CONTRIBUTING: the author writes the interpretation). Each holds a line
``Stichtag: DD.MM.YYYY``; the report links the file and warns if that date differs from the
cutoff of its numbers. Used by the backtest report (model comparison, #49), the green
premium (#104) and the interest-rate sensitivity (#50).
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from climate_risk_tracker.reporting.formatting import format_date

_CUTOFF_LINE = re.compile(r"^Stichtag:\s*(\d{2})\.(\d{2})\.(\d{4})\s*$", re.MULTILINE)


def interpretation_note(path: Path, cutoff: pd.Timestamp, *, missing: str) -> str:
    """Line for the report on the interpretation in ``path``.

    Args:
        path: The interpretation file next to the report.
        cutoff: Cutoff date of the numbers in the report.
        missing: Text shown if the file does not exist yet.

    Returns:
        ``missing``, a link with the cutoff, or a warning if the file names no cutoff or
        another one.
    """
    link = f"[{path.name}]({path.name})"
    if not path.exists():
        return missing
    match = _CUTOFF_LINE.search(path.read_text(encoding="utf-8"))
    if match is None:
        return f"**Achtung:** Die Deutung in {link} nennt keinen Stichtag. Sie ist zu prüfen und zu datieren."
    day, month, year = (int(part) for part in match.groups())
    written_for = pd.Timestamp(year=year, month=month, day=day)
    if written_for.normalize() != pd.Timestamp(cutoff).normalize():
        return (
            f"**Achtung:** Die Deutung in {link} bezieht sich auf den Stichtag {format_date(written_for)}, "
            f"die Zahlen dieses Reports auf den {format_date(cutoff)}. Sie ist zu prüfen und neu zu datieren."
        )
    return f"Deutung zum Stichtag {format_date(cutoff)}: {link}"
