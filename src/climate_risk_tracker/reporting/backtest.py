"""Rendering of the VaR and ES backtest as a Markdown report (issue #94).

Only presentation lives here; the numbers come from ``var_evaluation.backtest_tables``.
Report texts are German like the rest of the documentation.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

import pandas as pd

from climate_risk_tracker.analysis.baseline import PERIOD_FULL
from climate_risk_tracker.analysis.var_backtest import SIGNIFICANCE
from climate_risk_tracker.analysis.var_evaluation import METHOD_HISTORICAL, METHOD_NORMAL, PERIOD_PAIR
from climate_risk_tracker.reporting.report import format_percent

PERIOD_LABELS = {PERIOD_FULL: "volle Historie", PERIOD_PAIR: "Zeitraum Anleihepaar"}
METHOD_LABELS = {METHOD_NORMAL: "Normalverteilung", METHOD_HISTORICAL: "historische Simulation"}
NOT_COMPUTABLE = "nicht berechenbar"


def format_number(value: float, decimals: int) -> str:
    """German decimal number: 4.1308 with 2 decimals -> ``"4,13"``."""
    return f"{value:.{decimals}f}".replace(".", ",")


def format_whole(number: int) -> str:
    """Whole number with a dot as thousands separator: 7191 -> ``"7.191"``."""
    return f"{number:,}".replace(",", ".")


def format_test(lr: float | None, p_value: float | None) -> str:
    """LR statistic with p-value, bold if rejected at ``SIGNIFICANCE``: ``"4,13 (p = 0,042)"``."""
    if pd.isna(lr) or pd.isna(p_value):  # None from the tests, NaN after going through a DataFrame
        return NOT_COMPUTABLE
    p_text = "< 0,001" if p_value < 0.001 else f"= {format_number(p_value, 3)}"
    text = f"{format_number(lr, 2)} (p {p_text})"
    return f"**{text}**" if p_value < SIGNIFICANCE else text


def periods_table(table: pd.DataFrame) -> str:
    """One line per series and period: first and last backtest day and number of days."""
    lines = ["| Reihe | Zeitraum | Von | Bis | Backtest-Tage |", "|---|---|---|---|---:|"]
    periods = table.drop_duplicates(["series", "period"])
    for row in periods.itertuples(index=False):
        lines.append(f"| {row.series} | {PERIOD_LABELS[row.period]} | {_de(row.start)} | {_de(row.end)} | {format_whole(row.days)} |")
    return "\n".join(lines)


def var_table(table: pd.DataFrame) -> str:
    """One line per series, period, method and level with counts and the three tests."""
    header = ("Reihe", "Zeitraum", "Methode", "Niveau", "Erwartet", "Beobachtet", "Quote", "Kupiec", "Unabhängigkeit", "Cond. Coverage")
    lines = ["| " + " | ".join(header) + " |", "|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in table.itertuples(index=False):
        cells = (
            row.series,
            PERIOD_LABELS[row.period],
            METHOD_LABELS[row.method],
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


def es_table(table: pd.DataFrame) -> str:
    """One line per series, period, method and level: mean loss and mean ES on exceedance days."""
    lines = [
        "| Reihe | Zeitraum | Methode | Niveau | Überschreitungstage | Mittlerer Verlust | Mittlere ES-Prognose |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for row in table.itertuples(index=False):
        loss = "–" if row.es_days == 0 else format_percent(row.mean_loss)
        es = "–" if row.es_days == 0 else format_percent(row.mean_es)
        lines.append(
            f"| {row.series} | {PERIOD_LABELS[row.period]} | {METHOD_LABELS[row.method]} | {_level(row.level)} "
            f"| {format_whole(row.es_days)} | {loss} | {es} |"
        )
    return "\n".join(lines)


def traffic_light_table(lights: pd.DataFrame) -> str:
    """One line per series and method: exceedances of the 99 % VaR in the last 250 days and zone."""
    lines = ["| Reihe | Methode | Von | Bis | Überschreitungen | Zone |", "|---|---|---|---|---:|---|"]
    for row in lights.itertuples(index=False):
        lines.append(f"| {row.series} | {METHOD_LABELS[row.method]} | {_de(row.start)} | {_de(row.end)} | {row.exceedances} | {row.zone} |")
    return "\n".join(lines)


def render_backtest_report(
    table: pd.DataFrame,
    lights: pd.DataFrame,
    *,
    created: date,
    data_note: str,
    source: str,
    reading_notes: Sequence[str] = (),
    comparison: str | None = None,
) -> str:
    """Complete Markdown report: periods, VaR tests, ES comparison, traffic light, reading notes.

    Args:
        table, lights: Result of ``var_evaluation.backtest_tables``.
        created: Date the report was created.
        data_note: Origin and data state of the data, shown below the heading.
        source: Source line shown below every table.
        reading_notes: Further reading notes, each a Markdown line without the leading dash,
            shown after the general notes.
        comparison: Section of the model comparison (``reporting.model_comparison``), shown
            after the traffic light and before the reading notes; None leaves it out (#49).


    Returns:
        Markdown text ending in a newline.
    """
    significance = format_percent(SIGNIFICANCE).replace(",00", "")
    lines = [
        "# Backtest-Report: Value at Risk und Expected Shortfall",
        "",
        f"Erstellt am {_de(created)}. {data_note}",
        "",
        "## Zeiträume",
        "",
        periods_table(table),
        "",
        source,
        "",
        "## VaR-Backtest",
        "",
        var_table(table),
        "",
        f"Teststatistik (LR) mit p-Wert; **fett**: bei {significance} Signifikanz abgelehnt. {source}",
        "",
        "## Expected Shortfall an Überschreitungstagen",
        "",
        es_table(table),
        "",
        f"Beschreibender Vergleich, kein statistischer Test (ADR-0009, E3). {source}",
        "",
        "## Basel-Ampel (nur Kontext)",
        "",
        traffic_light_table(lights),
        "",
        f"VaR 99 %, letzte 250 Backtest-Tage der vollen Historie; grün 0–4, gelb 5–9, rot ab 10. Die Ampel ersetzt keinen Test. {source}",
        "",
        *([comparison, ""] if comparison is not None else []),
        "## Lesehinweise",
        "",
        "- **Prognose:** Jede Prognose für Tag t nutzt nur die 250 Renditen bis t−1 (ADR-0008, ADR-0009 E7). VaR und ES gelten für "
        "einen Handelstag und sind positive Verlustbeträge (E5, E6).",
        "- **Normalverteilung:** σ ist die Standardabweichung der 250 Renditen (Stichprobe); VaR = z·σ, ES = σ·φ(z)/(1−α), "
        "Mittelwert null (ADR-0009, Ergänzung vom 03.12.2026, G3).",
        "- **Historische Simulation:** VaR ist der beobachtete Verlust an Position ⌈250·α⌉ der sortierten Verluste, ES das Mittel "
        "der Verluste ab dort. Bei 99 % ist das der drittgrößte Verlust, der ES das Mittel der drei größten.",
        "- **Überschreitung:** Verlust −r_t größer als der VaR des Tages. Erwartet sind Tage · (1 − α).",
        "- **Tests:** Kupiec prüft die Quote, Christoffersen die Unabhängigkeit der Überschreitungen und beides zusammen "
        "(Conditional Coverage). „Nicht berechenbar“ heißt: Auf keinen Überschreitungstag folgt ein weiterer Tag.",
        "- **Nicht signifikant ist kein Beleg:** Ein nicht abgelehnter Test heißt nur, dass die Daten der Annahme nicht "
        "widersprechen. Wie stark diese Aussage ist, hängt von der Zahl der Tage ab.",
    ]
    lines += [f"- {note}" for note in reading_notes]
    return "\n".join(lines) + "\n"


def _level(level: float) -> str:
    return f"{level * 100:.0f} %"


def _de(day: pd.Timestamp | date) -> str:
    return f"{day.day:02d}.{day.month:02d}.{day.year}"
