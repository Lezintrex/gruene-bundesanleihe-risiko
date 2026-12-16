"""Rendering of the green premium as a report with two plots (issue #104).

Only presentation lives here; the numbers come from ``analysis.green_premium``. Report texts
are German like the rest of the documentation. Rounding happens here and only here: the
premium is computed without rounding and shown with two decimals in basis points.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import date

import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.dates import DateFormatter, YearLocator
from matplotlib.figure import Figure
from matplotlib.text import Annotation

from climate_risk_tracker.analysis.green_premium import GreenPremium
from climate_risk_tracker.reporting.backtest import _de, format_number, format_whole
from climate_risk_tracker.reporting.report import GRID, LEGEND_STRIP, SERIES_COLORS, SOURCE_STRIP, TEXT_PRIMARY, TEXT_SECONDARY

REPORT_FILE = "gruene_praemie_report.md"
INTERPRETATION_FILE = "deutung_gruene_praemie.md"
"""Hand-written, dated interpretation next to the report; never overwritten by the script."""
PLOT_TIME = "gruene_praemie_zeitverlauf.png"
PLOT_MATURITY = "gruene_praemie_restlaufzeit.png"
MISSING_INTERPRETATION = "Zur grünen Prämie gibt es noch keine Deutung."
Y_PADDING = 0.05  # share of the range of the included days added above and below in the time plot
# Label positions tried in this order (offset in points, alignment) so that labels do not overlap.
_LABEL_POSITIONS = (((5, 4), "left", "bottom"), ((5, -4), "left", "top"), ((-5, 4), "right", "bottom"), ((-5, -4), "right", "top"))

ROUNDING_NOTE = (
    "Die Zellen der Spalte „Rendite“ sind in den Monatsdateien mit zwei Nachkommastellen formatiert; angezeigt wird also "
    "ein Raster von einem Basispunkt. Gespeichert sind mehr Stellen: seit Juli 2026 meist sechs, im älteren Aufbau teils "
    "sechs, teils die volle Gleitkommagenauigkeit (Prüfung aller 75 Monatsdateien vom 15.12.2026, Issue #104). Der Report "
    "rechnet mit den gespeicherten Werten. Wer die angezeigten Werte oder die PDF-Fassung nutzt, bekommt Differenzen auf "
    "einem Raster von einem Basispunkt, das bei einer Prämie von wenigen Basispunkten die Deutung bestimmt. Die Rendite "
    "selbst berechnet die Bundesbank aus dem Referenzkurs; dessen Rundung begrenzt die Genauigkeit vor allem bei kurzer "
    "Restlaufzeit."
)


def statistics_table(statistics: pd.DataFrame) -> str:
    """One line per pair: coupon, maturity, period, days and the statistics in basis points."""
    header = (
        "Paar",
        "Kupon",
        "Fälligkeit",
        "Von",
        "Bis",
        "Tage",
        "Mittelwert (bp)",
        "Median (bp)",
        "Minimum (bp)",
        "Maximum (bp)",
        "Std.-Abw. (bp)",
        "Anteil negativ",
        "Mittlere Restlaufzeit (Jahre)",
    )
    lines = ["| " + " | ".join(header) + " |", "|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in statistics.itertuples(index=False):
        if row.days == 0:
            cells = (row.pair, _coupon(row.coupon), _de(row.maturity), "–", "–", "0", *(["–"] * 7))
        else:
            cells = (
                row.pair,
                _coupon(row.coupon),
                _de(row.maturity),
                _de(row.first),
                _de(row.last),
                format_whole(row.days),
                _bp(row.mean_bp),
                _bp(row.median_bp),
                _bp(row.min_bp),
                _bp(row.max_bp),
                "–" if math.isnan(row.std_bp) else format_number(row.std_bp, 2),
                f"{format_number(row.share_negative * 100, 1)} %",
                format_number(row.mean_remaining_years, 1),
            )
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def coverage_table(statistics: pd.DataFrame) -> str:
    """One line per pair: ISINs and the days that are not in the statistics."""
    header = (
        "Paar",
        "Grünes Papier",
        "Zwilling",
        "Restlaufzeit unter einem Jahr",
        "Nur Zwilling notiert",
        "Nur grünes Papier notiert",
        "Lücken grün",
        "Lücken Zwilling",
    )
    lines = ["| " + " | ".join(header) + " |", "|---|---|---|---:|---:|---:|---:|---:|"]
    for row in statistics.itertuples(index=False):
        counts = (row.excluded_days, row.only_twin_days, row.only_green_days, row.gaps_green, row.gaps_twin)
        lines.append(f"| {row.pair} | {row.green} | {row.twin} | " + " | ".join(format_whole(int(count)) for count in counts) + " |")
    return "\n".join(lines)


def limits(statistics: pd.DataFrame) -> list[str]:
    """Limits of the evaluation; the shortest history is taken from the data."""
    shortest = statistics.loc[statistics["days"].idxmin()]
    return [
        "**Liquidität und Volumen:** Grünes Papier und Zwilling unterscheiden sich im Emissionsvolumen und in der "
        "Handelsaktivität (beim Paar 2030 laut Monatsdatei November 2026: 11 gegen 33,5 Mrd. EUR). Ein Teil der Differenz "
        "kann ein Liquiditätsaufschlag sein.",
        "**Sicherer Hafen und Sicherheit:** Konventionelle Bundesanleihen werden auch als sicherer Hafen und als Sicherheit "
        "(Collateral) nachgefragt. Das senkt ihre Rendite und ist in der Differenz enthalten.",
        "**Rundung:** siehe Abschnitt „Rundung“. Kurz vor der Fälligkeit wirkt sie stärker; diese Tage sind deshalb ausgeschlossen.",
        f"**Kurze Historie neuerer Paare:** Das kürzeste Paar ({shortest['pair']}) hat {format_whole(int(shortest['days']))} Tage. "
        "Mittelwerte neuerer Paare stammen aus einem kürzeren und anderen Marktumfeld als die der älteren.",
        "**Keine Aussage über Ursachen:** Die Auswertung ist beschreibend. Sie trennt die Differenz nicht in grüne Präferenz, "
        "Liquidität, sicheren Hafen und Nutzung als Sicherheit und behauptet keine Kausalität (ADR-0010, Ergänzung vom 03.12.2026).",
    ]


def time_figure(daily: dict[str, pd.DataFrame], *, title: str, source: str | None = None) -> Figure:
    """Premium over time, one panel per pair, shared axes; days below one year remaining in grey.

    The shared y-axis covers the included days only. Close to maturity the premium can jump
    by far more than its usual range (the reason for excluding those days); grey values
    outside the axis are cut off instead of flattening every panel.

    Args:
        daily: Frames of ``GreenPremium.daily`` by pair name, in the order to show.
        title: Figure title.
        source: Source line in the lower left corner, or None.

    Raises:
        ValueError: If there is no pair.
    """
    if not daily:
        raise ValueError("no pair to plot")
    columns = 2
    rows = math.ceil(len(daily) / columns)
    fig = Figure(figsize=(10, 1.9 * rows + 1.2), dpi=150, layout="constrained")
    axes = fig.subplots(rows, columns, sharex=True, sharey=True, squeeze=False).ravel()
    for ax, (name, frame) in zip(axes, daily.items(), strict=False):
        included = frame[frame["included"]]
        excluded = frame[~frame["included"]]
        ax.axhline(0, color=TEXT_SECONDARY, linewidth=0.8)
        ax.plot(included.index, included["premium_bp"], color=SERIES_COLORS[0], linewidth=0.9, label="in den Kennzahlen")
        if not excluded.empty:
            ax.plot(excluded.index, excluded["premium_bp"], color=TEXT_SECONDARY, linewidth=0.9, alpha=0.6, label="Restlaufzeit unter einem Jahr")
        ax.set_title(name, fontsize=9, color=TEXT_PRIMARY, loc="left")
        _style(ax)
        ax.xaxis.set_major_locator(YearLocator())
        ax.xaxis.set_major_formatter(DateFormatter("%Y"))
    for ax in axes[len(daily) :]:
        ax.set_visible(False)
    for ax in axes[::columns]:
        ax.set_ylabel("Basispunkte", fontsize=8, color=TEXT_SECONDARY)
    included_values = pd.concat([frame.loc[frame["included"], "premium_bp"] for frame in daily.values()])
    if not included_values.empty:
        low, high = min(included_values.min(), 0.0), max(included_values.max(), 0.0)
        padding = (high - low) * Y_PADDING or 1.0
        axes[0].set_ylim(low - padding, high + padding)

    handles = [
        axes[0].plot([], [], color=SERIES_COLORS[0], linewidth=0.9)[0],
        axes[0].plot([], [], color=TEXT_SECONDARY, linewidth=0.9, alpha=0.6)[0],
    ]
    labels = ["in den Kennzahlen", "Restlaufzeit unter einem Jahr (nicht in den Kennzahlen)"]
    _frame(fig, title, source, handles, labels, legend_strip=LEGEND_STRIP * 4 / rows)
    return fig


def maturity_figure(statistics: pd.DataFrame, *, title: str, source: str | None = None) -> Figure:
    """Mean premium per pair over its mean remaining maturity, one point per pair.

    Points are labelled with the year of maturity, which is unique per pair and short enough
    to keep neighbouring labels apart. Pairs without included days are left out. Each label
    goes to the first of four positions around its point (upper right, lower right, upper
    left, lower left) where it overlaps no label placed before; if none is free, it stays
    upper right.

    Raises:
        ValueError: If no pair has an included day.
    """
    points = statistics[statistics["days"] > 0]
    if points.empty:
        raise ValueError("no pair with included days to plot")
    fig = Figure(figsize=(10, 4.8), dpi=150, layout="constrained")
    ax = fig.subplots()
    ax.axhline(0, color=TEXT_SECONDARY, linewidth=0.8)
    ax.scatter(points["mean_remaining_years"], points["mean_bp"], s=28, color=SERIES_COLORS[0], zorder=3)
    labels = [
        ax.annotate(
            str(row.maturity.year), (row.mean_remaining_years, row.mean_bp), xytext=(5, 4), textcoords="offset points", fontsize=8, color=TEXT_PRIMARY
        )
        for row in points.sort_values("mean_remaining_years").itertuples(index=False)
    ]
    ax.set_xlabel("Mittlere Restlaufzeit über die einbezogenen Tage (Jahre)", fontsize=9, color=TEXT_SECONDARY)
    ax.set_ylabel("Mittlere Prämie (Basispunkte)", fontsize=9, color=TEXT_SECONDARY)
    ax.set_xlim(left=0)
    _style(ax)
    ax.xaxis.set_major_formatter(lambda x, _: format_number(x, 0))
    _frame(fig, title, source, [], [], legend_strip=0.0)
    _place_labels(fig, labels)
    return fig


def render_green_premium_report(
    result: GreenPremium,
    *,
    created: date,
    cutoff: pd.Timestamp,
    source: str,
    images: Sequence[tuple[str, str]],
    interpretation: str,
) -> str:
    """Markdown report on the green premium, ending in a newline.

    Args:
        result: Result of ``analysis.green_premium.green_premium``.
        created: Date of the run.
        cutoff: Cut-off date of the monthly files.
        source: Source line shown below every table.
        images: (alt text, file name) of the two plots: time, then maturity.
        interpretation: Line from ``model_comparison.interpretation_note``.
    """
    statistics = result.statistics
    time_image, maturity_image = images
    lines = [
        "# Grüne Prämie: Renditedifferenz grüner Bundeswertpapiere zu ihren Zwillingen",
        "",
        f"Erstellt am {_de(created)}. Daten: Deutsche Bundesbank, Monatsdateien „Kurse und Renditen börsennotierter "
        "Bundeswertpapiere“, Spalte „Rendite“. Zuordnung der Zwillinge: `quellen/gruene_zwillinge.toml`, geprüft an Kupon und "
        f"Fälligkeit in den Monatsdateien. Stichtag {_de(cutoff)} (ADR-0010).",
        "",
        "Prämie = Rendite des grünen Papiers − Rendite des konventionellen Zwillings, in Basispunkten, an den Tagen, an denen "
        "beide notiert sind. **Negativ: grüne Prämie**, das grüne Papier rentiert niedriger. Die Auswertung ist beschreibend "
        "(ADR-0010, Ergänzung vom 03.12.2026, R2).",
        "",
        "## Kennzahlen je Paar",
        "",
        statistics_table(statistics),
        "",
        "Über die Tage mit mindestens einem Jahr Restlaufzeit; Tage danach sind gezählt, aber nicht enthalten (Grenze vorab "
        f"festgelegt). Standardabweichung mit n − 1. Anteil negativ: Anteil der Tage mit grüner Prämie. {source}",
        "",
        "## Nicht enthaltene Tage",
        "",
        coverage_table(statistics),
        "",
        "„Nur Zwilling notiert“ sind vor allem die Tage vor der ersten Notierung des grünen Papiers: Die Zwillinge wurden "
        "meist früher begeben. Lücken zählen nur zwischen erster und letzter Notierung eines Papiers; ein fälliges Papier endet "
        f"mit seiner letzten Notierung vor der Fälligkeit. {source}",
        "",
        "## Zeitverlauf",
        "",
        f"![{time_image[0]}]({time_image[1]})",
        "",
        "Blau: Tage in den Kennzahlen. Grau: Tage mit weniger als einem Jahr Restlaufzeit. Die Achse umfasst den Bereich der "
        "blauen Werte; graue Werte außerhalb sind abgeschnitten, weil die Differenz kurz vor der Fälligkeit um ein Vielfaches "
        "ausschlagen kann.",
        "",
        "## Prämie über der Restlaufzeit",
        "",
        f"![{maturity_image[0]}]({maturity_image[1]})",
        "",
        "Ein Punkt je Paar, beschriftet mit dem Fälligkeitsjahr. Die Paare unterscheiden sich nicht nur in der Restlaufzeit, "
        "sondern auch im Zeitraum, im Kupon und im Volumen; der Plot zeigt keinen reinen Laufzeiteffekt.",
        "",
        "## Rundung",
        "",
        ROUNDING_NOTE,
        "",
        "## Grenzen",
        "",
        *(f"- {item}" for item in limits(statistics)),
        "",
        "## Deutung",
        "",
        interpretation,
        "",
    ]
    return "\n".join(lines)


def _place_labels(fig: Figure, labels: list[Annotation]) -> None:
    """Move each label to the first position around its point that overlaps no earlier label."""
    FigureCanvasAgg(fig)
    fig.draw_without_rendering()  # final layout, so that the label boxes are where they will be saved
    renderer = fig.canvas.get_renderer()
    placed = []
    for label in labels:
        for offset, horizontal, vertical in (*_LABEL_POSITIONS, _LABEL_POSITIONS[0]):
            label.xyann = offset
            label.set_horizontalalignment(horizontal)
            label.set_verticalalignment(vertical)
            box = label.get_window_extent(renderer)
            if not any(box.overlaps(other) for other in placed):
                break
        placed.append(box)


def _bp(value: float) -> str:
    """Basis points with two decimals and the sign of the premium; exactly zero without sign."""
    if value == 0:
        return format_number(0.0, 2)
    return ("+" if value > 0 else "-") + format_number(abs(value), 2)


def _tick(value: float) -> str:
    """Axis label: whole numbers without decimals, else one decimal; never "-0"."""
    rounded = round(value, 1)
    if rounded == 0:
        return "0"
    return format_number(rounded, 0 if rounded == round(rounded) else 1)


def _coupon(coupon: float) -> str:
    return f"{format_number(coupon, 2)} %"


def _style(ax) -> None:
    ax.tick_params(axis="both", labelsize=8, colors=TEXT_SECONDARY, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(lambda y, _: _tick(y))
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)


def _frame(fig: Figure, title: str, source: str | None, handles: list, labels: list[str], *, legend_strip: float) -> None:
    """Title, optional legend strip and source line, as in the other report figures."""
    source_strip = SOURCE_STRIP if source is not None else 0.0
    legend_strip = legend_strip if handles else 0.0
    fig.get_layout_engine().set(rect=(0, source_strip + legend_strip, 1, 1 - source_strip - legend_strip))
    if handles:
        fig.legend(handles, labels, loc="center", bbox_to_anchor=(0.5, source_strip + legend_strip / 2), ncols=2, frameon=False, fontsize=8)
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=TEXT_PRIMARY)
    if source is not None:
        fig.text(0.01, source_strip / 2, source, ha="left", va="center", fontsize=8, color=TEXT_SECONDARY)
