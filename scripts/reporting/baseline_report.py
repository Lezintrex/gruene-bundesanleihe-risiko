"""Baseline report for the green Federal bond 2030, its twin and the Bund reference (issues #15, #101).

Loads the public sources (sources.py, needs network), checks the raw series, computes the
baseline measures over the full history and over the common period, and writes report,
plot and validation report to docs/ergebnisse/baseline/. The data are public Bundesbank
data, so the results may be published with the source (ADR-0010).

Usage:
    python scripts/reporting/baseline_report.py
    python scripts/reporting/baseline_report.py --ausgabe docs/ergebnisse/baseline
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from climate_risk_tracker.analysis.baseline import SeriesInput, baseline_table
from climate_risk_tracker.analysis.dataset import BUND, BUND_MATURITY_YEARS, GREEN, ISIN_NAMES, TWIN
from climate_risk_tracker.analysis.metrics import zero_coupon_index
from climate_risk_tracker.data.sources import DIRECTORY, MANIFEST, SOURCE_BUND, SOURCE_ERRORS, Sources, load_sources
from climate_risk_tracker.data.validation import Severity, format_report, validate_daily
from climate_risk_tracker.reporting.report import baseline_figure, format_percent, render_report, write_report

BUND_LABEL = f"{BUND} (konstruiert)"
BUND_RATE_LABEL = f"{BUND} (Spot-Rate)"
REPORT_NAME = "baseline_report.md"
IMAGE_NAME = "baseline_kennzahlen.png"
VALIDATION_NAME = "validierung.txt"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Baseline-Report für die grüne Bundesanleihe, den Zwilling und die Bund-Referenz erzeugen.")
    parser.add_argument("--adressliste", type=Path, default=MANIFEST, help=f"Adressliste der Monatsdateien (Standard {MANIFEST})")
    parser.add_argument("--daten", type=Path, default=DIRECTORY, help=f"Ordner für die Monatsdateien (Standard {DIRECTORY})")
    parser.add_argument("--ausgabe", type=Path, default=Path("docs/ergebnisse/baseline"), help="Zielordner für Report und Plot")
    args = parser.parse_args(argv)

    try:
        sources = load_sources(args.adressliste, args.daten)
    except SOURCE_ERRORS as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    inputs = [
        SeriesInput(GREEN, sources.green),
        SeriesInput(TWIN, sources.twin),
        SeriesInput(BUND_LABEL, zero_coupon_index(sources.bund_yield, maturity_years=BUND_MATURITY_YEARS)),
    ]
    # The checks run on the published values: prices of the bonds, the rate of the reference.
    findings = {
        GREEN: validate_daily(sources.green, kind="value"),
        TWIN: validate_daily(sources.twin, kind="value"),
        BUND_RATE_LABEL: validate_daily(sources.bund_yield, kind="rate"),
    }
    broken = [name for name, f in findings.items() if (f["severity"] == Severity.ERROR).any()]
    if broken:
        for name in broken:
            print(format_report(findings[name], name), file=sys.stderr)
        return 1

    table = baseline_table(inputs)
    cutoff = sources.cutoff.strftime("%d.%m.%Y")
    source = f"Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag {cutoff}."
    report = render_report(
        table,
        created=date.today(),
        data_note=data_note(sources),
        image=IMAGE_NAME,
        findings=findings,
        validation_file=VALIDATION_NAME,
        notes=missing_day_notes(sources.gaps),
        source=source,
        reading_notes=reading_notes(sources.bund_yield),
    )
    figure = baseline_figure(table, source=source)

    written = write_report(report, figure, args.ausgabe, report_name=REPORT_NAME, image_name=IMAGE_NAME)
    validation_path = args.ausgabe / VALIDATION_NAME
    # The file is the full record the report points to, so no INFO line is cut off here.
    full = "\n\n".join(format_report(f, name, max_lines_per_check=len(f)) for name, f in findings.items())
    validation_path.write_text(full + "\n", encoding="utf-8")

    print(report)
    for path in [*written, validation_path]:
        print(f"geschrieben: {path}")
    return 0


def data_note(sources: Sources) -> str:
    """Origin and data state of the series, for the line under the report title."""
    fetched = sources.as_of[SOURCE_BUND].strftime("%d.%m.%Y")
    first, last = (pd.Period(m, freq="M").strftime("%m/%Y") for m in sources.months)
    return (
        "Daten: Deutsche Bundesbank. Anleihekurse aus den Monatsdateien „Kurse und Renditen börsennotierter "
        f"Bundeswertpapiere“ ({first} bis {last}, Adressliste mit Prüfsummen); Spot-Rate 5 Jahre aus der "
        f"Zinsstruktur börsennotierter Bundeswertpapiere (BBSIS), abgerufen am {fetched}. "
        f"Alle Reihen enden am Stichtag {sources.cutoff:%d.%m.%Y} (ADR-0010)."
    )


def reading_notes(bund_yield: pd.Series) -> list[str]:
    """Notes on how the three series are built and what that means for the measures."""
    unchanged = int((bund_yield.diff().iloc[1:] == 0).sum())
    changes = len(bund_yield) - 1
    return [
        f"**{GREEN} und {TWIN}:** Börsenkurs der Anleihe in EUR (DE0001030708 und DE0001102507). Beide haben 0 % Kupon, "
        "die Rendite aus dem Kurs ist also der ganze Ertrag (ADR-0010, E1). Die Restlaufzeit sinkt von zehn auf "
        "unter vier Jahre, damit sinkt über die Zeit auch das Zinsrisiko; frühe und späte Jahre sind nicht direkt vergleichbar.",
        f"**{BUND_LABEL}:** Nullkuponanleihe mit konstanter Restlaufzeit von {BUND_MATURITY_YEARS} Jahren, berechnet aus "
        "der Spot-Rate der Bundesbank (jährliche Verzinsung, ADR-0010, E2). Kein handelbares Papier; der Wertindex "
        "startet bei 100 und dient nur der Berechnung des Drawdowns.",
        f"**Rundung:** Die Bundesbank veröffentlicht die Spot-Rate mit zwei Nachkommastellen. An {_thousands(unchanged)} "
        f"von {_thousands(changes)} Tagen ({format_percent(unchanged / changes)}) ändert sie sich nicht; die Tagesrenditen "
        "der Bund-Referenz liegen auf einem Raster von rund 0,05 %.",
    ]


def missing_day_notes(gaps: pd.DataFrame) -> list[str]:
    """One line per bond with trading days missing after its first listing."""
    if gaps.empty:
        return ["Anleihepaar: keine fehlenden Handelstage nach der ersten Notierung"]
    return [f"{ISIN_NAMES.get(isin, isin)}: {len(group)} fehlende Handelstage nach der ersten Notierung" for isin, group in gaps.groupby("isin")]


def _thousands(number: int) -> str:
    """Whole number with a dot as thousands separator, e.g. 7.441."""
    return f"{number:,}".replace(",", ".")


if __name__ == "__main__":
    sys.exit(main())
