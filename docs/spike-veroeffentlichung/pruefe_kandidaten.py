"""Spike #92, Schritt 4: Ersatzreihen abrufen und gegen die K.-o.-Kriterien prüfen.

Wegwerfcode für den Spike, kein Produktcode. Ruft die Kandidaten ab, zählt Werte und
Renditen bis Ende November 2026 und macht eine Plausibilitätsprüfung der Renditen einer
Nullkuponanleihe mit konstanter Restlaufzeit (5 Jahre):

    r_t ≈ y_{t-1} · Δ − T · (y_t − y_{t-1}),   y in Dezimalschreibweise, Δ = 1/252

Aufruf aus dem Repo-Wurzelverzeichnis (venv mit `pip install -e ".[dev]"`):

    python docs/spike-veroeffentlichung/pruefe_kandidaten.py

Alle Reihen sind öffentliche Statistiken (EZB, Bundesbank); die Ausgabe darf in die
Spike-Notiz.
"""

from __future__ import annotations

import io
import sys

import numpy as np
import pandas as pd
import requests

from climate_risk_tracker.data.ecb_client import EcbError, fetch

MATURITY_YEARS = 5
DAY_FRACTION = 1 / 252
END = pd.Timestamp("2026-11-30")
MIN_RETURNS = 1_000  # K.-o.-Kriterium 4

ECB_CANDIDATES = {
    "EZB YC AAA 5J": ("YC", "B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y"),
    "EZB YC alle Emittenten 5J": ("YC", "B.U2.EUR.4F.G_N_C.SV_C_YM.SR_5Y"),
}
BBK_URL = "https://api.statistiken.bundesbank.de/rest/data/{flow}/{key}"
# Ob die Spot-Rate (ZST) als Tagesreihe abrufbar ist, ist offen; die aus der Zinsstruktur
# abgeleitete Kuponrendite (ZAR) ist als Tagesreihe gelistet und dient als Ersatz. Für ZAR
# ist die Nullkuponformel nur eine Näherung.
BBK_CANDIDATES = {
    "Bundesbank Zinsstruktur Bund 5J (Spot, ZST)": ("BBSIS", "D.I.ZST.ZI.EUR.S1311.B.A604.R05XX.R.A.A._Z._Z.A"),
    "Bundesbank Bund 5J (Kuponrendite, ZAR)": ("BBSIS", "D.I.ZAR.ZI.EUR.S1311.B.A604.R05XX.R.A.A._Z._Z.A"),
}


def load_ecb(dataflow: str, key: str) -> pd.Series:
    frame = fetch(dataflow, key, "2004-01-01")
    return frame.set_index("date")["value"].sort_index()


def load_bbk(flow: str, key: str) -> pd.Series:
    response = requests.get(
        BBK_URL.format(flow=flow, key=key),
        params={"startPeriod": "1997-01-01"},
        headers={"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"},
        timeout=60,
    )
    if response.status_code != 200:
        raise RuntimeError(f"HTTP {response.status_code}: {response.text[:300]}")
    # The Bundesbank delivers SDMX-CSV with ";" as separator. Decide by the header line only,
    # because titles in the data rows may contain commas.
    separator = ";" if ";" in response.text.split("\n", 1)[0] else ","
    frame = pd.read_csv(io.StringIO(response.text), sep=separator, dtype=str)
    if not {"TIME_PERIOD", "OBS_VALUE"} <= set(frame.columns):
        raise RuntimeError(f"Unerwartete Spalten: {list(frame.columns)}")
    # Decimal comma possible; missing values come as "." or empty and become NaN.
    values = pd.to_numeric(frame["OBS_VALUE"].str.replace(",", ".", regex=False), errors="coerce")
    series = pd.Series(values.to_numpy(), index=pd.to_datetime(frame["TIME_PERIOD"]), name="value")
    return series.dropna().sort_index()


def zero_coupon_returns(yields_percent: pd.Series) -> pd.Series:
    """Daily log returns of a constant-maturity zero-coupon bond (roll-down ignored)."""
    y = yields_percent / 100
    return (y.shift(1) * DAY_FRACTION - MATURITY_YEARS * y.diff()).dropna()


def describe(name: str, yields: pd.Series) -> pd.Series | None:
    yields = yields[yields.index <= END]
    returns = zero_coupon_returns(yields)
    gaps = yields.index.to_series().diff().dt.days
    print(f"\n{name}")
    print(f"  Werte: {len(yields):>6}   {yields.index.min():%d.%m.%Y} bis {yields.index.max():%d.%m.%Y}")
    print(f"  Renditen: {len(returns):>6}   K.-o. 4 (>= {MIN_RETURNS}): {'erfüllt' if len(returns) >= MIN_RETURNS else 'NICHT erfüllt'}")
    print(f"  Größte Lücke: {int(gaps.max())} Kalendertage; Lücken > 5 Tage: {int((gaps > 5).sum())}")
    print(f"  Zins: min {yields.min():.2f} %, max {yields.max():.2f} %")
    print(f"  Tagesrendite: Volatilität p. a. {returns.std() * np.sqrt(252):.2%}, min {returns.min():.2%}, max {returns.max():.2%}")
    return returns


def main() -> int:
    results: dict[str, pd.Series] = {}
    for name, (dataflow, key) in ECB_CANDIDATES.items():
        try:
            results[name] = describe(name, load_ecb(dataflow, key))
        except EcbError as exc:
            print(f"\n{name}: Abruf fehlgeschlagen: {exc}")
    for name, (flow, key) in BBK_CANDIDATES.items():
        try:
            results[name] = describe(name, load_bbk(flow, key))
        except (requests.RequestException, RuntimeError) as exc:
            print(f"\n{name}: Abruf fehlgeschlagen: {exc}")

    if len(results) >= 2:
        frame = pd.DataFrame(results).dropna()
        print(f"\nKorrelation der Tagesrenditen (gemeinsame Tage: {len(frame)})")
        print(frame.corr().round(3).to_string())
        lag_check(results)
    return 0


def lag_check(results: dict[str, pd.Series]) -> None:
    """Does a shifted day explain the low correlation between ECB and Bundesbank?

    If the two curves are measured at different times of day, today's ECB return partly
    matches tomorrow's Bundesbank return, and weekly returns correlate much more strongly.
    """
    ecb, bbk = "EZB YC AAA 5J", "Bundesbank Zinsstruktur Bund 5J (Spot, ZST)"
    if ecb not in results or bbk not in results:
        return
    pair = pd.DataFrame({"ecb": results[ecb], "bbk": results[bbk]}).dropna()
    print(f"\nVersatzprüfung {ecb} gegen {bbk}")
    for lag, label in ((-1, "Vortag"), (0, "selben Tag"), (1, "Folgetag")):
        print(f"  EZB-Rendite gegen Bundesbank-Rendite vom {label}: {pair['ecb'].corr(pair['bbk'].shift(-lag)):.3f}")
    weekly = pair.resample("W-FRI").sum()
    print(f"  Wochenrenditen (Freitag): {weekly['ecb'].corr(weekly['bbk']):.3f}")


if __name__ == "__main__":
    sys.exit(main())
