# Backtest-Report: Value at Risk und Expected Shortfall

Erstellt am 04.12.2026. Daten: Deutsche Bundesbank. Tägliche Log-Renditen der Anleihen aus den Monatsdateien „Kurse und Renditen börsennotierter Bundeswertpapiere“ (DE0001030708 und DE0001102507) und der konstruierten Nullkuponanleihe aus der Spot-Rate 5 Jahre (BBSIS, abgerufen am 02.12.2026), erzeugt mit `scripts/analysis/build_dataset.py`. Alle Reihen enden am Stichtag 30.11.2026 (ADR-0010).

## Zeiträume

| Reihe | Zeitraum | Von | Bis | Backtest-Tage |
|---|---|---|---|---:|
| Bund 5 Jahre (konstruiert) | volle Historie | 11.08.1998 | 30.11.2026 | 7.191 |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | 02.09.2021 | 30.11.2026 | 1.338 |
| Grüne Bundesanleihe 2030 | volle Historie | 02.09.2021 | 30.11.2026 | 1.338 |
| Zwilling 2030 | volle Historie | 27.08.2021 | 30.11.2026 | 1.342 |

Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

## VaR-Backtest

| Reihe | Zeitraum | Methode | Niveau | Erwartet | Beobachtet | Quote | Kupiec | Unabhängigkeit | Cond. Coverage |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| Bund 5 Jahre (konstruiert) | volle Historie | Normalverteilung | 95 % | 359,6 | 344 | 4,78 % | 0,72 (p = 0,397) | **10,10 (p = 0,001)** | **10,82 (p = 0,004)** |
| Bund 5 Jahre (konstruiert) | volle Historie | Normalverteilung | 99 % | 71,9 | 140 | 1,95 % | **51,02 (p < 0,001)** | **12,24 (p < 0,001)** | **63,26 (p < 0,001)** |
| Bund 5 Jahre (konstruiert) | volle Historie | historische Simulation | 95 % | 359,6 | 390 | 5,42 % | 2,64 (p = 0,104) | **13,83 (p < 0,001)** | **16,47 (p < 0,001)** |
| Bund 5 Jahre (konstruiert) | volle Historie | historische Simulation | 99 % | 71,9 | 107 | 1,49 % | **15,04 (p < 0,001)** | **13,81 (p < 0,001)** | **28,85 (p < 0,001)** |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | Normalverteilung | 95 % | 66,9 | 83 | 6,20 % | 3,80 (p = 0,051) | 2,74 (p = 0,098) | **6,54 (p = 0,038)** |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | Normalverteilung | 99 % | 13,4 | 39 | 2,91 % | **32,70 (p < 0,001)** | **7,91 (p = 0,005)** | **40,61 (p < 0,001)** |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | historische Simulation | 95 % | 66,9 | 79 | 5,90 % | 2,18 (p = 0,140) | 3,68 (p = 0,055) | 5,87 (p = 0,053) |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | historische Simulation | 99 % | 13,4 | 24 | 1,79 % | **6,89 (p = 0,009)** | 3,22 (p = 0,073) | **10,11 (p = 0,006)** |
| Grüne Bundesanleihe 2030 | volle Historie | Normalverteilung | 95 % | 66,9 | 66 | 4,93 % | 0,01 (p = 0,910) | **7,92 (p = 0,005)** | **7,93 (p = 0,019)** |
| Grüne Bundesanleihe 2030 | volle Historie | Normalverteilung | 99 % | 13,4 | 30 | 2,24 % | **15,42 (p < 0,001)** | **8,40 (p = 0,004)** | **23,81 (p < 0,001)** |
| Grüne Bundesanleihe 2030 | volle Historie | historische Simulation | 95 % | 66,9 | 61 | 4,56 % | 0,56 (p = 0,453) | **10,10 (p = 0,001)** | **10,67 (p = 0,005)** |
| Grüne Bundesanleihe 2030 | volle Historie | historische Simulation | 99 % | 13,4 | 19 | 1,42 % | 2,11 (p = 0,146) | **4,88 (p = 0,027)** | **6,99 (p = 0,030)** |
| Zwilling 2030 | volle Historie | Normalverteilung | 95 % | 67,1 | 66 | 4,92 % | 0,02 (p = 0,890) | **5,67 (p = 0,017)** | 5,69 (p = 0,058) |
| Zwilling 2030 | volle Historie | Normalverteilung | 99 % | 13,4 | 30 | 2,24 % | **15,31 (p < 0,001)** | **8,42 (p = 0,004)** | **23,73 (p < 0,001)** |
| Zwilling 2030 | volle Historie | historische Simulation | 95 % | 67,1 | 61 | 4,55 % | 0,60 (p = 0,438) | **10,14 (p = 0,001)** | **10,74 (p = 0,005)** |
| Zwilling 2030 | volle Historie | historische Simulation | 99 % | 13,4 | 18 | 1,34 % | 1,43 (p = 0,232) | **5,30 (p = 0,021)** | **6,73 (p = 0,035)** |

Teststatistik (LR) mit p-Wert; **fett**: bei 5 % Signifikanz abgelehnt. Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

## Expected Shortfall an Überschreitungstagen

| Reihe | Zeitraum | Methode | Niveau | Überschreitungstage | Mittlerer Verlust | Mittlere ES-Prognose |
|---|---|---|---|---:|---:|---:|
| Bund 5 Jahre (konstruiert) | volle Historie | Normalverteilung | 95 % | 344 | 0,49 % | 0,42 % |
| Bund 5 Jahre (konstruiert) | volle Historie | Normalverteilung | 99 % | 140 | 0,60 % | 0,52 % |
| Bund 5 Jahre (konstruiert) | volle Historie | historische Simulation | 95 % | 390 | 0,47 % | 0,45 % |
| Bund 5 Jahre (konstruiert) | volle Historie | historische Simulation | 99 % | 107 | 0,66 % | 0,62 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | Normalverteilung | 95 % | 83 | 0,53 % | 0,43 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | Normalverteilung | 99 % | 39 | 0,64 % | 0,53 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | historische Simulation | 95 % | 79 | 0,56 % | 0,50 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | historische Simulation | 99 % | 24 | 0,79 % | 0,70 % |
| Grüne Bundesanleihe 2030 | volle Historie | Normalverteilung | 95 % | 66 | 0,80 % | 0,68 % |
| Grüne Bundesanleihe 2030 | volle Historie | Normalverteilung | 99 % | 30 | 0,96 % | 0,86 % |
| Grüne Bundesanleihe 2030 | volle Historie | historische Simulation | 95 % | 61 | 0,81 % | 0,74 % |
| Grüne Bundesanleihe 2030 | volle Historie | historische Simulation | 99 % | 19 | 1,12 % | 1,00 % |
| Zwilling 2030 | volle Historie | Normalverteilung | 95 % | 66 | 0,79 % | 0,67 % |
| Zwilling 2030 | volle Historie | Normalverteilung | 99 % | 30 | 0,96 % | 0,85 % |
| Zwilling 2030 | volle Historie | historische Simulation | 95 % | 61 | 0,82 % | 0,74 % |
| Zwilling 2030 | volle Historie | historische Simulation | 99 % | 18 | 1,14 % | 1,01 % |

Beschreibender Vergleich, kein statistischer Test (ADR-0009, E3). Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

## Basel-Ampel (nur Kontext)

| Reihe | Methode | Von | Bis | Überschreitungen | Zone |
|---|---|---|---|---:|---|
| Bund 5 Jahre (konstruiert) | Normalverteilung | 04.12.2025 | 30.11.2026 | 6 | gelb |
| Bund 5 Jahre (konstruiert) | historische Simulation | 04.12.2025 | 30.11.2026 | 4 | grün |
| Grüne Bundesanleihe 2030 | Normalverteilung | 04.12.2025 | 30.11.2026 | 3 | grün |
| Grüne Bundesanleihe 2030 | historische Simulation | 04.12.2025 | 30.11.2026 | 1 | grün |
| Zwilling 2030 | Normalverteilung | 04.12.2025 | 30.11.2026 | 3 | grün |
| Zwilling 2030 | historische Simulation | 04.12.2025 | 30.11.2026 | 1 | grün |

VaR 99 %, letzte 250 Backtest-Tage der vollen Historie; grün 0–4, gelb 5–9, rot ab 10. Die Ampel ersetzt keinen Test. Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

## Lesehinweise

- **Prognose:** Jede Prognose für Tag t nutzt nur die 250 Renditen bis t−1 (ADR-0008, ADR-0009 E7). VaR und ES gelten für einen Handelstag und sind positive Verlustbeträge (E5, E6).
- **Normalverteilung:** σ ist die Standardabweichung der 250 Renditen (Stichprobe); VaR = z·σ, ES = σ·φ(z)/(1−α), Mittelwert null (ADR-0009, Ergänzung vom 03.12.2026, G3).
- **Historische Simulation:** VaR ist der beobachtete Verlust an Position ⌈250·α⌉ der sortierten Verluste, ES das Mittel der Verluste ab dort. Bei 99 % ist das der drittgrößte Verlust, der ES das Mittel der drei größten.
- **Überschreitung:** Verlust −r_t größer als der VaR des Tages. Erwartet sind Tage · (1 − α).
- **Tests:** Kupiec prüft die Quote, Christoffersen die Unabhängigkeit der Überschreitungen und beides zusammen (Conditional Coverage). „Nicht berechenbar“ heißt: Auf keinen Überschreitungstag folgt ein weiterer Tag.
- **Nicht signifikant ist kein Beleg:** Ein nicht abgelehnter Test heißt nur, dass die Daten der Annahme nicht widersprechen. Wie stark diese Aussage ist, hängt von der Zahl der Tage ab.
- **Rollen der Reihen:** Bund 5 Jahre (konstruiert) ist die Reihe der Modellvalidierung: lange Historie, hohe Teststärke. Grüne Bundesanleihe 2030 und Zwilling 2030 sind die Anwendung derselben Modelle (ADR-0010, Ergänzung vom 03.12.2026).
- **Zeitraum Anleihepaar:** Bund 5 Jahre (konstruiert), ausgewertet vom ersten bis zum letzten Backtest-Tag der Reihe Grüne Bundesanleihe 2030; das Schätzfenster liegt davor (ADR-0009, Ergänzung vom 01.12.2026).
- **Teststärke beim Anleihepaar:** Bei 99 % erwartet man für Grüne Bundesanleihe 2030 und Zwilling 2030 nur gut ein Dutzend Überschreitungen (Spalte „Erwartet“). Liegt die wahre Quote bei 1,5 % statt 1 %, erkennt der Kupiec-Test das nur mit einer Wahrscheinlichkeit von 0,36 (ADR-0010, Ergänzung vom 02.12.2026). Ein nicht abgelehnter Test bei 99 % ist hier kein Beleg guter Kalibrierung.
- **Sinkende Restlaufzeit:** Grüne Bundesanleihe 2030 und Zwilling 2030 werden über den Zeitraum kürzer und damit weniger zinsempfindlich. Das 250-Tage-Fenster reagiert darauf nur verzögert.
- **Bund 5 Jahre (konstruiert):** Nullkuponanleihe mit konstanter Restlaufzeit aus der Spot-Rate; kein handelbares Papier. Die Spot-Rate hat zwei Nachkommastellen, die Tagesrenditen liegen deshalb auf einem groben Raster.
