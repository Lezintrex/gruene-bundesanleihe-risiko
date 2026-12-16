# Backtest-Report: Value at Risk und Expected Shortfall

Erstellt am 16.12.2026. Daten: Deutsche Bundesbank. Tägliche Log-Renditen der Anleihen aus den Monatsdateien „Kurse und Renditen börsennotierter Bundeswertpapiere“ (DE0001030708 und DE0001102507) und der konstruierten Nullkuponanleihe aus der Spot-Rate 5 Jahre (BBSIS, abgerufen am 16.12.2026), erzeugt mit `scripts/analysis/build_dataset.py`. Alle Reihen enden am Stichtag 30.11.2026 (ADR-0010).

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

## Modellvergleich (gemeinsame Prognosetage)

Verglichen werden Baseline, EWMA und GARCH(1,1) auf den Tagen, an denen alle drei eine Prognose haben (ab dem 501. Tag), für die Verlustfunktionen ebenso wie für den VaR-Backtest (ADR-0009, Ergänzung vom 15.12.2026). Die Zahlen der Baseline weichen deshalb von den Abschnitten oben ab, die ab dem 251. Tag rechnen.

| Reihe | Zeitraum | Von | Bis | Gemeinsame Tage |
|---|---|---|---|---:|
| Bund 5 Jahre (konstruiert) | volle Historie | 09.08.1999 | 30.11.2026 | 6.941 |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | 24.08.2022 | 30.11.2026 | 1.088 |
| Grüne Bundesanleihe 2030 | volle Historie | 24.08.2022 | 30.11.2026 | 1.088 |
| Zwilling 2030 | volle Historie | 18.08.2022 | 30.11.2026 | 1.092 |

Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

### Verlustfunktionen

| Reihe | Zeitraum | Modell | QLIKE | Verbesserung QLIKE | MSE (%⁴) | Verbesserung MSE (%⁴) |
|---|---|---|---:|---:|---:|---:|
| Bund 5 Jahre (konstruiert) | volle Historie | Baseline | -11,2903 | 0,0000 | 0,0170 | 0,0000 |
| Bund 5 Jahre (konstruiert) | volle Historie | EWMA | -11,3831 | +0,0928 | 0,0162 | +0,0007 |
| Bund 5 Jahre (konstruiert) | volle Historie | GARCH | -11,3873 | +0,0969 | 0,0162 | +0,0008 |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | Baseline | -10,8462 | 0,0000 | 0,0472 | 0,0000 |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | EWMA | -10,9168 | +0,0706 | 0,0457 | +0,0016 |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | GARCH | -10,9279 | +0,0818 | 0,0452 | +0,0020 |
| Grüne Bundesanleihe 2030 | volle Historie | Baseline | -10,6227 | 0,0000 | 0,1509 | 0,0000 |
| Grüne Bundesanleihe 2030 | volle Historie | EWMA | -10,7195 | +0,0969 | 0,1444 | +0,0064 |
| Grüne Bundesanleihe 2030 | volle Historie | GARCH | -10,7068 | +0,0841 | 0,1451 | +0,0058 |
| Zwilling 2030 | volle Historie | Baseline | -10,6226 | 0,0000 | 0,1506 | 0,0000 |
| Zwilling 2030 | volle Historie | EWMA | -10,7179 | +0,0952 | 0,1443 | +0,0063 |
| Zwilling 2030 | volle Historie | GARCH | -10,7067 | +0,0840 | 0,1448 | +0,0058 |

Mittelwerte über die gemeinsamen Tage. Verbesserung = Verlust der Baseline − Verlust des Modells; **positiv: Modell besser**. QLIKE ist das Hauptkriterium (ADR-0009, E4); MSE in Prozent⁴ (×10⁸). Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

### VaR-Backtest je Modell (Normalverteilung)

| Reihe | Zeitraum | Modell | Niveau | Erwartet | Beobachtet | Quote | Kupiec | Unabhängigkeit | Cond. Coverage |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| Bund 5 Jahre (konstruiert) | volle Historie | Baseline | 95 % | 347,1 | 323 | 4,65 % | 1,79 (p = 0,180) | **13,04 (p < 0,001)** | **14,83 (p < 0,001)** |
| Bund 5 Jahre (konstruiert) | volle Historie | Baseline | 99 % | 69,4 | 131 | 1,89 % | **43,79 (p < 0,001)** | **13,80 (p < 0,001)** | **57,59 (p < 0,001)** |
| Bund 5 Jahre (konstruiert) | volle Historie | EWMA | 95 % | 347,1 | 359 | 5,17 % | 0,43 (p = 0,513) | 0,34 (p = 0,560) | 0,77 (p = 0,681) |
| Bund 5 Jahre (konstruiert) | volle Historie | EWMA | 99 % | 69,4 | 117 | 1,69 % | **27,33 (p < 0,001)** | 1,67 (p = 0,196) | **29,01 (p < 0,001)** |
| Bund 5 Jahre (konstruiert) | volle Historie | GARCH | 95 % | 347,1 | 269 | 3,88 % | **19,96 (p < 0,001)** | 0,25 (p = 0,620) | **20,21 (p < 0,001)** |
| Bund 5 Jahre (konstruiert) | volle Historie | GARCH | 99 % | 69,4 | 85 | 1,22 % | 3,30 (p = 0,069) | 2,11 (p = 0,147) | 5,41 (p = 0,067) |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | Baseline | 95 % | 54,4 | 36 | 3,31 % | **7,40 (p = 0,007)** | 0,49 (p = 0,483) | **7,89 (p = 0,019)** |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | Baseline | 99 % | 10,9 | 14 | 1,29 % | 0,83 (p = 0,363) | 1,89 (p = 0,170) | 2,72 (p = 0,257) |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | EWMA | 95 % | 54,4 | 44 | 4,04 % | 2,23 (p = 0,135) | 0,44 (p = 0,509) | 2,67 (p = 0,263) |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | EWMA | 99 % | 10,9 | 16 | 1,47 % | 2,13 (p = 0,145) | 1,44 (p = 0,230) | 3,56 (p = 0,168) |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | GARCH | 95 % | 54,4 | 46 | 4,23 % | 1,44 (p = 0,231) | 0,60 (p = 0,438) | 2,04 (p = 0,361) |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | GARCH | 99 % | 10,9 | 15 | 1,38 % | 1,41 (p = 0,235) | 0,42 (p = 0,517) | 1,83 (p = 0,401) |
| Grüne Bundesanleihe 2030 | volle Historie | Baseline | 95 % | 54,4 | 30 | 2,76 % | **13,66 (p < 0,001)** | 3,72 (p = 0,054) | **17,38 (p < 0,001)** |
| Grüne Bundesanleihe 2030 | volle Historie | Baseline | 99 % | 10,9 | 10 | 0,92 % | 0,07 (p = 0,786) | 3,13 (p = 0,077) | 3,20 (p = 0,202) |
| Grüne Bundesanleihe 2030 | volle Historie | EWMA | 95 % | 54,4 | 47 | 4,32 % | 1,11 (p = 0,292) | 0,44 (p = 0,505) | 1,55 (p = 0,460) |
| Grüne Bundesanleihe 2030 | volle Historie | EWMA | 99 % | 10,9 | 18 | 1,65 % | **3,93 (p = 0,047)** | 1,07 (p = 0,300) | 5,01 (p = 0,082) |
| Grüne Bundesanleihe 2030 | volle Historie | GARCH | 95 % | 54,4 | 31 | 2,85 % | **12,46 (p < 0,001)** | 1,12 (p = 0,290) | **13,58 (p = 0,001)** |
| Grüne Bundesanleihe 2030 | volle Historie | GARCH | 99 % | 10,9 | 12 | 1,10 % | 0,11 (p = 0,737) | 2,44 (p = 0,118) | 2,55 (p = 0,279) |
| Zwilling 2030 | volle Historie | Baseline | 95 % | 54,6 | 30 | 2,75 % | **13,85 (p < 0,001)** | 1,29 (p = 0,256) | **15,14 (p < 0,001)** |
| Zwilling 2030 | volle Historie | Baseline | 99 % | 10,9 | 10 | 0,92 % | 0,08 (p = 0,777) | 3,14 (p = 0,077) | 3,22 (p = 0,200) |
| Zwilling 2030 | volle Historie | EWMA | 95 % | 54,6 | 49 | 4,49 % | 0,63 (p = 0,429) | 0,29 (p = 0,591) | 0,91 (p = 0,633) |
| Zwilling 2030 | volle Historie | EWMA | 99 % | 10,9 | 16 | 1,47 % | 2,09 (p = 0,148) | 1,44 (p = 0,229) | 3,53 (p = 0,171) |
| Zwilling 2030 | volle Historie | GARCH | 95 % | 54,6 | 30 | 2,75 % | **13,85 (p < 0,001)** | 1,29 (p = 0,256) | **15,14 (p < 0,001)** |
| Zwilling 2030 | volle Historie | GARCH | 99 % | 10,9 | 12 | 1,10 % | 0,10 (p = 0,746) | 2,44 (p = 0,118) | 2,55 (p = 0,280) |

Normal-VaR mit dem σ des jeweiligen Modells und Mittelwert null. Teststatistik (LR) mit p-Wert; **fett**: abgelehnt. Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

### Expected Shortfall je Modell an Überschreitungstagen

| Reihe | Zeitraum | Modell | Niveau | Überschreitungstage | Mittlerer Verlust | Mittlere ES-Prognose |
|---|---|---|---|---:|---:|---:|
| Bund 5 Jahre (konstruiert) | volle Historie | Baseline | 95 % | 323 | 0,48 % | 0,42 % |
| Bund 5 Jahre (konstruiert) | volle Historie | Baseline | 99 % | 131 | 0,59 % | 0,51 % |
| Bund 5 Jahre (konstruiert) | volle Historie | EWMA | 95 % | 359 | 0,44 % | 0,40 % |
| Bund 5 Jahre (konstruiert) | volle Historie | EWMA | 99 % | 117 | 0,55 % | 0,48 % |
| Bund 5 Jahre (konstruiert) | volle Historie | GARCH | 95 % | 269 | 0,51 % | 0,46 % |
| Bund 5 Jahre (konstruiert) | volle Historie | GARCH | 99 % | 85 | 0,66 % | 0,58 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | Baseline | 95 % | 36 | 0,64 % | 0,52 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | Baseline | 99 % | 14 | 0,84 % | 0,66 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | EWMA | 95 % | 44 | 0,55 % | 0,47 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | EWMA | 99 % | 16 | 0,75 % | 0,60 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | GARCH | 95 % | 46 | 0,56 % | 0,49 % |
| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar | GARCH | 99 % | 15 | 0,76 % | 0,60 % |
| Grüne Bundesanleihe 2030 | volle Historie | Baseline | 95 % | 30 | 0,82 % | 0,71 % |
| Grüne Bundesanleihe 2030 | volle Historie | Baseline | 99 % | 10 | 1,15 % | 0,97 % |
| Grüne Bundesanleihe 2030 | volle Historie | EWMA | 95 % | 47 | 0,64 % | 0,57 % |
| Grüne Bundesanleihe 2030 | volle Historie | EWMA | 99 % | 18 | 0,78 % | 0,67 % |
| Grüne Bundesanleihe 2030 | volle Historie | GARCH | 95 % | 31 | 0,75 % | 0,65 % |
| Grüne Bundesanleihe 2030 | volle Historie | GARCH | 99 % | 12 | 0,93 % | 0,81 % |
| Zwilling 2030 | volle Historie | Baseline | 95 % | 30 | 0,81 % | 0,69 % |
| Zwilling 2030 | volle Historie | Baseline | 99 % | 10 | 1,15 % | 0,97 % |
| Zwilling 2030 | volle Historie | EWMA | 95 % | 49 | 0,64 % | 0,57 % |
| Zwilling 2030 | volle Historie | EWMA | 99 % | 16 | 0,82 % | 0,68 % |
| Zwilling 2030 | volle Historie | GARCH | 95 % | 30 | 0,76 % | 0,64 % |
| Zwilling 2030 | volle Historie | GARCH | 99 % | 12 | 0,90 % | 0,76 % |

Beschreibender Vergleich, kein statistischer Test (ADR-0009, E3). Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

### GARCH-Schätzungen

| Reihe | Erste Prognose | Schätzungen | Nicht konvergiert | Randlösungen (verwendet) | α + β | Tage ohne Prognose |
|---|---|---:|---:|---:|---|---:|
| Bund 5 Jahre (konstruiert) | 09.08.1999 | 328 | 0 | 0 (0) | 0,969 bis 0,999 | 0 |
| Grüne Bundesanleihe 2030 | 24.08.2022 | 52 | 1 | 15 (14) | 0,994 bis 1,000 | 0 |
| Zwilling 2030 | 18.08.2022 | 52 | 0 | 16 (16) | 0,995 bis 1,000 | 0 |

Randlösung: α < 0,001 oder α + β > 0,999; sie wird verwendet und gezählt. Nicht konvergierte Schätzungen werden nicht verwendet; α + β über die verwendeten Schätzungen (ADR-0009, Ergänzung vom 03.12.2026, G4). Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

### Prognosen gegen den Betrag der Tagesrendite

![Bund 5 Jahre (konstruiert): prognostizierte Tagesvolatilität und Betrag der Tagesrendite (Zeitraum Anleihepaar)](modellvergleich_bund_5j.png)

![Grüne Bundesanleihe 2030: prognostizierte Tagesvolatilität und Betrag der Tagesrendite](modellvergleich_gruen_2030.png)

![Zwilling 2030: prognostizierte Tagesvolatilität und Betrag der Tagesrendite](modellvergleich_zwilling_2030.png)

Linien: prognostizierte Tagesvolatilität √h_t je Modell. Graue Punkte: Betrag der Tagesrendite |r_t|, die Wurzel des Proxys r_t². Ein einzelner Punkt ist keine Messung der Volatilität (ADR-0009, E4).

### Hinweise

- **Mittelwertannahme:** Die Baseline zieht den Fenstermittelwert ab, EWMA und GARCH rechnen mit Mittelwert null. Der Unterschied ist klein und in ADR-0009 unter „Betrachtete Alternativen“ begründet (Ergänzung vom 15.12.2026).
- **Verlustfunktionen:** QLIKE und MSE bewerten die Varianzprognose gegen die quadrierte Tagesrendite, einen verrauschten Proxy. Aussagekräftig ist der Vergleich zwischen den Modellen, nicht der einzelne Wert.
- **Teststärke:** Auf den gemeinsamen Tagen erkennt der Kupiec-Test bei 99 % eine um die Hälfte zu hohe Überschreitungsrate beim Anleihepaar nur mit einer Wahrscheinlichkeit von 0,37 beziehungsweise 0,38, bei der Bund-Referenz über die volle Historie mit 0,96 (ADR-0009, Ergänzung vom 03.12.2026).

### Deutung

Deutung zum Stichtag 30.11.2026: [deutung_modellvergleich.md](deutung_modellvergleich.md)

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
