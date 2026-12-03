"""Build the regression dataset and the daily return series in one command (issues #10, #101).

Loads the public sources (needs network; monthly files already in daten/bundesbank/ are
only checked against their checksum): prices of the green Federal bond 2030 and its twin
from the Bundesbank monthly files, the Bundesbank 5-year spot rate and the ECB 5-year AAA
yield. All series end on the cut-off date, the last day of the last month in the address
list (sources.py). Builds both datasets with their data state (ADR-0008) and writes them to
ergebnis/datensatz/. The files are intermediate files that this script rebuilds at any
time; they stay local (ergebnis/ is blocked by .gitignore and the pre-commit hook).

Usage:
    python scripts/analysis/build_dataset.py
    python scripts/analysis/build_dataset.py --ausgabe ergebnis/datensatz
"""

import argparse
import sys
from pathlib import Path

from climate_risk_tracker.analysis.dataset import build_datasets, summary, write_datasets
from climate_risk_tracker.data.sources import DIRECTORY, MANIFEST, SOURCE_ERRORS, load_sources


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Regressionsdatensatz und tägliche Renditereihen erzeugen.")
    parser.add_argument("--adressliste", type=Path, default=MANIFEST, help=f"Adressliste der Monatsdateien (Standard {MANIFEST})")
    parser.add_argument("--daten", type=Path, default=DIRECTORY, help=f"Ordner für die Monatsdateien (Standard {DIRECTORY})")
    parser.add_argument("--ausgabe", type=Path, default=Path("ergebnis/datensatz"), help="Zielordner")
    args = parser.parse_args(argv)

    try:
        sources = load_sources(args.adressliste, args.daten)
    except SOURCE_ERRORS as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    regression, daily = build_datasets(sources)
    written = write_datasets(regression, daily, args.ausgabe, cutoff=sources.cutoff, gaps=sources.gaps)

    info = summary(regression, daily, cutoff=sources.cutoff, gaps=sources.gaps)
    reg = info["regression"]
    print(f"Stichtag: {info['cutoff']} (Adressliste {sources.months[0]} bis {sources.months[1]})")
    print("Datenstand:")
    for name, ts in info["as_of"].items():
        print(f"  {name}: {ts}")
    print(f"Regression: {reg['months']} Monate von {reg['start']} bis {reg['end']}")
    print(f"  Beginn begrenzt durch {', '.join(reg['start_limited_by'])}, Ende durch {', '.join(reg['end_limited_by'])}")
    print(f"  Lücken: {', '.join(reg['gaps']) or 'keine'}")
    for name, d in info["daily"].items():
        print(f"Tagesrenditen {name}: {d['returns']} von {d['start']} bis {d['end']}")
    missing = {name: len(days) for name, days in info["missing_days"].items()}
    print(f"Fehlende Handelstage der Anleihen: {missing or 'keine'}")
    for path in written:
        print(f"geschrieben: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
