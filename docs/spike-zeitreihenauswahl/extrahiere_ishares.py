"""Spike-Werkzeug: iShares-Excel-Export (SpreadsheetML, Endung .xls) in CSV-Dateien umwandeln.

Liest die Blaetter "Historical NAVs" und
"Growth of Hypothetical 10,000" und schreibt:
    gron_nav_dist.csv
    NAV der ausschuettenden Anteilsklasse

    gron_gesamtertrag.csv
    Wertentwicklung des Fonds, Basis 10.000, mit reinvestiertem Ertrag
    index_bbg_msci_euro_green_sri.csv
    Wertentwicklung des Vergleichsindex, Basis 10.000

Aufruf:
    python extrahiere_ishares.py "pfad/zur/datei.xls" [zielordner]
"""

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

NS = {"ss": "urn:schemas-microsoft-com:office:spreadsheet"}
ATTR_NAME = "{urn:schemas-microsoft-com:office:spreadsheet}Name"
MONATE = {"jan": 1, "feb": 2, "mar": 3, "mär": 3, "apr": 4, "mai": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dez": 12}


def lade_blaetter(pfad):
    text = Path(pfad).read_text(encoding="utf-8")
    # Die Datei enthaelt unmaskierte "&" (z.B. "S&P"), daher vor dem Parsen maskieren
    text = re.sub(r"&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", text)
    wurzel = ET.fromstring(text.encode("utf-8"))
    blaetter = {}
    for blatt in wurzel.findall("ss:Worksheet", NS):
        zeilen = []
        for zeile in blatt.findall("ss:Table/ss:Row", NS):
            werte = []
            for zelle in zeile.findall("ss:Cell", NS):
                daten = zelle.find("ss:Data", NS)
                werte.append(None if daten is None else (daten.text or "").strip())
            zeilen.append(werte)
        blaetter[blatt.get(ATTR_NAME)] = zeilen
    return blaetter


def parse_datum(text):
    """'25.März2021' oder 'Do., 12 Nov. 2026' -> Timestamp, sonst None."""
    treffer = re.search(r"(\d{1,2})\.?\s*([A-Za-zäÄ]+)\.?\s*(\d{4})", text)
    if not treffer:
        return None
    monat = MONATE.get(treffer.group(2).lower()[:3])
    return None if monat is None else pd.Timestamp(int(treffer.group(3)), monat, int(treffer.group(1)))


def parse_zahl(text):
    """'8.531,17' -> 8531.17; alles andere -> None."""
    if text and re.match(r"^-?[\d.]*\d,\d+$|^-?\d+$", text):
        return float(text.replace(".", "").replace(",", "."))
    return None


def tabelle(zeilen, spalte):
    """Datum in Spalte 0, Wert in Spalte `spalte`;
    Zeilen ohne erkennbares Datum werden uebersprungen."""
    ergebnis = {}
    for zeile in zeilen:
        if zeile and zeile[0] and len(zeile) > spalte:
            datum, wert = parse_datum(zeile[0]), parse_zahl(zeile[spalte])
            if datum is not None and wert is not None:
                ergebnis[datum] = wert
    return pd.Series(ergebnis, name="Close").sort_index().rename_axis("Date")


def main():
    quelle = sys.argv[1]
    ziel = Path(sys.argv[2] if len(sys.argv) > 2 else "daten")
    ziel.mkdir(exist_ok=True)
    blaetter = lade_blaetter(quelle)
    nav = tabelle(blaetter["Historical NAVs"], 1)
    start = nav.index.min()
    # Auflegung; das Growth-Blatt enthaelt davor zwei Platzhalterzeilen mit 10.000
    auftraege = {
        "gron_nav_dist.csv": nav,
        "gron_gesamtertrag.csv": tabelle(blaetter["Growth of Hypothetical 10,000"], 1).loc[start:],
        "index_bbg_msci_euro_green_sri.csv": tabelle(blaetter["Growth of Hypothetical 10,000"], 2).loc[start:],
    }
    for datei, serie in auftraege.items():
        serie.to_csv(ziel / datei)
        print(f"{datei}: {len(serie)} Werte, {serie.index.min().date()} bis {serie.index.max().date()}")


if __name__ == "__main__":
    main()
