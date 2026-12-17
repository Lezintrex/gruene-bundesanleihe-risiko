"""Rendering of the interest-rate sensitivity as a report with one plot (issue #50).

Only presentation lives here; the numbers come from ``analysis.interest_sensitivity``.
Report texts are German like the rest of the documentation. Rounding and scaling happen here
and only here: the slope stays a log return per percentage point (four decimals); the
intercept and the plot show returns in percent.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import date

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from climate_risk_tracker.analysis.interest_sensitivity import CHANGE, RETURN, DurationComparison, RegressionResult
from climate_risk_tracker.analysis.monthly import CommonMonths
from climate_risk_tracker.reporting.backtest import _de, format_number, format_whole
from climate_risk_tracker.reporting.green_premium import _frame, _style
from climate_risk_tracker.reporting.report import GRID, SERIES_COLORS, TEXT_SECONDARY

REPORT_FILE = "zinssensitivitaet_report.md"
INTERPRETATION_FILE = "deutung_zinssensitivitaet.md"
"""Hand-written, dated interpretation next to the report; never overwritten by the script."""
PLOT_FILE = "zinssensitivitaet_streuung.png"
MISSING_INTERPRETATION = "Zur Zinssensitivität gibt es noch keine Deutung."

# Sequential blue for the remaining maturity: one hue, light (short) to dark (long). The light
# end keeps 3:1 contrast on white, so no point recedes into the surface.
MATURITY_COLORS = LinearSegmentedColormap.from_list("restlaufzeit", ["#4f93e2", "#0a3a75"])
FIT_COLOR = SERIES_COLORS[1]  # orange: the estimated line, named in the legend
_MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")


def result_table(result: RegressionResult) -> str:
    """Estimate, standard errors, interval, fit and sample size as a Markdown table."""
    rows = (
        ("Steigung b", _num(result.slope, 4), "Log-Rendite je Prozentpunkt Zinsänderung"),
        ("Standardfehler von b, HC1 (Hauptausweis)", _num(result.slope_se, 4), "heteroskedastie-robust"),
        ("Standardfehler von b, klassisch (Vergleich)", _num(result.slope_se_classic, 4), "eine Residuenvarianz unterstellt"),
        ("Konstante a", f"{_num(result.intercept * 100, 3)} %", "Monatsrendite ohne Zinsänderung"),
        ("Standardfehler von a, HC1", f"{_num(result.intercept_se * 100, 3)} %", ""),
        ("R²", _num(result.r_squared, 2), "erklärter Anteil der Streuung der Monatsrenditen"),
        ("Monate", format_whole(result.months), f"{_month(result.start)} bis {_month(result.end)}"),
        ("Autokorrelation der Residuen", _num(result.residual_autocorrelation, 2), "erster Ordnung, nur benachbarte Monate"),
    )
    return _table(("Größe", "Wert", "Erläuterung"), rows)


def duration_table(comparison: DurationComparison) -> str:
    """Comparison of the slope with -D / 100 as a Markdown table."""
    rows = (
        ("Mittlere Restlaufzeit D", f"{_num(comparison.duration_years, 2)} Jahre", "zu Beginn jedes Renditemonats"),
        ("Vergleichswert −D/100", _num(comparison.expected_slope, 4), "Steigung bei Parallelverschiebung"),
        ("95-%-Intervall von b", f"{_num(comparison.slope_low, 4)} bis {_num(comparison.slope_high, 4)}", "HC1, Normalapproximation"),
        ("Implizite Duration −100·b", f"{_num(comparison.implied_duration_years, 2)} Jahre", "direkt mit D vergleichbar"),
        ("Verhältnis b / (−D/100)", _num(comparison.ratio, 2), "1 = Steigung wie bei Parallelverschiebung"),
        ("−D/100 im 95-%-Intervall von b", "ja" if comparison.expected_inside else "nein", ""),
    )
    return _table(("Größe", "Wert", "Erläuterung"), rows)


def limits(result: RegressionResult) -> list[str]:
    """Limits of the analysis, fixed in the report; their weight belongs to the interpretation."""
    return [
        "**Laufzeit des Faktors:** Der Faktor ist die Zinsänderung bei fünf Jahren Laufzeit, die Restlaufzeit der Anleihe "
        "sinkt im Zeitraum von rund zehn auf rund vier Jahre. Der Vergleich mit −D/100 unterstellt, dass sich die Rendite der "
        "Anleihe genauso bewegt wie die Fünfjahresrate (Parallelverschiebung). Diese Annahme ist nicht geprüft.",
        "**Anderer Anleihekorb:** Die EZB-Kurve beruht auf AAA-Staatsanleihen des Euroraums, nicht nur auf Bundeswertpapieren, "
        "und wird später am Tag gemessen als der Bundesbank-Kurs (ADR-0010, E3).",
        "**Sinkende Duration:** Eine einzige Steigung ist ein Mittel über den Zeitraum. Die Zinssensitivität zu Beginn ist "
        "größer, am Ende kleiner als b.",
        f"**Kleine Stichprobe, ein Faktor:** {format_whole(result.months)} Monate. Spread-, Liquiditäts- und Kurvenbewegungen "
        "außer der Fünfjahresrate stecken in den Residuen.",
        "**Standardfehler:** HC1 und das Intervall mit der Normalapproximation sind asymptotisch; bei dieser Stichprobe sind sie "
        "Näherungen. Autokorrelation der Residuen ist nicht korrigiert (kein Newey-West); ihr Wert steht in der Tabelle.",
        "**Erklärung, keine Prognose:** Zinsänderung und Rendite stammen aus demselben Monat (ADR-0008, E1). Das Ergebnis "
        "beschreibt einen historischen Zusammenhang und sagt keine Renditen voraus (ADR-0001).",
    ]


def scatter_figure(
    data: pd.DataFrame,
    result: RegressionResult,
    comparison: DurationComparison,
    remaining_years: pd.Series,
    *,
    title: str,
    source: str | None = None,
) -> Figure:
    """Monthly return over yield change, coloured by remaining maturity, with both lines.

    The estimated line and the comparison line with slope -D / 100 share the intercept a,
    so only their slopes differ. Returns are shown in percent.
    """
    x = data[CHANGE].to_numpy(dtype="float64")
    y = data[RETURN].to_numpy(dtype="float64") * 100
    fig = Figure(figsize=(10, 5.6), dpi=150, layout="constrained")
    ax = fig.subplots()
    ax.axhline(0, color=TEXT_SECONDARY, linewidth=0.8)
    ax.axvline(0, color=TEXT_SECONDARY, linewidth=0.8)

    line_x = np.array([x.min(), x.max()])
    dashed = (0, (5, 3))
    expected_line = (result.intercept + comparison.expected_slope * line_x) * 100
    ax.plot(line_x, expected_line, color=TEXT_SECONDARY, linewidth=1.5, linestyle=dashed, zorder=2, gid="vergleich")
    ax.plot(line_x, (result.intercept + result.slope * line_x) * 100, color=FIT_COLOR, linewidth=2, zorder=2, gid="geschaetzt")
    points = ax.scatter(
        x,
        y,
        c=remaining_years.to_numpy(),
        cmap=MATURITY_COLORS,
        s=30,
        edgecolors="white",
        linewidths=0.6,
        zorder=3,
    )
    bar = fig.colorbar(points, ax=ax, pad=0.01, aspect=30)
    bar.set_label("Restlaufzeit zu Monatsbeginn (Jahre)", fontsize=9, color=TEXT_SECONDARY)
    bar.ax.tick_params(labelsize=8, colors=TEXT_SECONDARY, length=0)
    bar.ax.yaxis.set_major_formatter(lambda v, _: format_number(v, 0))
    bar.outline.set_visible(False)

    ax.set_xlabel("Änderung der EZB-Zinsstrukturkurve AAA, 5 Jahre (Prozentpunkte)", fontsize=9, color=TEXT_SECONDARY)
    ax.set_ylabel("Monatsrendite (Log-Rendite, %)", fontsize=9, color=TEXT_SECONDARY)
    _style(ax)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.xaxis.set_major_formatter(lambda v, _: _tick(v))
    ax.yaxis.set_major_formatter(lambda v, _: _tick(v))

    handles = [
        Line2D([], [], color=FIT_COLOR, linewidth=2),
        Line2D([], [], color=TEXT_SECONDARY, linewidth=1.5, linestyle=dashed),
    ]
    labels = [
        f"Geschätzt: b = {_num(result.slope, 4)}",
        f"Vergleich −D/100 = {_num(comparison.expected_slope, 4)} (D = {_num(comparison.duration_years, 2)} Jahre)",
    ]
    _frame(fig, title, source, handles, labels, legend_strip=0.07)
    return fig


def render_interest_sensitivity_report(
    result: RegressionResult,
    comparison: DurationComparison,
    common: CommonMonths,
    *,
    created: date,
    cutoff: pd.Timestamp,
    as_of: Mapping[str, pd.Timestamp],
    sources: Mapping[str, str],
    maturity: pd.Timestamp,
    source: str,
    image: tuple[str, str],
    interpretation: str,
) -> str:
    """Markdown report on the interest-rate sensitivity, ending in a newline.

    Args:
        result, comparison: Results of ``fit`` and ``compare_with_duration``.
        common: Common months of the regression dataset (limiting series, gaps).
        created: Date of the run.
        cutoff: Cut-off date of the dataset.
        as_of: Data state per series (``RegressionDataset.as_of``).
        sources: Source text per series, same keys as ``as_of``.
        maturity: Maturity of the green Federal bond 2030.
        source: Source line shown below the tables.
        image: (alt text, file name) of the plot.
        interpretation: Line from ``model_comparison.interpretation_note``.
    """
    gaps = ", ".join(_month(d) for d in common.gaps) or "keine"
    lines = [
        "# Zinssensitivität der grünen Bundesanleihe 2030",
        "",
        f"Erstellt am {_de(created)}. Stichtag {_de(cutoff)}. Erklärungsanalyse, keine Prognose (ADR-0001, ADR-0010 E3).",
        "",
        "## Datengrundlage",
        "",
        *(f"- {name}: {text}, Datenstand {_de(as_of[name])}" for name, text in sources.items()),
        f"- {format_whole(result.months)} gemeinsame Monate, {_month(common.start)} bis {_month(common.end)}. Beginn begrenzt "
        f"durch {', '.join(common.start_limited_by)}, Ende durch {', '.join(common.end_limited_by)}. Lücken: {gaps}.",
        f"- Fälligkeit der Anleihe: {_de(maturity)}, Kupon 0 %. Monatsendwerte nach ADR-0006, Zuordnung nach Monat ohne Verzögerung (ADR-0008, E1).",
        "",
        "## Modell",
        "",
        "Kleinste Quadrate mit Konstante: r_m = a + b · Δy_m + e_m. r_m ist die Log-Rendite der Anleihe im Monat m, Δy_m die "
        "Änderung der EZB-Rate in Prozentpunkten. b ist also die Log-Rendite je Prozentpunkt Zinsänderung; −0,07 heißt: "
        "steigt die Rate um einen Prozentpunkt, fällt der Kurs um rund 7 %.",
        "",
        "## Ergebnis",
        "",
        result_table(result),
        "",
        f"HC1 ist der Hauptausweis, weil die Duration im Zeitraum sinkt und die Residuen deshalb nicht dieselbe Varianz haben "
        f"müssen; der klassische Standardfehler zeigt, wie stark die Wahl wirkt. {source}",
        "",
        "## Vergleich mit der Duration",
        "",
        duration_table(comparison),
        "",
        "Die EZB-Zinsstrukturkurven sind stetig verzinst. Für eine Nullkuponanleihe mit Restlaufzeit T gilt dann ln P = −T · y, "
        "also Δln P ≈ −T · Δy. Bewegt sich die Rendite der Anleihe genauso wie die Fünfjahresrate, ist b ≈ −D/100. "
        "Restlaufzeit am Monatsende des Vormonats, Tage / 365,25.",
        "",
        "## Streudiagramm",
        "",
        f"![{image[0]}]({image[1]})",
        "",
        "Ein Punkt je Monat, eingefärbt nach Restlaufzeit (dunkel: lang). Beide Geraden haben die Konstante a; sie "
        "unterscheiden sich nur in der Steigung.",
        "",
        "## Grenzen",
        "",
        *(f"- {item}" for item in limits(result)),
        "",
        "## Deutung",
        "",
        interpretation,
        "",
    ]
    return "\n".join(lines)


def _num(value: float, decimals: int) -> str:
    """German number; "–" for NaN; never "-0"."""
    if math.isnan(value):
        return "–"
    text = format_number(value, decimals)
    return text[1:] if text.startswith("-") and float(text[1:].replace(",", ".")) == 0 else text


def _tick(value: float) -> str:
    rounded = round(value, 2)
    if rounded == 0:
        return "0"
    return format_number(rounded, 0 if rounded == round(rounded) else (1 if rounded * 10 == round(rounded * 10) else 2))


def _month(day: pd.Timestamp) -> str:
    return f"{_MONTHS[day.month - 1]} {day.year}"


def _table(header: tuple[str, ...], rows) -> str:
    lines = ["| " + " | ".join(header) + " |", "|---|---:|---|"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)
