"""Report on the green premium of all green Federal securities and their twins (issue #104).

Reads the pair list quellen/gruene_zwillinge.toml and the Bundesbank monthly files of the
address list quellen/bundesbank_kurse.toml (downloaded to daten/bundesbank if missing, checked
against their checksums), checks coupon and maturity of every pair against the files, computes
the premium per pair and trading day and writes the report with two plots to
docs/ergebnisse/gruene-praemie/. The hand-written, dated interpretation
(deutung_gruene_praemie.md) in that folder is linked, never written.
The data are public Bundesbank data, so the results may be published with the source (ADR-0010).

Usage:
    python scripts/reporting/green_premium_report.py
    python scripts/reporting/green_premium_report.py --daten daten/bundesbank --ausgabe docs/ergebnisse/gruene-praemie
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from climate_risk_tracker.analysis.green_premium import PairMismatchError, green_premium
from climate_risk_tracker.data.bundesbank_download import DownloadError, ManifestError, load_manifest
from climate_risk_tracker.data.bundesbank_kurse import BundesbankFormatError, load_prices
from climate_risk_tracker.data.green_twins import PAIR_LIST, PairListError, load_pairs
from climate_risk_tracker.data.sources import DIRECTORY, MANIFEST
from climate_risk_tracker.reporting.green_premium import (
    INTERPRETATION_FILE,
    MISSING_INTERPRETATION,
    PLOT_MATURITY,
    PLOT_TIME,
    REPORT_FILE,
    maturity_figure,
    render_green_premium_report,
    time_figure,
)
from climate_risk_tracker.reporting.model_comparison import interpretation_note

ERRORS = (ManifestError, DownloadError, BundesbankFormatError, PairListError, PairMismatchError, ValueError)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report zur grünen Prämie aller grünen Bundeswertpapiere und ihrer Zwillinge erzeugen.")
    parser.add_argument("--quellen", type=Path, default=MANIFEST, help="Adressliste der Monatsdateien")
    parser.add_argument("--paare", type=Path, default=PAIR_LIST, help="Zuordnung grüner Papiere zu ihren Zwillingen")
    parser.add_argument("--daten", type=Path, default=DIRECTORY, help="lokaler Ordner der Monatsdateien")
    parser.add_argument("--ausgabe", type=Path, default=Path("docs/ergebnisse/gruene-praemie"), help="Zielordner für den Report")
    args = parser.parse_args(argv)

    try:
        manifest = load_manifest(args.quellen)
        pairs = load_pairs(args.paare)
        prices = load_prices(manifest, args.daten, [isin for pair in pairs for isin in pair.isins])
        result = green_premium(prices, pairs)
    except ERRORS as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    # Same cut-off as the other reports: the last day of the last month in the address list (sources.py).
    cutoff = pd.Period(manifest[-1].month, freq="M").end_time.normalize()
    source = f"Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag {cutoff:%d.%m.%Y}."

    args.ausgabe.mkdir(parents=True, exist_ok=True)
    time_title = "Grüne Prämie je Paar: Rendite grün minus Zwilling"
    maturity_title = "Mittlere grüne Prämie je Paar über der mittleren Restlaufzeit"
    time_figure(result.daily, title=time_title, source=source).savefig(args.ausgabe / PLOT_TIME, facecolor="white")
    maturity_figure(result.statistics, title=maturity_title, source=source).savefig(args.ausgabe / PLOT_MATURITY, facecolor="white")

    report = render_green_premium_report(
        result,
        created=date.today(),
        cutoff=cutoff,
        source=source,
        images=[(time_title, PLOT_TIME), (maturity_title, PLOT_MATURITY)],
        interpretation=interpretation_note(args.ausgabe / INTERPRETATION_FILE, cutoff, missing=MISSING_INTERPRETATION),
    )
    path = args.ausgabe / REPORT_FILE
    path.write_text(report, encoding="utf-8")

    print(report)
    for row in result.statistics.itertuples(index=False):
        print(f"{row.pair}: {row.days} Tage in den Kennzahlen, {row.excluded_days} mit Restlaufzeit unter einem Jahr")
    print(f"geschrieben: {path}, {PLOT_TIME}, {PLOT_MATURITY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
