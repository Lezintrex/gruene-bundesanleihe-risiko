"""Rendering of the model comparison as a report section and plots (issue #49).

Only presentation lives here; the numbers come from ``analysis.model_comparison``.
Report texts are German like the rest of the documentation.

Scaling happens here and only here (issue #96): QLIKE stays on the decimal scale of the
computation, because a change of scale only shifts it by a constant and leaves the
improvements unchanged; MSE is shown in percent^4 (times 10^8), because on the decimal
scale it is of the order 1e-10. The plots show volatilities, i.e. square roots of the
variance forecasts, against the absolute daily return, the square root of the proxy r_t^2
(ADR-0009, E4): on the variance scale a few extreme days would flatten everything else.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.dates import DateFormatter, YearLocator
from matplotlib.figure import Figure

from climate_risk_tracker.analysis.model_comparison import ComparisonTables
from climate_risk_tracker.reporting.backtest import PERIOD_LABELS, _de, _level, format_number, format_test, format_whole
from climate_risk_tracker.reporting.report import GRID, LEGEND_STRIP, SERIES_COLORS, SOURCE_STRIP, TEXT_PRIMARY, TEXT_SECONDARY, format_percent

MSE_SCALE = 1e8
"""MSE in percent^4: returns in percent (times 100), squared twice."""

INTERPRETATION_FILE = "deutung_modellvergleich.md"
"""Hand-written, dated interpretation next to the report; never overwritten by the script."""

NOTES = (
    "**Mittelwertannahme:** Die Baseline zieht den Fenstermittelwert ab, EWMA und GARCH rechnen mit Mittelwert null. Der "
    "Unterschied ist klein und in ADR-0009 unter „Betrachtete Alternativen“ begründet (Ergänzung vom 15.12.2026).",
    "**Verlustfunktionen:** QLIKE und MSE bewerten die Varianzprognose gegen die quadrierte Tagesrendite, einen verrauschten "
    "Proxy. Aussagekräftig ist der Vergleich zwischen den Modellen, nicht der einzelne Wert.",
    "**Teststärke:** Auf den gemeinsamen Tagen erkennt der Kupiec-Test bei 99 % eine um die Hälfte zu hohe Überschreitungsrate "
    "beim Anleihepaar nur mit einer Wahrscheinlichkeit von 0,37 beziehungsweise 0,38, bei der Bund-Referenz über die volle "
    "Historie mit 0,96 (ADR-0009, Ergänzung vom 03.12.2026).",
)
"""Notes shown inside the section, so that the reading notes of the M2 report stay unchanged."""
_CUTOFF_LINE = re.compile(r"^Stichtag:\s*(\d{2})\.(\d{2})\.(\d{4})\s*$", re.MULTILINE)


def periods_table(losses: pd.DataFrame) -> str:
    """One line per series and period: first and last common day and number of days."""
    lines = ["| Reihe | Zeitraum | Von | Bis | Gemeinsame Tage |", "|---|---|---|---|---:|"]
    for row in losses.drop_duplicates(["series", "period"]).itertuples(index=False):
        lines.append(f"| {row.series} | {PERIOD_LABELS[row.period]} | {_de(row.start)} | {_de(row.end)} | {format_whole(row.days)} |")
    return "\n".join(lines)


def loss_table(losses: pd.DataFrame) -> str:
    """One line per series, period and model: mean QLIKE and MSE and the improvement over the baseline."""
    lines = [
        "| Reihe | Zeitraum | Modell | QLIKE | Verbesserung QLIKE | MSE (%⁴) | Verbesserung MSE (%⁴) |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for row in losses.itertuples(index=False):
        lines.append(
            f"| {row.series} | {PERIOD_LABELS[row.period]} | {row.model} | {format_number(row.qlike, 4)} "
            f"| {_signed(row.qlike_improvement, 4)} | {format_number(row.mse * MSE_SCALE, 4)} "
            f"| {_signed(row.mse_improvement * MSE_SCALE, 4)} |"
        )
    return "\n".join(lines)


def var_table(var: pd.DataFrame) -> str:
    """One line per series, period, model and level: counts and the three tests of the normal VaR."""
    header = ("Reihe", "Zeitraum", "Modell", "Niveau", "Erwartet", "Beobachtet", "Quote", "Kupiec", "Unabhängigkeit", "Cond. Coverage")
    lines = ["| " + " | ".join(header) + " |", "|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in var.itertuples(index=False):
        cells = (
            row.series,
            PERIOD_LABELS[row.period],
            row.model,
            _level(row.level),
            format_number(row.expected, 1),
            format_whole(row.observed),
            format_percent(row.rate),
            format_test(row.kupiec_lr, row.kupiec_p),
            format_test(row.independence_lr, row.independence_p),
            format_test(row.cc_lr, row.cc_p),
        )
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def es_table(var: pd.DataFrame) -> str:
    """One line per series, period, model and level: mean loss and mean normal ES on exceedance days."""
    lines = [
        "| Reihe | Zeitraum | Modell | Niveau | Überschreitungstage | Mittlerer Verlust | Mittlere ES-Prognose |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for row in var.itertuples(index=False):
        loss = "–" if row.es_days == 0 else format_percent(row.mean_loss)
        es = "–" if row.es_days == 0 else format_percent(row.mean_es)
        cells = (row.series, PERIOD_LABELS[row.period], row.model, _level(row.level), format_whole(row.es_days), loss, es)
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def garch_table(garch: pd.DataFrame) -> str:
    """One line per series: estimates, problem estimates (G4) and the span of alpha + beta."""
    lines = [
        "| Reihe | Erste Prognose | Schätzungen | Nicht konvergiert | Randlösungen (verwendet) | α + β | Tage ohne Prognose |",
        "|---|---|---:|---:|---:|---|---:|",
    ]
    for row in garch.itertuples(index=False):
        span = f"{format_number(row.persistence_min, 3)} bis {format_number(row.persistence_max, 3)}"
        lines.append(
            f"| {row.series} | {_de(row.first_forecast)} | {format_whole(row.estimates)} | {format_whole(row.not_converged)} "
            f"| {format_whole(row.boundary)} ({format_whole(row.boundary_used)}) | {span} | {format_whole(row.days_without_forecast)} |"
        )
    return "\n".join(lines)


def comparison_figure(forecasts: dict[str, pd.DataFrame], *, title: str, source: str | None = None) -> Figure:
    """Daily volatility forecasts of the models as lines, absolute daily returns as grey dots.

    Args:
        forecasts: Frames of ``walk_forward`` by model name, all on the same days (the
            ``forecasts`` of ``ComparisonTables`` for one series, possibly cut to a period).
            At most ``len(SERIES_COLORS)`` models.
        title: Figure title; name the series, because the image may be seen without the report.
        source: Source line in the lower left corner, or None.

    Returns:
        The figure; save it with ``fig.savefig(path)``.

    Raises:
        ValueError: No model, more models than colours, or frames on different days.
    """
    if not forecasts:
        raise ValueError("no model to plot")
    if len(forecasts) > len(SERIES_COLORS):
        raise ValueError(f"at most {len(SERIES_COLORS)} models can be plotted, got {len(forecasts)}")
    frames = list(forecasts.values())
    if any(not frame.index.equals(frames[0].index) for frame in frames[1:]):
        raise ValueError("all forecasts must be on the same days")

    fig = Figure(figsize=(10, 4.8), dpi=150, layout="constrained")
    ax = fig.subplots()
    first = frames[0]
    ax.scatter(
        first.index,
        np.abs(first["log_return"]) * 100,
        s=4,
        color=TEXT_SECONDARY,
        alpha=0.35,
        linewidths=0,
        label="Betrag der Tagesrendite (Wurzel des Proxys)",
    )
    for color, (model, frame) in zip(SERIES_COLORS, forecasts.items(), strict=False):
        ax.plot(frame.index, frame["sigma"] * 100, color=color, linewidth=1.2, label=f"{model}: prognostizierte Tagesvolatilität")
    ax.set_ylabel("Prozent je Handelstag", fontsize=9, color=TEXT_SECONDARY)
    ax.yaxis.set_major_formatter(lambda y, _: format_number(y, 1))
    ax.xaxis.set_major_locator(YearLocator())
    ax.xaxis.set_major_formatter(DateFormatter("%Y"))
    ax.tick_params(axis="both", labelsize=8, colors=TEXT_SECONDARY, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(bottom=0)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)

    source_strip = SOURCE_STRIP if source is not None else 0.0
    legend_strip = 2 * LEGEND_STRIP
    fig.get_layout_engine().set(rect=(0, source_strip + legend_strip, 1, 1 - source_strip - legend_strip))
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="center", bbox_to_anchor=(0.5, source_strip + legend_strip / 2), ncols=2, frameon=False, fontsize=8)
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=TEXT_PRIMARY)
    if source is not None:
        fig.text(0.01, source_strip / 2, source, ha="left", va="center", fontsize=8, color=TEXT_SECONDARY)
    return fig


def interpretation_note(path: Path, cutoff: pd.Timestamp, *, missing: str = "Zum Modellvergleich gibt es noch keine Deutung.") -> str:
    """Line on the separately kept, dated interpretation (``INTERPRETATION_FILE``).

    The interpretation is written by hand and holds a line ``Stichtag: DD.MM.YYYY``. The
    report links it and warns if its cutoff differs from the cutoff of the numbers. Also
    used by the report on the green premium (#104), with its own ``missing`` text.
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
            f"**Achtung:** Die Deutung in {link} bezieht sich auf den Stichtag {_de(written_for)}, die Zahlen dieses Reports auf "
            f"den {_de(cutoff)}. Sie ist zu prüfen und neu zu datieren."
        )
    return f"Deutung zum Stichtag {_de(cutoff)}: {link}"


def render_comparison_section(
    tables: ComparisonTables,
    *,
    source: str,
    images: Sequence[tuple[str, str]],
    interpretation: str,
    without_garch: str | None = None,
) -> str:
    """Markdown section "Modellvergleich" for the backtest report, without trailing newline.

    Args:
        tables: Result of ``analysis.model_comparison.comparison_tables``.
        source: Source line shown below every table.
        images: (alt text, file name) of the plots, in the order to show.
        interpretation: Line from ``interpretation_note``.
        without_garch: Reason why GARCH is missing, or None if it ran.
    """
    scope = (
        "Verglichen werden Baseline, EWMA und GARCH(1,1) auf den Tagen, an denen alle drei eine Prognose haben (ab dem 501. Tag)"
        if without_garch is None
        else f"GARCH fehlt ({without_garch}). Verglichen werden Baseline und EWMA auf ihren gemeinsamen Tagen (ab dem 251. Tag)"
    )
    lines = [
        "## Modellvergleich (gemeinsame Prognosetage)",
        "",
        f"{scope}, für die Verlustfunktionen ebenso wie für den VaR-Backtest (ADR-0009, Ergänzung vom 15.12.2026). "
        "Die Zahlen der Baseline weichen deshalb von den Abschnitten oben ab, die ab dem 251. Tag rechnen.",
        "",
        periods_table(tables.losses),
        "",
        source,
        "",
        "### Verlustfunktionen",
        "",
        loss_table(tables.losses),
        "",
        "Mittelwerte über die gemeinsamen Tage. Verbesserung = Verlust der Baseline − Verlust des Modells; **positiv: Modell besser**. "
        f"QLIKE ist das Hauptkriterium (ADR-0009, E4); MSE in Prozent⁴ (×10⁸). {source}",
        "",
        "### VaR-Backtest je Modell (Normalverteilung)",
        "",
        var_table(tables.var),
        "",
        f"Normal-VaR mit dem σ des jeweiligen Modells und Mittelwert null. Teststatistik (LR) mit p-Wert; **fett**: abgelehnt. {source}",
        "",
        "### Expected Shortfall je Modell an Überschreitungstagen",
        "",
        es_table(tables.var),
        "",
        f"Beschreibender Vergleich, kein statistischer Test (ADR-0009, E3). {source}",
    ]
    if not tables.garch.empty:
        lines += [
            "",
            "### GARCH-Schätzungen",
            "",
            garch_table(tables.garch),
            "",
            "Randlösung: α < 0,001 oder α + β > 0,999; sie wird verwendet und gezählt. Nicht konvergierte Schätzungen werden nicht "
            f"verwendet; α + β über die verwendeten Schätzungen (ADR-0009, Ergänzung vom 03.12.2026, G4). {source}",
        ]
    lines += ["", "### Prognosen gegen den Betrag der Tagesrendite", ""]
    for alt, file_name in images:
        lines += [f"![{alt}]({file_name})", ""]
    lines += [
        "Linien: prognostizierte Tagesvolatilität √h_t je Modell. Graue Punkte: Betrag der Tagesrendite |r_t|, die Wurzel des "
        "Proxys r_t². Ein einzelner Punkt ist keine Messung der Volatilität (ADR-0009, E4).",
        "",
        "### Hinweise",
        "",
        *(f"- {note}" for note in NOTES),
        "",
        "### Deutung",
        "",
        interpretation,
    ]
    return "\n".join(lines)


def _signed(value: float, decimals: int) -> str:
    """German number with explicit sign for improvements; exactly zero without sign."""
    if value == 0:
        return format_number(0.0, decimals)
    return ("+" if value > 0 else "-") + format_number(abs(value), decimals)
