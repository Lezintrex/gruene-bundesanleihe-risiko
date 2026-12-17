# Grüne Prämie: Renditedifferenz grüner Bundeswertpapiere zu ihren Zwillingen

Erstellt am 17.12.2026. Daten: Deutsche Bundesbank, Monatsdateien „Kurse und Renditen börsennotierter Bundeswertpapiere“, Spalte „Rendite“. Zuordnung der Zwillinge: `quellen/gruene_zwillinge.toml`, geprüft an Kupon und Fälligkeit in den Monatsdateien. Stichtag 30.11.2026 (ADR-0010).

Prämie = Rendite des grünen Papiers − Rendite des konventionellen Zwillings, in Basispunkten, an den Tagen, an denen beide notiert sind. **Negativ: grüne Prämie**, das grüne Papier rentiert niedriger. Die Auswertung ist beschreibend (ADR-0010, Ergänzung vom 03.12.2026, R2).

## Kennzahlen je Paar

| Paar | Kupon | Fälligkeit | Von | Bis | Tage | Mittelwert (bp) | Median (bp) | Minimum (bp) | Maximum (bp) | Std.-Abw. (bp) | Anteil negativ | Mittlere Restlaufzeit (Jahre) |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bobl/g 2025 | 0,00 % | 10.10.2025 | 04.11.2020 | 10.10.2024 | 1.006 | -5,84 | -5,63 | -19,73 | +2,95 | 3,28 | 99,9 % | 3,0 |
| Bobl/g 2027 | 1,30 % | 15.10.2027 | 05.09.2022 | 15.10.2026 | 1.048 | -2,38 | -1,39 | -9,07 | 0,00 | 2,24 | 99,9 % | 3,1 |
| Bobl/g 2029 | 2,10 % | 12.04.2029 | 30.04.2024 | 30.11.2026 | 658 | -0,74 | -0,70 | -2,26 | 0,00 | 0,33 | 99,8 % | 3,7 |
| Bund/g 2030 | 0,00 % | 15.08.2030 | 07.09.2020 | 30.11.2026 | 1.589 | -2,14 | -1,62 | -7,30 | +0,44 | 1,84 | 99,5 % | 6,8 |
| Bund/g 2031 | 0,00 % | 15.08.2031 | 08.09.2021 | 30.11.2026 | 1.334 | -1,17 | -0,88 | -4,55 | +0,19 | 0,87 | 99,6 % | 7,3 |
| Bund/g 2033 | 2,30 % | 15.02.2033 | 28.04.2023 | 30.11.2026 | 914 | -0,64 | -0,61 | -1,52 | +1,28 | 0,29 | 99,7 % | 8,0 |
| Bund/g 2035 | 2,50 % | 15.02.2035 | 08.04.2025 | 30.11.2026 | 419 | -0,62 | -0,49 | -1,92 | +0,94 | 0,41 | 99,5 % | 9,0 |
| Bund/g 2041 | 2,60 % | 15.05.2041 | 06.03.2026 | 30.11.2026 | 189 | -1,04 | -1,11 | -1,39 | -0,18 | 0,27 | 100,0 % | 14,8 |
| Bund/g 2050 | 0,00 % | 15.08.2050 | 14.05.2021 | 30.11.2026 | 1.416 | -1,85 | -1,54 | -4,89 | -0,13 | 1,00 | 100,0 % | 26,5 |
| Bund/g 2053 | 1,80 % | 15.08.2053 | 16.06.2023 | 30.11.2026 | 880 | -0,98 | -0,93 | -2,19 | -0,34 | 0,26 | 100,0 % | 28,4 |

Über die Tage mit mindestens einem Jahr Restlaufzeit; Tage danach sind gezählt, aber nicht enthalten (Grenze vorab festgelegt). Standardabweichung mit n − 1. Anteil negativ: Anteil der Tage mit grüner Prämie. Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

## Nicht enthaltene Tage

| Paar | Grünes Papier | Zwilling | Restlaufzeit unter einem Jahr | Nur Zwilling notiert | Nur grünes Papier notiert | Lücken grün | Lücken Zwilling |
|---|---|---|---:|---:|---:|---:|---:|
| Bobl/g 2025 | DE0001030716 | DE0001141828 | 250 | 46 | 0 | 0 | 0 |
| Bobl/g 2027 | DE0001030740 | DE0001141869 | 32 | 49 | 0 | 0 | 0 |
| Bobl/g 2029 | DE000BU35025 | DE000BU25026 | 0 | 73 | 0 | 0 | 0 |
| Bund/g 2030 | DE0001030708 | DE0001102507 | 0 | 4 | 0 | 0 | 0 |
| Bund/g 2031 | DE0001030732 | DE0001102564 | 0 | 60 | 0 | 0 | 0 |
| Bund/g 2033 | DE000BU3Z005 | DE000BU2Z007 | 0 | 75 | 0 | 0 | 0 |
| Bund/g 2035 | DE000BU3Z047 | DE000BU2Z049 | 0 | 64 | 0 | 0 | 0 |
| Bund/g 2041 | DE000BU3F007 | DE000BU2F009 | 0 | 483 | 0 | 0 | 0 |
| Bund/g 2050 | DE0001030724 | DE0001102481 | 0 | 177 | 0 | 0 | 0 |
| Bund/g 2053 | DE0001030757 | DE0001102614 | 0 | 171 | 0 | 0 | 0 |

„Nur Zwilling notiert“ sind vor allem die Tage vor der ersten Notierung des grünen Papiers: Die Zwillinge wurden meist früher begeben. Lücken zählen nur zwischen erster und letzter Notierung eines Papiers; ein fälliges Papier endet mit seiner letzten Notierung vor der Fälligkeit. Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026.

## Zeitverlauf

![Grüne Prämie je Paar: Rendite grün minus Zwilling](gruene_praemie_zeitverlauf.png)

Blau: Tage in den Kennzahlen. Grau: Tage mit weniger als einem Jahr Restlaufzeit. Die Achse umfasst den Bereich der blauen Werte; graue Werte außerhalb sind abgeschnitten, weil die Differenz kurz vor der Fälligkeit um ein Vielfaches ausschlagen kann.

## Prämie über der Restlaufzeit

![Mittlere grüne Prämie je Paar über der mittleren Restlaufzeit](gruene_praemie_restlaufzeit.png)

Ein Punkt je Paar, beschriftet mit dem Fälligkeitsjahr. Die Paare unterscheiden sich nicht nur in der Restlaufzeit, sondern auch im Zeitraum, im Kupon und im Volumen; der Plot zeigt keinen reinen Laufzeiteffekt.

## Rundung

Die Zellen der Spalte „Rendite“ sind in den Monatsdateien mit zwei Nachkommastellen formatiert; angezeigt wird also ein Raster von einem Basispunkt. Gespeichert sind mehr Stellen: seit Juli 2026 meist sechs, im älteren Aufbau teils sechs, teils die volle Gleitkommagenauigkeit (Prüfung aller 75 Monatsdateien vom 15.12.2026, Issue #104). Der Report rechnet mit den gespeicherten Werten. Wer die angezeigten Werte oder die PDF-Fassung nutzt, bekommt Differenzen auf einem Raster von einem Basispunkt, das bei einer Prämie von wenigen Basispunkten die Deutung bestimmt. Die Rendite selbst berechnet die Bundesbank aus dem Referenzkurs; dessen Rundung begrenzt die Genauigkeit vor allem bei kurzer Restlaufzeit.

## Grenzen

- **Liquidität und Volumen:** Grünes Papier und Zwilling unterscheiden sich im Emissionsvolumen und in der Handelsaktivität (beim Paar 2030 laut Monatsdatei November 2026: 11 gegen 33,5 Mrd. EUR). Ein Teil der Differenz kann ein Liquiditätsaufschlag sein.
- **Sicherer Hafen und Sicherheit:** Konventionelle Bundesanleihen werden auch als sicherer Hafen und als Sicherheit (Collateral) nachgefragt. Das senkt ihre Rendite und ist in der Differenz enthalten.
- **Rundung:** siehe Abschnitt „Rundung“. Kurz vor der Fälligkeit wirkt sie stärker; diese Tage sind deshalb ausgeschlossen.
- **Kurze Historie neuerer Paare:** Das kürzeste Paar (Bund/g 2041) hat 189 Tage. Mittelwerte neuerer Paare stammen aus einem kürzeren und anderen Marktumfeld als die der älteren.
- **Keine Aussage über Ursachen:** Die Auswertung ist beschreibend. Sie trennt die Differenz nicht in grüne Präferenz, Liquidität, sicheren Hafen und Nutzung als Sicherheit und behauptet keine Kausalität (ADR-0010, Ergänzung vom 03.12.2026).

## Deutung

Deutung zum Stichtag 30.11.2026: [deutung_gruene_praemie.md](deutung_gruene_praemie.md)
