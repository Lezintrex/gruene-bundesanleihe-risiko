"""Spike-Werkzeug: Kandidaten-Zeitreihen sichten (Schritt 2 und 3 aus ISSUE.md).

Wegwerfcode fuer den Spike, kein Produktcode. Liest kandidaten.csv, laedt jede Reihe,
misst Kennzahlen und prueft den gemeinsamen Zeitraum.

Aufruf:
    python sichtung.py kandidaten.csv
    python sichtung.py kandidaten.csv --plots
"""

import argparse
import io
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ECB_URL = "https://data-api.ecb.europa.eu/service/data/{flow}/{key}"
SNAPSHOT_DIR = Path("snapshots")
ERGEBNIS_DIR = Path("ergebnis")


# --------------------------------------------------------------------------- Laden


def parse_ecb_csv(text, name):
    """CSV-Text der ECB-API (format=csvdata) in eine Series mit DatetimeIndex umwandeln."""
    df = pd.read_csv(io.StringIO(text))
    if "KEY" in df.columns and df["KEY"].nunique() != 1:
        raise ValueError(f"{name}: Abfrage liefert {df['KEY'].nunique()} Reihen, erwartet genau 1 (Key zu unspezifisch)")
    zeit = df["TIME_PERIOD"].astype(str)
    if zeit.str.contains("Q").any():
        index = pd.PeriodIndex(zeit, freq="Q").to_timestamp()  # z.B. "2024-Q1"
    else:
        index = pd.to_datetime(zeit)
    serie = pd.Series(df["OBS_VALUE"].to_numpy(dtype=float), index=index, name=name)
    return serie.sort_index()


def lade_ecb(quelle, name):
    """quelle: 'DATAFLOW/SCHLUESSEL', z.B. 'YC/YC.B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y'."""
    flow, key = quelle.split("/", 1)
    # Das Data Portal zeigt Schluessel mit Dataset-Praefix ("YC.B.U2..."), die API erwartet
    # im Pfad nur den reinen Schluessel ("B.U2...") -> Praefix entfernen.
    if key.startswith(flow + "."):
        key = key[len(flow) + 1 :]
    antwort = requests.get(ECB_URL.format(flow=flow, key=key), params={"format": "csvdata"}, timeout=60)
    antwort.raise_for_status()
    return parse_ecb_csv(antwort.text, name)


def parse_datum(texte):
    """ISO ('2021-05-19') oder deutsch ('19.05.21' / '19.05.2021') in Datumswerte umwandeln."""
    texte = texte.astype(str).str.strip()
    if texte.str.match(r"^\d{4}-\d{2}-\d{2}").all():
        return pd.to_datetime(texte.str[:10], format="%Y-%m-%d")
    for fmt in ("%d.%m.%Y", "%d.%m.%y"):
        try:
            return pd.to_datetime(texte, format=fmt)
        except ValueError:
            continue
    raise ValueError("Datumsformat nicht erkannt (erwartet: 2021-05-19, 19.05.2021 oder 19.05.21)")


def parse_zahl(texte):
    """Zahlen mit Dezimalkomma ('4,8593', '1.234,5') in float umwandeln; englische Zahlen bleiben."""
    texte = texte.astype(str).str.strip()
    if texte.str.match(r"^-?[\d.]*\d,\d+$").mean() > 0.5:
        texte = texte.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(texte, errors="coerce")


def lade_csv(quelle, name):
    """quelle: 'pfad.csv' oder 'pfad.csv:Spalte'. Erste Spalte = Datum.

    Trennzeichen (Tab, Semikolon, Komma), Dezimalkomma und deutsches Datum werden erkannt, damit
    Tabellen von Kursportalen direkt eingefuegt werden koennen. Ohne Spaltenangabe wird 'Close',
    sonst 'Schluss', sonst die erste Spalte nach dem Datum genommen.
    """
    pfad, _, spalte = quelle.partition(":")
    kopf = Path(pfad).read_text(encoding="utf-8-sig").splitlines()[0]
    trenner = "\t" if "\t" in kopf else ";" if ";" in kopf else ","
    df = pd.read_csv(pfad, sep=trenner, dtype=str, index_col=False)
    df.columns = [c.strip().replace("\n", " ") for c in df.columns]
    if not spalte:
        spalte = next((c for c in ("Close", "Schluss") if c in df.columns), df.columns[1])
    werte = parse_zahl(df[spalte])
    werte.index = parse_datum(df.iloc[:, 0])
    return werte.dropna().sort_index().rename(name)


def lade_yahoo(quelle, name):
    """quelle: Ticker, z.B. 'GRON.DE'. Benoetigt yfinance. Nutzungsbedingungen vorher lesen."""
    import yfinance as yf

    df = yf.download(quelle, period="max", auto_adjust=False, progress=False)
    spalte = df["Adj Close"] if "Adj Close" in df.columns else df["Close"]
    serie = spalte.squeeze().dropna().astype(float).rename(name)
    serie.index = pd.to_datetime(serie.index).tz_localize(None)
    return serie


LADER = {"ecb": lade_ecb, "csv": lade_csv, "yahoo": lade_yahoo}


# --------------------------------------------------------------------------- Messen


def monatlich(serie):
    """Auf Monatsende-Werte (letzter Wert je Monat) bringen, Index = Monatsperiode."""
    m = serie.dropna().resample("ME").last().dropna()
    m.index = m.index.to_period("M")
    return m


def luecken_anteil(serie):
    """Anteil fehlender Zeitpunkte gegenueber dem erwarteten Raster (nach medianem Abstand)."""
    s = serie.dropna()
    if len(s) < 3:
        return None
    abstand = s.index.to_series().diff().dt.days.median()
    if abstand <= 4:
        erwartet = len(pd.bdate_range(s.index.min(), s.index.max()))
    elif 27 <= abstand <= 32:
        erwartet = len(pd.period_range(s.index.min(), s.index.max(), freq="M"))
        return 1 - s.index.to_period("M").nunique() / erwartet
    else:
        return None
    return 1 - len(s) / erwartet


def vergleich_mit_vorherigem_abruf(serie, kid):
    """Aktuellen Abruf speichern und mit dem juengsten frueheren Snapshot vergleichen (Revisionen)."""
    SNAPSHOT_DIR.mkdir(exist_ok=True)
    heute = SNAPSHOT_DIR / f"{kid}_{date.today().isoformat()}.csv"
    frueher = sorted(p for p in SNAPSHOT_DIR.glob(f"{kid}_*.csv") if p != heute)
    serie.to_csv(heute, header=True)
    if not frueher:
        return None
    alt = pd.read_csv(frueher[-1], index_col=0, parse_dates=True).iloc[:, 0]
    gemeinsam = serie.index.intersection(alt.index)
    if len(gemeinsam) == 0:
        return None
    return float((serie.loc[gemeinsam] - alt.loc[gemeinsam]).abs().max())


def kennzahlen(serie, kid):
    s = serie.dropna()
    monat = monatlich(s)
    fenster12 = monat.rolling(12).std().dropna()
    return {
        "id": kid,
        "start": s.index.min().date(),
        "ende": s.index.max().date(),
        "jahre": round((s.index.max() - s.index.min()).days / 365.25, 1),
        "n_beob": len(s),
        "abstand_tage_median": float(s.index.to_series().diff().dt.days.median()),
        "luecken_anteil": None if luecken_anteil(s) is None else round(luecken_anteil(s), 3),
        "nan_anteil_roh": round(float(serie.isna().mean()), 3),
        "n_monate": len(monat),
        "std_gesamt": round(float(s.std()), 4),
        "std0_fenster_12m": None if fenster12.empty else round(float((fenster12 == 0).mean()), 2),
        "max_abw_vs_vorher": vergleich_mit_vorherigem_abruf(serie, kid),
    }


# --------------------------------------------------------------------------- Ueberlappung


def gemeinsamer_zeitraum(reihen):
    """Monatliche Ueberlappung aller Reihen, plus: was waere ohne jeweils eine Reihe?"""
    monate = {k: monatlich(s) for k, s in reihen.items()}
    zeilen = []

    def fenster(ids):
        df = pd.concat([monate[i] for i in ids], axis=1, keys=ids).dropna()
        if df.empty:
            return None, None, 0
        return df.index.min(), df.index.max(), len(df)

    start, ende, n = fenster(list(monate))
    zeilen.append({"ohne": "(alle)", "start": start, "ende": ende, "n_monate": n})
    for kid in monate:
        rest = [i for i in monate if i != kid]
        if len(rest) < 2:
            continue
        start, ende, n = fenster(rest)
        zeilen.append({"ohne": kid, "start": start, "ende": ende, "n_monate": n})
    return pd.DataFrame(zeilen)


# --------------------------------------------------------------------------- Plot


def zeichne(serie, kid):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ERGEBNIS_DIR.mkdir(exist_ok=True)
    fig, achse = plt.subplots(figsize=(8, 3))
    serie.dropna().plot(ax=achse, lw=1)
    achse.set_title(kid)
    fig.tight_layout()
    fig.savefig(ERGEBNIS_DIR / f"plot_{kid}.png", dpi=120)
    plt.close(fig)


# --------------------------------------------------------------------------- Hauptprogramm


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kandidaten", help="CSV mit Spalten id,rolle,typ,quelle,kommentar")
    parser.add_argument("--plots", action="store_true", help="PNG je Kandidat in ergebnis/ speichern")
    args = parser.parse_args()

    kandidaten = pd.read_csv(args.kandidaten, comment="#", skip_blank_lines=True).fillna("")
    reihen, zeilen, fehler = {}, [], []

    for _, k in kandidaten.iterrows():
        kid, typ, quelle = k["id"], k["typ"], k["quelle"]
        if not quelle:
            fehler.append((kid, "keine Quelle eingetragen (noch offen)"))
            continue
        try:
            serie = LADER[typ](quelle, kid)
            reihen[kid] = serie
            zeilen.append({"rolle": k["rolle"], **kennzahlen(serie, kid)})
            if args.plots:
                zeichne(serie, kid)
        except Exception as exc:  # Spike: jede Reihe einzeln scheitern lassen
            fehler.append((kid, f"{type(exc).__name__}: {exc}"))

    pd.set_option("display.width", 200, "display.max_columns", None)
    ERGEBNIS_DIR.mkdir(exist_ok=True)
    if zeilen:
        ergebnis = pd.DataFrame(zeilen)
        print("\n=== Kennzahlen ===")
        print(ergebnis.to_string(index=False))
        ergebnis.to_csv(ERGEBNIS_DIR / f"sichtung_{date.today().isoformat()}.csv", index=False)
    if len(reihen) >= 3:
        print("\n=== Gemeinsamer Zeitraum (monatlich) ===")
        print(gemeinsamer_zeitraum(reihen).to_string(index=False))
    if fehler:
        print("\n=== Nicht geladen ===")
        for kid, grund in fehler:
            print(f"- {kid}: {grund}")
    return 0 if not fehler else 1


if __name__ == "__main__":
    sys.exit(main())
