# Zinssensitivität der grünen Bundesanleihe 2030

Erstellt am 17.12.2026. Stichtag 30.11.2026. Erklärungsanalyse, keine Prognose (ADR-0001, ADR-0010 E3).

## Datengrundlage

- Grüne Bundesanleihe 2030: Deutsche Bundesbank, Kurse und Renditen börsennotierter Bundeswertpapiere, DE0001030708, Datenstand 30.11.2026
- Zins: EZB-Statistiken, Zinsstrukturkurve AAA-Staatsanleihen Euroraum, Spot-Rate 5 Jahre (YC), Datenstand 17.12.2026
- 74 gemeinsame Monate, Oktober 2020 bis November 2026. Beginn begrenzt durch Grüne Bundesanleihe 2030, Zins, Ende durch Grüne Bundesanleihe 2030, Zins. Lücken: keine.
- Fälligkeit der Anleihe: 15.08.2030, Kupon 0 %. Monatsendwerte nach ADR-0006, Zuordnung nach Monat ohne Verzögerung (ADR-0008, E1).

## Modell

Kleinste Quadrate mit Konstante: r_m = a + b · Δy_m + e_m. r_m ist die Log-Rendite der Anleihe im Monat m, Δy_m die Änderung der EZB-Rate in Prozentpunkten. b ist also die Log-Rendite je Prozentpunkt Zinsänderung; −0,07 heißt: steigt die Rate um einen Prozentpunkt, fällt der Kurs um rund 7 %.

## Ergebnis

| Größe | Wert | Erläuterung |
|---|---:|---|
| Steigung b | -0,0662 | Log-Rendite je Prozentpunkt Zinsänderung |
| Standardfehler von b, HC1 (Hauptausweis) | 0,0030 | heteroskedastie-robust |
| Standardfehler von b, klassisch (Vergleich) | 0,0027 | eine Residuenvarianz unterstellt |
| Konstante a | 0,110 % | Monatsrendite ohne Zinsänderung |
| Standardfehler von a, HC1 | 0,065 % |  |
| R² | 0,90 | erklärter Anteil der Streuung der Monatsrenditen |
| Monate | 74 | Oktober 2020 bis November 2026 |
| Autokorrelation der Residuen | -0,16 | erster Ordnung, nur benachbarte Monate |

HC1 ist der Hauptausweis, weil die Duration im Zeitraum sinkt und die Residuen deshalb nicht dieselbe Varianz haben müssen; der klassische Standardfehler zeigt, wie stark die Wahl wirkt. Quelle: Deutsche Bundesbank, EZB-Statistiken, eigene Berechnungen. Stichtag 30.11.2026.

## Vergleich mit der Duration

| Größe | Wert | Erläuterung |
|---|---:|---|
| Mittlere Restlaufzeit D | 6,83 Jahre | zu Beginn jedes Renditemonats |
| Vergleichswert −D/100 | -0,0683 | Steigung bei Parallelverschiebung |
| 95-%-Intervall von b | -0,0721 bis -0,0604 | HC1, Normalapproximation |
| Implizite Duration −100·b | 6,62 Jahre | direkt mit D vergleichbar |
| Verhältnis b / (−D/100) | 0,97 | 1 = Steigung wie bei Parallelverschiebung |
| −D/100 im 95-%-Intervall von b | ja |  |

Die EZB-Zinsstrukturkurven sind stetig verzinst. Für eine Nullkuponanleihe mit Restlaufzeit T gilt dann ln P = −T · y, also Δln P ≈ −T · Δy. Bewegt sich die Rendite der Anleihe genauso wie die Fünfjahresrate, ist b ≈ −D/100. Restlaufzeit am Monatsende des Vormonats, Tage / 365,25.

## Streudiagramm

![Monatsrendite der grünen Bundesanleihe 2030 über der Zinsänderung](zinssensitivitaet_streuung.png)

Ein Punkt je Monat, eingefärbt nach Restlaufzeit (dunkel: lang). Beide Geraden haben die Konstante a; sie unterscheiden sich nur in der Steigung.

## Grenzen

- **Laufzeit des Faktors:** Der Faktor ist die Zinsänderung bei fünf Jahren Laufzeit, die Restlaufzeit der Anleihe sinkt im Zeitraum von rund zehn auf rund vier Jahre. Der Vergleich mit −D/100 unterstellt, dass sich die Rendite der Anleihe genauso bewegt wie die Fünfjahresrate (Parallelverschiebung). Diese Annahme ist nicht geprüft.
- **Anderer Anleihekorb:** Die EZB-Kurve beruht auf AAA-Staatsanleihen des Euroraums, nicht nur auf Bundeswertpapieren, und wird später am Tag gemessen als der Bundesbank-Kurs (ADR-0010, E3).
- **Sinkende Duration:** Eine einzige Steigung ist ein Mittel über den Zeitraum. Die Zinssensitivität zu Beginn ist größer, am Ende kleiner als b.
- **Kleine Stichprobe, ein Faktor:** 74 Monate. Spread-, Liquiditäts- und Kurvenbewegungen außer der Fünfjahresrate stecken in den Residuen.
- **Standardfehler:** HC1 und das Intervall mit der Normalapproximation sind asymptotisch; bei dieser Stichprobe sind sie Näherungen. Autokorrelation der Residuen ist nicht korrigiert (kein Newey-West); ihr Wert steht in der Tabelle.
- **Erklärung, keine Prognose:** Zinsänderung und Rendite stammen aus demselben Monat (ADR-0008, E1). Das Ergebnis beschreibt einen historischen Zusammenhang und sagt keine Renditen voraus (ADR-0001).

## Deutung

Deutung zum Stichtag 30.11.2026: [deutung_zinssensitivitaet.md](deutung_zinssensitivitaet.md)
