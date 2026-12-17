# Deutung der Zinssensitivität

Stichtag: 30.11.2026

## Befunde

Die Regression umfasst 74 Monatsbeobachtungen von Oktober 2020 bis November 2026 ohne Lücken. Die geschätzte Steigung beträgt −0,0662; das 95-%-Konfidenzintervall auf Basis von HC1 reicht von −0,0721 bis −0,0604. Die daraus abgeleitete implizite Duration beträgt 6,62 Jahre und liegt damit rund 3 % unter der mittleren Restlaufzeit von 6,83 Jahren. Das Bestimmtheitsmaß beträgt R² = 0,90.

Die folgenden Abschnitte ordnen diese Ergebnisse ein. Weitere Kennzahlen und die vollständigen Regressionsergebnisse stehen im Zinssensitivitätsreport.

## Interpretation der Steigung

Die Steigung von −0,0662 bedeutet: Steigt die Fünfjahresrate um einen Prozentpunkt, liegt die monatliche Log-Rendite im Mittel um rund 0,066 niedriger. Das entspricht einem Kursrückgang von rund 6,4 % (e⁻⁰·⁰⁶⁶² − 1).

Die Steigung beschreibt einen durchschnittlichen Zusammenhang über den gesamten Untersuchungszeitraum. Sie ist keine Prognose für die Kursreaktion an einem einzelnen Tag oder in einem bestimmten Monat.

## Einordnung anhand der Duration

Die implizite Duration von 6,62 Jahren liegt nahe an der mittleren Restlaufzeit von 6,83 Jahren. Auch der theoretische Vergleichswert −D/100 liegt innerhalb beider Konfidenzintervalle. Die empirische Zinssensitivität ist damit mit der Näherung einer parallelen Zinsverschiebung vereinbar.

Das belegt allerdings nicht, dass sich die gesamte Zinskurve tatsächlich parallel verschoben hat. Die Regression verwendet ausschließlich die Fünfjahresrate als erklärenden Faktor. Die Anleihe hatte im Untersuchungszeitraum eine Restlaufzeit zwischen ungefähr zehn und vier Jahren. Abweichungen zwischen ihrer tatsächlichen Zinssensitivität und der Sensitivität gegenüber der Fünfjahresrate können sich über den Zeitraum teilweise ausgleichen.

Die Nähe zwischen impliziter Duration und mittlerer Restlaufzeit ist deshalb ein plausibles Ergebnis, aber kein Nachweis dafür, dass die Fünfjahresrate alle relevanten Kurvenbewegungen erfasst.

## Erklärungsgehalt und Konstante

Mit R² = 0,90 erklärt die Veränderung der Fünfjahresrate einen großen Teil der beobachteten Variation der monatlichen Anleiherenditen innerhalb der Stichprobe. Der Zinsfaktor ist damit für die Beschreibung der historischen Renditebewegungen zentral.

Die übrigen 10 % der Variation werden durch das Modell nicht erklärt. Dazu können unter anderem Veränderungen von Spreads, Liquidität und der Form der Zinskurve beitragen. Aus dem Bestimmtheitsmaß allein lässt sich jedoch nicht bestimmen, welchen Anteil diese einzelnen Faktoren haben.

Die Konstante von 0,110 % je Monat entspricht rechnerisch ungefähr 1,3 % pro Jahr. Ihr HC1-Standardfehler beträgt 0,065 %. Der t-Wert liegt bei ungefähr 1,7; die Konstante unterscheidet sich damit auf dem 5-%-Niveau nicht statistisch signifikant von null. Sie sollte daher nicht als belastbarer eigenständiger Renditebeitrag interpretiert werden.

## Robustheit gegenüber der Wahl der Standardfehler

Der HC1-Standardfehler liegt rund 11 % über dem klassischen Standardfehler. Die Verwendung von HC1 verbreitert das Konfidenzintervall etwas, ändert aber die inhaltliche Aussage nicht: Der theoretische Vergleichswert −D/100 liegt sowohl im HC1- als auch im klassischen Intervall.

Die Residuen weisen mit −0,16 eine geringe negative Autokorrelation erster Ordnung auf. Der Wert liegt innerhalb des groben Orientierungsbereichs von ±0,23. Das spricht nicht für eine ausgeprägte Autokorrelation erster Ordnung. Es ist allerdings kein umfassender Nachweis dafür, dass sämtliche zeitlichen Abhängigkeiten der Residuen vernachlässigbar sind.

Auf Newey-West-Standardfehler wurde verzichtet. Neben der geringen beobachteten Autokorrelation hätte ihre Verwendung die zusätzliche Festlegung einer Lag-Länge erfordert. Die Wahl von HC1 und die ergänzende Darstellung klassischer Standardfehler halten den Vergleich nachvollziehbar.

## Hinweise aus dem Plot

Im Streudiagramm liegen mehrere dunkle Punkte, die für frühe Monate mit längerer Restlaufzeit stehen, bei Zinsanstiegen von etwa 0,1 bis 0,2 Prozentpunkten deutlich unterhalb der geschätzten Regressionsgeraden. Helle Punkte aus späteren Monaten mit kürzerer Restlaufzeit liegen bei größeren Zinsanstiegen teilweise darüber. Ein Beispiel ist ein heller Punkt bei rund +0,46 Prozentpunkten Zinsänderung.

Dieses Muster ist mit einer im Zeitverlauf sinkenden Duration vereinbar: Bei kürzerer Restlaufzeit fällt die Kursreaktion auf eine gegebene Zinsänderung tendenziell geringer aus. Der Plot liefert dafür aber nur einen visuellen Hinweis. Der Zusammenhang wurde in dieser Analyse nicht gesondert statistisch getestet. Außerdem können Zinsbewegungen außerhalb des Fünfjahresbereichs und Veränderungen der Kurvenform die Abweichungen von der Regressionsgeraden erklären.

Eine Erweiterung wäre daher eine durationsgewichtete Regression, die die im Zeitverlauf veränderliche Restlaufzeit expliziter berücksichtigt. Diese Analyse ist für eine spätere Erweiterung nach v0.1 vorgesehen und gehört nicht zu den vorliegenden Ergebnissen.

## Einordnung im Projekt

Die Ergebnisse zeigen, dass die Anleiherendite im Untersuchungszeitraum stark mit der Veränderung der Fünfjahresrate zusammenhängt. Die geschätzte Zinssensitivität entspricht einer impliziten Duration von rund 6,6 Jahren.

Im Vergleich dazu beträgt die mittlere grüne Prämie des Anleihepaars 2030 rund −2,14 Basispunkte. Bei einer mittleren Restlaufzeit von 6,8 Jahren entspricht dieser Renditeabstand näherungsweise einem Kursvorteil der grünen Anleihe von rund 0,15 %. Das ist dieselbe Duration-Näherung, die auch dem Vergleich der Regressionssteigung mit −D/100 zugrunde liegt. Dem steht ein Kursrückgang von rund 6,4 % je Prozentpunkt Zinsanstieg gegenüber.

Die Gegenüberstellung verdeutlicht die unterschiedliche Größenordnung von allgemeinem Zinsrisiko und dem gemessenen Renditeabstand zwischen grüner Anleihe und konventionellem Zwilling. Sie dient der projektinternen Einordnung und ist keine unmittelbare Aussage der Regression über die wirtschaftliche Bedeutung der grünen Prämie.