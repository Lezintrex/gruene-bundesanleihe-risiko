"""Report on the interest-rate sensitivity of the green Federal bond 2030 (issue #50).

Reads the regression dataset from ergebnis/datensatz/ (written by scripts/analysis/build_dataset.py,
no network needed here) and the maturity of the bond from quellen/gruene_zwillinge.toml,
regresses the monthly log returns on the changes of the ECB 5-year AAA yield, compares the
slope with -D/100 and writes the report with one plot to docs/ergebnisse/zinssensitivitaet/.
The hand-written, dated interpretation (deutung_zinssensitivitaet.md) in that folder is
linked, never written. The data are public Bundesbank and ECB data, so the results may be
published with the source (ADR-0010).

Usage:
    python scripts/reporting/interest_sensitivity_report.py
    python scripts/reporting/interest_sensitivity_report.py --datensatz ergebnis/datensatz --ausgabe docs/ergebnisse/zinssensitivitaet
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from climate_risk_tracker.analysis.dataset import GREEN, SOURCE_TEXT, YIELD, read_regression_dataset
from climate_risk_tracker.analysis.interest_sensitivity import compare_with_duration, fit, remaining_maturity_years
from climate_risk_tracker.data.bundesbank_kurse import GREEN_BOND
from climate_risk_tracker.data.green_twins import PAIR_LIST, PairListError, load_pairs
from climate_risk_tracker.reporting.interest_sensitivity import (
    INTERPRETATION_FILE,
    MISSING_INTERPRETATION,
    PLOT_FILE,
    REPORT_FILE,
    render_interest_sensitivity_report,
    scatter_figure,
)
from climate_risk_tracker.reporting.model_comparison import interpretation_note


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report zur Zinssensitivität der grünen Bundesanleihe 2030 erzeugen.")
    parser.add_argument("--datensatz", type=Path, default=Path("ergebnis/datensatz"), help="Ordner mit dem Regressionsdatensatz (build_dataset.py)")
    parser.add_argument("--paare", type=Path, default=PAIR_LIST, help="Zuordnung grüner Papiere zu ihren Zwillingen (Fälligkeit)")
    parser.add_argument("--ausgabe", type=Path, default=Path("docs/ergebnisse/zinssensitivitaet"), help="Zielordner für den Report")
    args = parser.parse_args(argv)

    try:
        regression, cutoff = read_regression_dataset(args.datensatz)
    except (FileNotFoundError, ValueError) as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        print("Zuerst den Datensatz erzeugen: python scripts/analysis/build_dataset.py", file=sys.stderr)
        return 1
    try:
        maturity = next(pd.Timestamp(pair.maturity) for pair in load_pairs(args.paare) if pair.green == GREEN_BOND)
    except (PairListError, StopIteration):
        print(f"Keine Fälligkeit für {GREEN_BOND} in {args.paare}", file=sys.stderr)
        return 1

    result = fit(regression.data)
    remaining = remaining_maturity_years(regression.data.index, maturity)
    comparison = compare_with_duration(result, remaining)

    source = f"Quelle: Deutsche Bundesbank, EZB-Statistiken, eigene Berechnungen. Stichtag {cutoff:%d.%m.%Y}."
    title = "Monatsrendite der grünen Bundesanleihe 2030 über der Zinsänderung"
    args.ausgabe.mkdir(parents=True, exist_ok=True)
    figure = scatter_figure(regression.data, result, comparison, remaining, title=title, source=source)
    figure.savefig(args.ausgabe / PLOT_FILE, facecolor="white")

    report = render_interest_sensitivity_report(
        result,
        comparison,
        regression.common,
        created=date.today(),
        cutoff=cutoff,
        as_of=regression.as_of,
        sources={name: SOURCE_TEXT[name] for name in (GREEN, YIELD)},
        maturity=maturity,
        source=source,
        image=(title, PLOT_FILE),
        interpretation=interpretation_note(args.ausgabe / INTERPRETATION_FILE, cutoff, missing=MISSING_INTERPRETATION),
    )
    path = args.ausgabe / REPORT_FILE
    path.write_text(report, encoding="utf-8")

    print(report)
    print(f"Monate: {result.months} ({result.start:%m/%Y} bis {result.end:%m/%Y})")
    print(f"Mittlere Restlaufzeit D: {comparison.duration_years:.2f} Jahre, implizite Duration {comparison.implied_duration_years:.2f} Jahre")
    print(f"Autokorrelation der Residuen (1. Ordnung): {result.residual_autocorrelation:.3f}")
    print(f"geschrieben: {path}, {PLOT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
