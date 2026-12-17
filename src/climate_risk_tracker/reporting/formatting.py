"""German number and date formatting shared by all reports (issue #143).

Report texts are German: decimal comma, dot as thousands separator, dates as DD.MM.YYYY.
Formatting is the last step; the numbers come unrounded from the analysis modules.
"""

from __future__ import annotations

import math
from datetime import date

import pandas as pd

MISSING = "–"
_MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")


def format_number(value: float, decimals: int) -> str:
    """German decimal number: 4.1308 with 2 decimals -> ``"4,13"``.

    NaN becomes ``"–"``. A value that rounds to zero is shown without a minus sign.
    """
    if math.isnan(value):
        return MISSING
    text = f"{value:.{decimals}f}"
    if text.startswith("-") and float(text) == 0:
        text = text[1:]
    return text.replace(".", ",")


def format_whole(number: int) -> str:
    """Whole number with a dot as thousands separator: 7191 -> ``"7.191"``."""
    return f"{number:,}".replace(",", ".")


def format_percent(fraction: float) -> str:
    """German percent with two decimals: -0.1234 -> ``"-12,34 %"``."""
    return f"{format_number(fraction * 100, 2)} %"


def format_signed(value: float, decimals: int) -> str:
    """German number with explicit sign: 0.5 -> ``"+0,50"``; exactly zero without sign."""
    if value == 0:
        return format_number(0.0, decimals)
    return ("+" if value > 0 else "-") + format_number(abs(value), decimals)


def format_level(level: float) -> str:
    """Confidence level as whole percent: 0.99 -> ``"99 %"``."""
    return f"{level * 100:.0f} %"


def format_date(day: pd.Timestamp | date) -> str:
    """German date: 2026-11-30 -> ``"30.11.2026"``."""
    return f"{day.day:02d}.{day.month:02d}.{day.year}"


def format_month(day: pd.Timestamp | date) -> str:
    """German month and year: 2026-11-30 -> ``"November 2026"``."""
    return f"{_MONTHS[day.month - 1]} {day.year}"


def format_tick(value: float, max_decimals: int) -> str:
    """Axis label with as few decimals as needed, at most ``max_decimals``; never ``"-0"``.

    With ``max_decimals=1``: 2.0 -> ``"2"``, 0.25 -> ``"0,2"``, -0.04 -> ``"0"``.
    """
    rounded = round(value, max_decimals)
    if rounded == 0:
        return "0"
    decimals = next(d for d in range(max_decimals + 1) if round(rounded, d) == rounded)
    return format_number(rounded, decimals)
