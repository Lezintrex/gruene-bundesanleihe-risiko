# ADR-0004: Datenzugriff auf die EZB-API

- **Status:** angenommen
- **Datum:** 2026-11-17
- **Bezug:** Issue #7
- **Geändert:** 2026-11-24 (siehe ADR-0006)

## Kontext

Das Projekt braucht Zeitreihen aus dem ECB Data Portal (z. B. Leitzinsen, später
Klimaindikatoren). Die API ist öffentlich, braucht keinen Schlüssel und liefert
Daten über SDMX-REST:

```
GET https://data-api.ecb.europa.eu/service/data/{dataflow}/{key}?startPeriod=...&format=...
```

Alle späteren Schritte (Aufbereitung, Risikomaße, Modelle, Backtests) sollen mit
einer einheitlichen Datenstruktur arbeiten und nichts über die API wissen müssen.
Fehler beim Abruf sollen früh und eindeutig sichtbar werden, statt als leere oder
halbe Daten in die Analyse zu gelangen.

## Entscheidung

1. **Ein einziger Zugriffspunkt.** Nur `fetch(dataflow, key, start)` spricht mit
   der API. Sie liefert genau eine Zeitreihe als `pd.DataFrame` mit den Spalten
   `date` (datetime64) und `value` (float64), aufsteigend sortiert.
2. **CSV statt JSON.** Abgefragt wird `format=csvdata`. Die Antwort ist eine flache
   Tabelle, die pandas direkt einliest; das verschachtelte SDMX-JSON müsste erst
   manuell aufgelöst werden.
3. **Einheitliches Zeitformat.** Perioden werden auf ihren ersten Tag abgebildet
   (`2024-03` → 2024-03-01, `2024-Q2` → 2024-04-01). Beobachtungen ohne Wert
   werden verworfen.
   Für Monats-, Quartals- und Jahresreihen geändert durch ADR-0006: Perioden werden auf ihr Ende abgebildet.
4. **Eigene Fehlerhierarchie unter `EcbError`:**

   | Exception | Auslöser |
   |---|---|
   | `EcbNetworkError` | keine Verbindung, Timeout, HTTP 5xx |
   | `EcbQueryError` | HTTP 400, HTTP 404, Schlüssel trifft mehrere Serien |
   | `EcbEmptyResponseError` | HTTP 200 ohne verwertbare Beobachtungen |
   | `EcbError` | unerwartetes Antwortformat |

   Offensichtlich ungültige Argumente (leer, `/`, `?`, Leerzeichen) lösen schon vor
   dem Request einen `ValueError` aus, weil das ein Programmierfehler ist und kein
   Problem der API.
5. **Tests ohne Netzwerk.** Unit-Tests mocken die HTTP-Ebene mit `responses` auf
   Basis einer echten CSV-Antwort. Ein Integrationstest gegen die echte API ist mit
   `@pytest.mark.integration` markiert und läuft nur manuell (`pytest -m integration`).

## Betrachtete Alternativen

- **SDMX-JSON (`format=jsondata`):** enthält mehr Metadaten, ist aber deutlich
  aufwendiger zu parsen. Die Metadaten werden aktuell nicht gebraucht.
- **Fertige Bibliothek (z. B. `ecbdata`, `sdmx1`):** weniger eigener Code, aber
  eine zusätzliche Abhängigkeit und weniger Kontrolle über Fehlerbehandlung und
  Ausgabeformat. Für einen einzelnen, einfachen Endpunkt nicht nötig.
- **`pd.Series` mit DatetimeIndex statt DataFrame:** kompakter, aber `date` als
  explizite Spalte ist beim Zusammenführen mehrerer Quellen (EZB, ETF-Kurse)
  leichter nachvollziehbar. Der Index lässt sich bei Bedarf mit `set_index("date")`
  setzen.

## Konsequenzen

- **Positiv:** Der Rest des Codes hängt nur von einem DataFrame-Format ab. Ein
  Wechsel der Datenquelle oder des Antwortformats betrifft nur `ecb_client.py`.
  Aufrufer können alle Abruffehler mit einem `except EcbError` abfangen.
- **Bekannte Unschärfe:** Die API antwortet bei einem unbekannten Schlüssel **und**
  bei einem gültigen Schlüssel ohne Daten ab `start` gleichermaßen mit HTTP 404
  ([Statuscodes der API](https://data.ecb.europa.eu/help/api/status-codes)).
  `fetch` kann beides nicht unterscheiden und nennt in der Fehlermeldung beide
  möglichen Ursachen.
- **Bewusst nicht umgesetzt (YAGNI):** Retries/Backoff, Caching, mehrere Serien pro
  Aufruf, `endPeriod`. Wird eins davon gebraucht, wird diese Entscheidung ergänzt.
- **Offener Punkt für die Datenaufbereitung:** Tägliche FM-Reihen (z. B. Leitzins)
  werden kalendertäglich geführt, also auch an Wochenenden. ETF-Kurse gibt es nur
  an Handelstagen. Welcher Kalender beim Zusammenführen gilt, wird in einem eigenen
  Issue entschieden.