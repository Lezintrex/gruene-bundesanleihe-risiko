"""VaR and ES backtest report for the Bund reference, the green Federal bond 2030 and its twin (issue #94, #49).

Reads the daily returns from ergebnis/datensatz/ (written by scripts/analysis/build_dataset.py,
no network needed here), forecasts VaR and ES with the baseline volatility and with historical
simulation, tests the forecasts (ADR-0009) and writes the report to docs/ergebnisse/backtest/.
The section "Modellvergleich" adds baseline, EWMA and GARCH on their common forecast days,
one plot per series and a link to the hand-written, dated interpretation
(deutung_modellvergleich.md), which the script reads but never writes. The GARCH estimates
make the run take a few seconds.
The data are public Bundesbank data, so the results may be published with the source (ADR-0010).

Usage:
    python scripts/reporting/backtest_report.py
    python scripts/reporting/backtest_report.py --datensatz ergebnis/datensatz --ausgabe docs/ergebnisse/backtest
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from climate_risk_tracker.analysis.dataset import BUND, GREEN, TWIN, DailyReturns, read_daily_returns
from climate_risk_tracker.analysis.model_comparison import MODEL_GARCH, MODELS, ComparisonTables, comparison_tables
from climate_risk_tracker.analysis.var_evaluation import PERIOD_PAIR, backtest_tables
from climate_risk_tracker.analysis.volatility_models import GARCH_MIN_HISTORY
from climate_risk_tracker.reporting.backtest import render_backtest_report
from climate_risk_tracker.reporting.interpretation import interpretation_note
from climate_risk_tracker.reporting.model_comparison import (
    INTERPRETATION_FILE,
    MISSING_INTERPRETATION,
    comparison_figure,
    render_comparison_section,
)

BUND_LABEL = f"{BUND} (konstruiert)"
REPORT_NAME = "backtest_report.md"
PLOT_FILES = {BUND_LABEL: "modellvergleich_bund_5j.png", GREEN: "modellvergleich_gruen_2030.png", TWIN: "modellvergleich_zwilling_2030.png"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="VaR- und ES-Backtest-Report für Bund-Referenz, grüne Bundesanleihe und Zwilling erzeugen.")
    parser.add_argument("--datensatz", type=Path, default=Path("ergebnis/datensatz"), help="Ordner mit den Tagesrenditen (build_dataset.py)")
    parser.add_argument("--ausgabe", type=Path, default=Path("docs/ergebnisse/backtest"), help="Zielordner für den Report")
    args = parser.parse_args(argv)

    try:
        daily, cutoff = read_daily_returns(args.datensatz)
    except (FileNotFoundError, ValueError) as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        print("Zuerst den Datensatz erzeugen: python scripts/analysis/build_dataset.py", file=sys.stderr)
        return 1

    # The reference comes first: it carries the model validation (ADR-0010, amendment of 03.12.2026).
    returns = {BUND_LABEL: daily.returns[BUND], GREEN: daily.returns[GREEN], TWIN: daily.returns[TWIN]}
    table, lights = backtest_tables(returns, reference=BUND_LABEL, pair=GREEN)
    comparison, without_garch = compare_models(returns)
    source = f"Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag {cutoff:%d.%m.%Y}."

    args.ausgabe.mkdir(parents=True, exist_ok=True)
    images = write_plots(comparison, args.ausgabe, source)
    section = render_comparison_section(
        comparison,
        source=source,
        images=images,
        interpretation=interpretation_note(args.ausgabe / INTERPRETATION_FILE, cutoff, missing=MISSING_INTERPRETATION),
        without_garch=without_garch,
    )
    report = render_backtest_report(
        table,
        lights,
        created=date.today(),
        data_note=data_note(daily, cutoff),
        source=source,
        reading_notes=reading_notes(),
        comparison=section,
    )
    path = args.ausgabe / REPORT_NAME
    path.write_text(report, encoding="utf-8")

    print(report)
    for row in table.drop_duplicates(["series", "period"]).itertuples(index=False):
        print(f"Backtest-Tage {row.series} ({row.period}): {row.days}, {row.start:%d.%m.%Y} bis {row.end:%d.%m.%Y}")
    for row in comparison.losses.drop_duplicates(["series", "period"]).itertuples(index=False):
        print(f"Gemeinsame Tage {row.series} ({row.period}): {row.days}, {row.start:%d.%m.%Y} bis {row.end:%d.%m.%Y}")
    if without_garch is not None:
        print(f"Modellvergleich ohne GARCH: {without_garch}")
    print(f"geschrieben: {path}, {', '.join(name for _, name in images)}")
    return 0


def compare_models(returns: dict[str, pd.Series]) -> tuple[ComparisonTables, str | None]:
    """Model comparison with GARCH if every series is long enough and GARCH gives forecasts.

    Returns:
        (tables, reason): ``reason`` is None with GARCH, else why it is missing; the
        comparison then runs with baseline and EWMA (#49).
    """
    shortest = min(len(series) for series in returns.values())
    if shortest <= GARCH_MIN_HISTORY:
        reason = f"die kürzeste Reihe hat {shortest} Renditen, GARCH braucht mehr als {GARCH_MIN_HISTORY}"
    else:
        try:
            return comparison_tables(returns, reference=BUND_LABEL, pair=GREEN), None
        except ValueError as exc:
            reason = f"ohne Ergebnis: {exc}"
    models = {name: make for name, make in MODELS.items() if name != MODEL_GARCH}
    return comparison_tables(returns, reference=BUND_LABEL, pair=GREEN, models=models), reason


def write_plots(comparison: ComparisonTables, directory: Path, source: str) -> list[tuple[str, str]]:
    """One plot per series; the reference only on the period of the pair, the core of the comparison.

    Returns:
        (alt text, file name) per plot, for the report.
    """
    losses = comparison.losses
    pair_period = losses[(losses["series"] == BUND_LABEL) & (losses["period"] == PERIOD_PAIR)].iloc[0]
    images = []
    for name, forecasts in comparison.forecasts.items():
        title = f"{name}: prognostizierte Tagesvolatilität und Betrag der Tagesrendite"
        if name == BUND_LABEL:
            forecasts = {model: frame.loc[pair_period.start : pair_period.end] for model, frame in forecasts.items()}
            title += " (Zeitraum Anleihepaar)"
        figure = comparison_figure(forecasts, title=title, source=source)
        figure.savefig(directory / PLOT_FILES[name], facecolor="white")
        images.append((title, PLOT_FILES[name]))
    return images


def data_note(daily: DailyReturns, cutoff: pd.Timestamp) -> str:
    """Origin and data state of the series, for the line under the report title."""
    fetched = daily.as_of[BUND].strftime("%d.%m.%Y")
    return (
        "Daten: Deutsche Bundesbank. Tägliche Log-Renditen der Anleihen aus den Monatsdateien „Kurse und Renditen "
        "börsennotierter Bundeswertpapiere“ (DE0001030708 und DE0001102507) und der konstruierten Nullkuponanleihe "
        f"aus der Spot-Rate 5 Jahre (BBSIS, abgerufen am {fetched}), erzeugt mit `scripts/analysis/build_dataset.py`. "
        f"Alle Reihen enden am Stichtag {cutoff:%d.%m.%Y} (ADR-0010)."
    )


def reading_notes() -> list[str]:
    """Notes on the role of the series and the limits of the tests."""
    return [
        f"**Rollen der Reihen:** {BUND_LABEL} ist die Reihe der Modellvalidierung: lange Historie, hohe Teststärke. "
        f"{GREEN} und {TWIN} sind die Anwendung derselben Modelle (ADR-0010, Ergänzung vom 03.12.2026).",
        f"**Zeitraum Anleihepaar:** {BUND_LABEL}, ausgewertet vom ersten bis zum letzten Backtest-Tag der Reihe {GREEN}; "
        "das Schätzfenster liegt davor (ADR-0009, Ergänzung vom 01.12.2026).",
        f"**Teststärke beim Anleihepaar:** Bei 99 % erwartet man für {GREEN} und {TWIN} nur gut ein Dutzend Überschreitungen "
        "(Spalte „Erwartet“). Liegt die wahre Quote bei 1,5 % statt 1 %, erkennt der Kupiec-Test das nur mit einer "
        "Wahrscheinlichkeit von 0,36 (ADR-0010, Ergänzung vom 02.12.2026). Ein nicht abgelehnter Test bei 99 % ist hier "
        "kein Beleg guter Kalibrierung.",
        f"**Sinkende Restlaufzeit:** {GREEN} und {TWIN} werden über den Zeitraum kürzer und damit weniger zinsempfindlich. "
        "Das 250-Tage-Fenster reagiert darauf nur verzögert.",
        f"**{BUND_LABEL}:** Nullkuponanleihe mit konstanter Restlaufzeit aus der Spot-Rate; kein handelbares Papier. "
        "Die Spot-Rate hat zwei Nachkommastellen, die Tagesrenditen liegen deshalb auf einem groben Raster.",
    ]


if __name__ == "__main__":
    sys.exit(main())
