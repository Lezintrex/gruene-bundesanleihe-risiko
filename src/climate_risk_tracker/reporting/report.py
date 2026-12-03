"""Rendering of the baseline table as a Markdown report and a comparison plot (issue #15).

Only presentation lives here; the numbers come from ``baseline.baseline_table``.
Report texts are German like the rest of the documentation.

The plot is built on ``matplotlib.figure.Figure`` without pyplot, so it needs no GUI
backend and works the same in a terminal, in CI and in tests.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from climate_risk_tracker.analysis.baseline import PERIOD_COMMON, PERIOD_FULL
from climate_risk_tracker.data.validation import Severity

PERIOD_LABELS = {PERIOD_FULL: "volle Historie", PERIOD_COMMON: "gemeinsamer Zeitraum"}

# Categorical colours in fixed order (slot 1 blue, slot 2 orange, slot 3 aqua), assigned by
# series position, never by value. The three pass the colour-vision checks of the palette
# for any pair; orange and aqua lie below 3:1 contrast on white, so every bar carries its
# value as a label. Text and grid in neutral inks, never in a series colour.
SERIES_COLORS = ("#257de0", "#f47230", "#00b894")
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e5e5e5"
LEGEND_STRIP = 0.07  # share of the figure height for the legend
SOURCE_STRIP = 0.04  # share of the figure height for the source line

_TABLE_HEADER = (
    "Reihe",
    "Zeitraum",
    "Von",
    "Bis",
    "Renditen",
    "Volatilität p. a.",
    "Max. Drawdown",
    "Hochpunkt",
    "Tiefpunkt",
    "Erholt am",
)


def format_percent(fraction: float) -> str:
    """German percent with two decimals: -0.1234 -> ``"-12,34 %"``."""
    return f"{fraction * 100:.2f} %".replace(".", ",")


def markdown_table(table: pd.DataFrame) -> str:
    """The baseline table as a Markdown table, one line per series and period.

    Args:
        table: Result of ``baseline_table``.

    Returns:
        Markdown text without trailing newline.
    """
    lines = ["| " + " | ".join(_TABLE_HEADER) + " |", "|" + "|".join("---:" if h in _NUMERIC else "---" for h in _TABLE_HEADER) + "|"]
    for row in table.itertuples(index=False):
        cells = (
            row.series,
            PERIOD_LABELS[row.period],
            _iso(row.start),
            _iso(row.end),
            f"{row.n_returns:,}".replace(",", "."),
            format_percent(row.volatility),
            format_percent(row.max_drawdown),
            _iso(row.drawdown_peak),
            _iso(row.drawdown_trough),
            "nicht erholt" if pd.isna(row.drawdown_recovery) else _iso(row.drawdown_recovery),
        )
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def baseline_figure(
    table: pd.DataFrame,
    *,
    title: str = "Baseline-Kennzahlen aus täglichen Log-Renditen",
    source: str | None = None,
) -> Figure:
    """Bar chart of the baseline measures: one panel per measure, never a second y-axis.

    Within a panel, the bar groups are the periods and the bars are the series.

    Args:
        table: Result of ``baseline_table`` with at most ``len(SERIES_COLORS)`` series.
        title: Figure title. Say so here if the data is synthetic, because the image may be
            seen without the report around it.
        source: Source line in the lower left corner, e.g. "Quelle: Deutsche Bundesbank,
            eigene Berechnungen", or None for no line. Belongs in the image for the same
            reason as the title (ADR-0010).

    Returns:
        The figure; save it with ``fig.savefig(path)``.

    Raises:
        ValueError: More series than colours.
    """
    series = list(dict.fromkeys(table["series"]))
    if len(series) > len(SERIES_COLORS):
        raise ValueError(f"at most {len(SERIES_COLORS)} series can be plotted, got {len(series)}")
    periods = [PERIOD_FULL, PERIOD_COMMON]
    common = table[table["period"] == PERIOD_COMMON].iloc[0]
    group_labels = ["volle Historie\n(je Reihe eigener Beginn)", f"gemeinsamer Zeitraum\n{_de(common.start)} bis {_de(common.end)}"]

    fig = Figure(figsize=(10, 4.8), dpi=150, layout="constrained")
    axes = fig.subplots(1, 2)
    width = 0.8 / len(series)
    for ax, column, panel_title in zip(axes, ("volatility", "max_drawdown"), ("Volatilität p. a.", "Maximaler Drawdown"), strict=True):
        for i, name in enumerate(series):
            heights = [table[(table["series"] == name) & (table["period"] == p)][column].iloc[0] for p in periods]
            positions = [g + (i - (len(series) - 1) / 2) * width for g in range(len(periods))]
            bars = ax.bar(
                positions,
                heights,
                width=width,
                color=SERIES_COLORS[i],
                edgecolor="white",
                linewidth=2,
                label=name,
            )
            ax.bar_label(bars, labels=[format_percent(h) for h in heights], padding=3, fontsize=8, color=TEXT_PRIMARY)
        ax.set_title(panel_title, loc="left", fontsize=11, color=TEXT_PRIMARY)
        ax.set_xticks(range(len(periods)), group_labels, fontsize=8, color=TEXT_SECONDARY)
        ax.axhline(0, color=TEXT_SECONDARY, linewidth=0.8)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))  # whole percent steps
        ax.yaxis.set_major_formatter(lambda y, _: f"{y * 100:.0f} %")
        ax.tick_params(axis="y", labelsize=8, colors=TEXT_SECONDARY, length=0)
        ax.tick_params(axis="x", length=0)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left", "bottom"):
            ax.spines[side].set_visible(False)
        ax.margins(y=0.15)

    # Legend and source line sit in fixed strips at the bottom; the layout only uses the rest.
    source_strip = SOURCE_STRIP if source is not None else 0.0
    fig.get_layout_engine().set(rect=(0, source_strip + LEGEND_STRIP, 1, 1 - source_strip - LEGEND_STRIP))
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="center",
        bbox_to_anchor=(0.5, source_strip + LEGEND_STRIP / 2),
        ncols=len(series),
        frameon=False,
        fontsize=9,
    )
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=TEXT_PRIMARY)
    if source is not None:
        fig.text(0.01, source_strip / 2, source, ha="left", va="center", fontsize=8, color=TEXT_SECONDARY)
    return fig


def render_report(
    table: pd.DataFrame,
    *,
    created: date,
    data_note: str,
    image: str | None = None,
    findings: Mapping[str, pd.DataFrame] | None = None,
    validation_file: str | None = None,
    notes: Sequence[str] = (),
    source: str | None = None,
    reading_notes: Sequence[str] = (),
) -> str:
    """Complete Markdown report: table, plot, reading notes and data checks.

    Args:
        table: Result of ``baseline_table``.
        created: Date the report was created.
        data_note: Where the data comes from and how it may be used, shown below the
            heading, e.g. that values derived from licensed data stay local.
        image: File name of the plot relative to the report, or None for no plot.
        findings: Result of ``validate_daily`` per series name, or None to leave out the
            data-check section.
        validation_file: File name of the full validation report, mentioned if given.
        notes: Further lines for the data-check section, e.g. missing trading days.
        source: Source line shown directly below the table, or None for no line.
        reading_notes: Further reading notes about the series, each a Markdown line
            without the leading dash, e.g. how a constructed series is built.

    Returns:
        Markdown text ending in a newline.
    """
    common = table[table["period"] == PERIOD_COMMON].iloc[0]
    lines = [
        "# Baseline-Report",
        "",
        f"Erstellt am {_de(created)}. {data_note}",
        "",
        "## Kennzahlen",
        "",
        markdown_table(table),
        "",
    ]
    if source is not None:
        lines += [source, ""]
    if image is not None:
        lines += [f"![Baseline-Kennzahlen]({image})", ""]
    lines += [
        "## Lesehinweise",
        "",
        "- **Volatilität p. a.:** Standardabweichung der täglichen Log-Renditen (Stichprobe), mal Wurzel aus 252.",
        "- **Max. Drawdown:** größter Verlust vom bisherigen Höchststand bis zum Tiefpunkt, berechnet auf den Werten.",
        "- **Volle Historie:** jede Reihe ab ihrem ersten Wert. Die Zeiträume sind verschieden, die Zahlen deshalb nicht direkt vergleichbar.",
        f"- **Gemeinsamer Zeitraum:** {_de(common.start)} bis {_de(common.end)}, für alle Reihen gleich.",
    ]
    lines += [f"- {note}" for note in reading_notes]
    if findings is not None or notes:
        lines += ["", "## Datenprüfung", ""]
        for name, frame in (findings or {}).items():
            counts = {s: int((frame["severity"] == s).sum()) for s in Severity}
            lines.append(f"- {name}: {counts[Severity.ERROR]} Fehler, {counts[Severity.WARNING]} Warnungen, {counts[Severity.INFO]} Hinweise")
        lines += [f"- {note}" for note in notes]
        if validation_file is not None:
            lines += ["", f"Einzelheiten in `{validation_file}`. Die Prüfung meldet nur, sie ändert keine Daten (Issue #9)."]
    return "\n".join(lines) + "\n"


def write_report(report: str, figure: Figure | None, directory: Path, *, report_name: str, image_name: str) -> list[Path]:
    """Write the report and, if given, the plot into ``directory`` (created if missing).

    Returns:
        Paths of the written files.
    """
    directory.mkdir(parents=True, exist_ok=True)
    written = [directory / report_name]
    written[0].write_text(report, encoding="utf-8")
    if figure is not None:
        written.append(directory / image_name)
        figure.savefig(written[1], facecolor="white")
    return written


_NUMERIC = {"Renditen", "Volatilität p. a.", "Max. Drawdown"}


def _iso(timestamp: pd.Timestamp) -> str:
    return timestamp.date().isoformat()


def _de(day: pd.Timestamp | date) -> str:
    return f"{day.day:02d}.{day.month:02d}.{day.year}"
