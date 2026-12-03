"""Create the address list of the Bundesbank monthly files (issue #100, ADR-0010).

Pages through the Bundesbank listing "Kurse und Renditen börsennotierter
Bundeswertpapiere", downloads each XLSX file of the chosen months once to compute its
sha256 checksum, and writes quellen/bundesbank_kurse.toml. Only closed months are allowed,
because the file of the running month changes every trading day. Needs network. The list
is committed; the files are not.

Usage:
    python scripts/data/bundesbank_adressliste.py
    python scripts/data/bundesbank_adressliste.py --von 2020-09 --bis 2026-11
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from climate_risk_tracker.data.bundesbank_download import (
    TIME_ZONE,
    DownloadError,
    build_manifest,
    collect_month_urls,
    last_closed_month,
    month_range,
    write_manifest,
)

FIRST_MONTH = "2020-09"  # first listing of the green Federal bond 2030 (ADR-0010)
OUTPUT = Path("quellen/bundesbank_kurse.toml")


def main(argv: list[str] | None = None) -> int:
    today = pd.Timestamp.now(tz=TIME_ZONE)
    last_closed = last_closed_month(today)
    parser = argparse.ArgumentParser(description="Adressliste der Bundesbank-Monatsdateien erzeugen.")
    parser.add_argument("--von", default=FIRST_MONTH, help=f"erster Monat (Standard {FIRST_MONTH})")
    parser.add_argument("--bis", default=last_closed, help=f"letzter Monat, nur abgeschlossene (Standard {last_closed})")
    parser.add_argument("--ausgabe", type=Path, default=OUTPUT, help=f"Zieldatei (Standard {OUTPUT})")
    args = parser.parse_args(argv)

    try:
        months = month_range(args.von, args.bis)
    except ValueError as exc:
        parser.error(str(exc))
    if args.bis > last_closed:
        parser.error(f"{args.bis} ist noch nicht abgeschlossen; letzter abgeschlossener Monat ist {last_closed}")

    try:
        print("Listenseite durchsuchen ...")
        urls = collect_month_urls()
        print(f"  {len(urls)} Monate mit XLSX-Datei, {min(urls)} bis {max(urls)}")
        print(f"Dateien {args.von} bis {args.bis} laden und Prüfsummen bilden ({len(months)} Monate) ...")
        entries = build_manifest(urls, months)
    except DownloadError as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1

    path = write_manifest(entries, args.ausgabe, created=today.date())
    print(f"Geschrieben: {path} ({len(entries)} Monate)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
