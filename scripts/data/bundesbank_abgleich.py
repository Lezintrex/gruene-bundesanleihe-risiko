"""Check the Bundesbank monthly files for the twin pair over all months (issue #100, ADR-0010).

Downloads the files of the address list quellen/bundesbank_kurse.toml to daten/bundesbank/
(only missing ones; every file is checked against its checksum), reads the green Federal
bond 2030 and its conventional twin from all months and prints counts: trading days,
first and last day per ISIN, and gaps after the first listing. Prints no prices. A
changed header in an older file stops the run with the worksheet name. Needs network on
the first run.

Usage:
    python scripts/data/bundesbank_abgleich.py
"""

import argparse
import sys
from pathlib import Path

from climate_risk_tracker.data.bundesbank_download import DownloadError, ManifestError, load_manifest
from climate_risk_tracker.data.bundesbank_kurse import TWIN_PAIR, BundesbankFormatError, load_prices

MANIFEST = Path("quellen/bundesbank_kurse.toml")
DIRECTORY = Path("daten/bundesbank")
MAX_GAPS_SHOWN = 20


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bundesbank-Monatsdateien für das Zwillingspaar prüfen.")
    parser.add_argument("--adressliste", type=Path, default=MANIFEST, help=f"Adressliste (Standard {MANIFEST})")
    parser.add_argument("--daten", type=Path, default=DIRECTORY, help=f"Ordner für die Dateien (Standard {DIRECTORY})")
    args = parser.parse_args(argv)
    if not args.adressliste.exists():
        parser.error(f"{args.adressliste} fehlt; erst scripts/data/bundesbank_adressliste.py ausführen")

    try:
        manifest = load_manifest(args.adressliste)
        print(f"{len(manifest)} Monate laut Adressliste, {manifest[0].month} bis {manifest[-1].month}")
        result = load_prices(manifest, args.daten, TWIN_PAIR)
    except (ManifestError, DownloadError, BundesbankFormatError, ValueError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1

    days = result.trading_days
    print(f"{len(days)} Handelstage, {days[0].date()} bis {days[-1].date()}")
    print()
    print(result.summary().to_string(formatters={"first": _day, "last": _day}))
    if not result.gaps.empty:
        print()
        print(f"Lücken nach der ersten Notierung ({len(result.gaps)}):")
        for row in result.gaps.head(MAX_GAPS_SHOWN).itertuples():
            print(f"  {row.isin} {row.date.date()}")
        if len(result.gaps) > MAX_GAPS_SHOWN:
            print(f"  ... und {len(result.gaps) - MAX_GAPS_SHOWN} weitere")
    return 0


def _day(value) -> str:
    return value.date().isoformat()


if __name__ == "__main__":
    sys.exit(main())
