# Baseline-Report

Erstellt am 02.12.2026. Daten: Deutsche Bundesbank. Anleihekurse aus den Monatsdateien „Kurse und Renditen börsennotierter Bundeswertpapiere“ (09/2020 bis 11/2026, Adressliste mit Prüfsummen); Spot-Rate 5 Jahre aus der Zinsstruktur börsennotierter Bundeswertpapiere (BBSIS), abgerufen am 02.12.2026. Alle Reihen enden am Stichtag 30.11.2026 (ADR-0010).

## Kennzahlen

| Reihe | Zeitraum | Von | Bis | Renditen | Volatilität p. a. | Max. Drawdown | Hochpunkt | Tiefpunkt | Erholt am |
|---|---|---|---|---:|---:|---:|---|---|---|
| Grüne Bundesanleihe 2030 | volle Historie | 2020-09-07 | 2026-11-30 | 1.588 | 5,89 % | -23,27 % | 2020-11-04 | 2023-03-02 | nicht erholt |
| Zwilling 2030 | volle Historie | 2020-09-01 | 2026-11-30 | 1.592 | 5,88 % | -23,25 % | 2020-11-04 | 2023-03-02 | nicht erholt |
| Bund 5 Jahre (konstruiert) | volle Historie | 1997-08-07 | 2026-11-30 | 7.441 | 3,71 % | -17,28 % | 2019-09-03 | 2023-03-08 | nicht erholt |
| Grüne Bundesanleihe 2030 | gemeinsamer Zeitraum | 2020-09-07 | 2026-11-30 | 1.588 | 5,89 % | -23,27 % | 2020-11-04 | 2023-03-02 | nicht erholt |
| Zwilling 2030 | gemeinsamer Zeitraum | 2020-09-07 | 2026-11-30 | 1.588 | 5,88 % | -23,25 % | 2020-11-04 | 2023-03-02 | nicht erholt |
| Bund 5 Jahre (konstruiert) | gemeinsamer Zeitraum | 2020-09-07 | 2026-11-30 | 1.588 | 4,29 % | -16,12 % | 2020-10-29 | 2023-03-08 | nicht erholt |

Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

![Baseline-Kennzahlen](baseline_kennzahlen.png)

## Lesehinweise

- **Volatilität p. a.:** Standardabweichung der täglichen Log-Renditen (Stichprobe), mal Wurzel aus 252.
- **Max. Drawdown:** größter Verlust vom bisherigen Höchststand bis zum Tiefpunkt, berechnet auf den Werten.
- **Volle Historie:** jede Reihe ab ihrem ersten Wert. Die Zeiträume sind verschieden, die Zahlen deshalb nicht direkt vergleichbar.
- **Gemeinsamer Zeitraum:** 07.09.2020 bis 30.11.2026, für alle Reihen gleich.
- **Grüne Bundesanleihe 2030 und Zwilling 2030:** Börsenkurs der Anleihe in EUR (DE0001030708 und DE0001102507). Beide haben 0 % Kupon, die Rendite aus dem Kurs ist also der ganze Ertrag (ADR-0010, E1). Die Restlaufzeit sinkt von zehn auf unter vier Jahre, damit sinkt über die Zeit auch das Zinsrisiko; frühe und späte Jahre sind nicht direkt vergleichbar.
- **Bund 5 Jahre (konstruiert):** Nullkuponanleihe mit konstanter Restlaufzeit von 5 Jahren, berechnet aus der Spot-Rate der Bundesbank (jährliche Verzinsung, ADR-0010, E2). Kein handelbares Papier; der Wertindex startet bei 100 und dient nur der Berechnung des Drawdowns.
- **Rundung:** Die Bundesbank veröffentlicht die Spot-Rate mit zwei Nachkommastellen. An 943 von 7.441 Tagen (12,67 %) ändert sie sich nicht; die Tagesrenditen der Bund-Referenz liegen auf einem Raster von rund 0,05 %.

## Datenprüfung

- Grüne Bundesanleihe 2030: 0 Fehler, 0 Warnungen, 24 Hinweise
- Zwilling 2030: 0 Fehler, 0 Warnungen, 24 Hinweise
- Bund 5 Jahre (Spot-Rate): 0 Fehler, 0 Warnungen, 247 Hinweise
- Anleihepaar: keine fehlenden Handelstage nach der ersten Notierung

Einzelheiten in `validierung.txt`. Die Prüfung meldet nur, sie ändert keine Daten (Issue #9).
