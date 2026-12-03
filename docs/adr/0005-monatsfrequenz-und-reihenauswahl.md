# ADR-0005: Monatsfrequenz und reduzierte Reihenauswahl

- **Status:** teilweise ersetzt durch ADR-0010
- **Datum:** 2026-11-24
- **Bezug:** Issue #36
- **Ersetzt teilweise:** ADR-0002
- **Geändert:** 2026-11-27 (Issue #39), 2026-11-30 (Verweis auf ADR-0009), 2026-12-01 (Status, ADR-0010), 2026-12-03 (Issue #103, Duration ohne Zahl)
- **Hinweis:** Die Reihenauswahl (GRON als Zielreihe, Global Infrastructure als Erweiterung) ist durch ADR-0010 ersetzt. Die Monatsfrequenz der Zinsregression gilt weiter; Zielreihe der Regression ist nach ADR-0010 die grüne Bundesanleihe.

## Kontext

Die ursprüngliche Projektplanung in ADR-0001 und ADR-0002 sah einen Vergleich von vier ETFs in zwei Anlageklassen vor. Die Risikokennzahlen sollten auf Basis täglicher Daten berechnet werden. Für die primäre Vergleichsanalyse waren paarweise gemeinsame Untersuchungszeiträume vorgesehen.

Die Sichtung der verfügbaren Daten in ADR-0003 hat zu einer reduzierten Auswahl der Untersuchungsobjekte geführt. Als Zielreihe wurde der iShares € Green Bond UCITS ETF (GRON) mit einer Historie vom 25.03.2021 bis zum 12.11.2026 ausgewählt. Der iShares Global Infrastructure UCITS ETF steht mit einer deutlich längeren Historie seit dem 20.10.2006 als ergänzende Untersuchungsreihe zur Verfügung.

Der ursprünglich vorgesehene nachhaltige Infrastruktur-ETF wurde nicht aufgenommen, da für diesen keine reproduzierbare Zeitreihe verfügbar ist. Der konventionelle EUR-Anleihe-ETF wurde im Rahmen der Datensichtung nicht untersucht und aufgrund des begrenzten Projektumfangs nicht in die Auswahl aufgenommen.

Für die Faktoranalyse steht ein gemeinsamer monatlicher Zeitraum ab März 2021 zur Verfügung. Der November 2026 ist zum Stand der Datensichtung noch unvollständig. Der Untersuchungszeitraum beginnt daher mit dem Start der Zielreihe GRON und endet mit Oktober 2026.

Eine monatliche Frequenz für sämtliche Risikokennzahlen würde die verfügbare Stichprobe für das Backtesting zusätzlich reduzieren. Insbesondere für den 99-%-VaR wäre die statistische Aussagekraft bei einer monatlichen Stichprobe zu gering. Daher ist zwischen der Frequenz der Risikomessung und der Frequenz der Faktoranalyse zu unterscheiden.

## Entscheidung

Die tägliche Frequenz für die Risikokennzahlen aus ADR-0001 und ADR-0002 bleibt bestehen. Ersetzt werden die ursprüngliche Reihenauswahl von vier ETFs mit zwei Vergleichspaaren sowie die tägliche Frequenz der Faktoranalyse.

**1. Trennung der Datenfrequenzen**

Die Frequenz richtet sich nach dem jeweiligen Untersuchungszweck:

- **Tägliche Frequenz:** Berechnung von Volatilität, Value-at-Risk, Expected Shortfall und maximalem Drawdown sowie Durchführung der Volatilitätsprognosen und des Backtestings. Die Festlegungen aus ADR-0001, insbesondere das rollierende 250-Handelstage-Schätzfenster, bleiben bestehen.
- **Monatliche Frequenz:** Faktoranalyse zur Untersuchung des historischen Zusammenhangs zwischen Zinsänderungen und Renditen der Zielreihe. Die täglichen Daten werden hierfür auf Monatsendwerte aggregiert.

Für die Faktoranalyse werden gemeinsame Monatsbeobachtungen der Zielreihe GRON und des Zinsfaktors ab März 2021 bis Oktober 2026 verwendet. Daraus ergeben sich 67 Renditebeobachtungen. Die Stichprobe reicht für eine einfache Regression mit einem Zinsfaktor, ist jedoch für umfangreichere Modelle und eine belastbare statistische Untersuchung mehrerer Einflussfaktoren begrenzt.

**2. Reduzierung der Untersuchungsobjekte**

Die ursprüngliche Auswahl von vier ETFs wird durch eine Zielreihe und eine ergänzende Untersuchungsreihe ersetzt:

- **Zielreihe:** iShares € Green Bond UCITS ETF (GRON), Gesamtertrag, tägliche Daten vom 25.03.2021 bis zum 12.11.2026, Fondswährung EUR.
- **Erweiterung:** iShares Global Infrastructure UCITS ETF, Gesamtertrag, tägliche Daten vom 20.10.2006 bis zum 12.11.2026, Fondswährung USD.

GRON bildet den Schwerpunkt der Untersuchung. Die Infrastrukturreihe dient als ergänzende Anwendung der Risikomodelle auf eine andere Anlageklasse und verfügt über eine deutlich längere Datenhistorie.

Der ursprünglich vorgesehene konventionelle EUR-Anleihe-ETF wurde nicht in die Untersuchung aufgenommen. Der nachhaltige Infrastruktur-ETF entfällt aufgrund der fehlenden reproduzierbaren Zeitreihe. Eine paarweise gemeinsame Betrachtung der Untersuchungsobjekte findet nicht mehr statt.

**3. Faktoranalyse**

Die Untersuchung des historischen Zusammenhangs zwischen Zinsänderungen und ETF-Renditen erfolgt auf monatlicher Basis.

Als Zinsfaktor wird die EZB-Zinsstrukturkurve für fünfjährige AAA-Staatsanleihen verwendet (YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y). Die Auswahl orientiert sich an der optionsbereinigten Duration von GRON laut Fondsseite (Stand 12.11.2026), die der 5-Jahres-Laufzeit am nächsten liegt.

Die monatliche Faktoranalyse dient der Erklärung historischer Renditeentwicklungen und nicht der Prognose zukünftiger Renditen.

Die EZB-Klimaindikatoren CSEC-Gesamtbestand und SHSS werden als ergänzende Kontextgrößen deskriptiv betrachtet. Sie sind keine Eingangsfaktoren der Regression. Sie beschreiben das Volumen grüner Schuldverschreibungen und kein unmittelbares Klimarisiko. Die entsprechende Abgrenzung aus ADR-0003 bleibt bestehen.

## Betrachtete Alternativen

- **Beibehaltung der ursprünglichen ETF-Auswahl:** Die ursprünglich vorgesehene Auswahl umfasste einen Green-Bond-ETF, einen konventionellen EUR-Anleihe-ETF, einen globalen Infrastruktur-ETF und einen nachhaltigen Infrastruktur-ETF. Der nachhaltige Infrastruktur-ETF wurde verworfen, da der verfügbare Download lediglich Bestände zu einem Stichtag und keine reproduzierbare Zeitreihe enthält. Der konventionelle EUR-Anleihe-ETF wurde im Spike nicht gesichtet und aufgrund des begrenzten Projektumfangs nicht aufgenommen. Die ursprüngliche Vergleichsanalyse wird daher zugunsten einer fokussierten Untersuchung von GRON und einer ergänzenden Infrastrukturreihe aufgegeben.

- **Paarweise gemeinsame Untersuchungszeiträume:** Diese Variante würde die Vergleichbarkeit innerhalb der jeweiligen Anlageklasse verbessern. Gleichzeitig würde die längere Historie des globalen Infrastruktur-ETFs auf einen kürzeren Zeitraum eingeschränkt. Durch den Wegfall der Vergleichspaare kann die verfügbare Infrastrukturhistorie besser genutzt werden.

- **Monatliche Frequenz für sämtliche Risikokennzahlen:** Eine einheitliche Monatsfrequenz würde die methodische Umsetzung vereinfachen. Mit lediglich 67 Renditebeobachtungen wäre jedoch insbesondere das Backtesting des 99-%-VaR statistisch nicht sinnvoll durchführbar. Daher bleibt die tägliche Frequenz für die Risikomessung bestehen.

- **Tägliche Frequenz für die Faktoranalyse:** Eine tägliche Regression würde grundsätzlich mehr Beobachtungen ermöglichen. Die zeitliche Zuordnung niedrigerfrequenter EZB-Daten zu täglichen ETF-Renditen wäre jedoch methodisch anspruchsvoller und würde zusätzliche Annahmen über Veröffentlichungszeitpunkte und Informationsverfügbarkeit erfordern. Für die Untersuchung historischer Zusammenhänge wird deshalb die monatliche Frequenz bevorzugt.

- **Vollständiger Verzicht auf die Infrastrukturreihe:** Eine ausschließliche Konzentration auf GRON würde den Projektumfang weiter reduzieren. Die Infrastrukturreihe bietet jedoch eine deutlich längere Historie und ermöglicht eine zusätzliche Anwendung der Risikomodelle auf eine andere Anlageklasse. Sie wird deshalb als Erweiterung beibehalten.

## Konsequenzen

### Positiv

- Die Trennung der Frequenzen ermöglicht eine angemessene Stichprobengröße für die tägliche Risikomessung und eine methodisch einheitliche monatliche Faktoranalyse.
- Die Konzentration auf GRON schafft einen klaren Schwerpunkt für die Untersuchung nachhaltiger Anleihen.
- Die Verwendung der vollständigen verfügbaren Infrastrukturhistorie verbessert die Aussagekraft der dortigen Backtests gegenüber der ursprünglich geplanten paarweisen Betrachtung.
- Die Infrastrukturreihe ermöglicht eine zusätzliche Anwendung und Bewertung der Risikomodelle auf eine andere Anlageklasse.
- Die Infrastrukturreihe enthält die Finanzkrise 2008 und den Zinsschock 2022. Die längere Historie deckt damit Marktphasen ab, die in der GRON-Historie fehlen.
- Die reduzierte Anzahl an Untersuchungsobjekten verringert den Datenbeschaffungs- und Aufbereitungsaufwand.

### Backtesting-Stichproben

Die folgende Tabelle enthält vorläufige Näherungswerte für die verfügbaren Backtesting-Beobachtungen nach Abzug des 250-Handelstage-Schätzfensters. Die erwarteten Überschreitungen entsprechen der jeweiligen VaR-Fehlerquote und sind ebenfalls Näherungswerte, keine tatsächlich beobachteten Überschreitungen.

| Reihe | Backtest-Beobachtungen | Überschreitungen 95 % | Überschreitungen 99 % |
|---|---:|---:|---:|
| GRON (ab 25.03.2021) | ca. 1.200 | ca. 60 | ca. 12 |
| Global Infrastructure (ab 20.10.2006) | ca. 5.000 | ca. 250 | ca. 50 |

Die tatsächlichen Zeilenzahlen werden beim Einlesen der iShares-Exporte geprüft (Issue #42). Die dargestellten Werte sind Schätzungen und keine gemessenen Backtesting-Ergebnisse.

Gegenüber der ursprünglich geplanten paarweisen Infrastrukturbetrachtung mit rund 570 Backtesting-Beobachtungen und etwa sechs erwarteten Überschreitungen auf dem 99-%-Niveau verbessert die Verwendung der vollständigen Infrastrukturhistorie die statistische Grundlage erheblich.

Die tatsächlichen Zeilenzahlen und Backtest-Beobachtungen wurden im Rahmen von Issue #42 anhand der eingelesenen iShares-Exporte überprüft. Die Messwerte sind in ADR-0006 dokumentiert. Die erwarteten Überschreitungen bleiben theoretische Schätzwerte.

### Negativ und Grenzen

- Der ursprünglich vorgesehene Vergleich nachhaltiger und konventioneller Anlagen entfällt. Aus den Ergebnissen lassen sich daher keine unmittelbaren Aussagen darüber ableiten, ob nachhaltige Anlagen geringere oder höhere Risiken als konventionelle Vergleichsanlagen aufweisen.
- Der tägliche GRON-Backtest verfügt nach Abzug des 250-Handelstage-Schätzfensters nur über eine begrenzte Anzahl an Testbeobachtungen. Insbesondere beim 99-%-VaR sind lediglich ungefähr zwölf Überschreitungen zu erwarten. Die statistische Aussagekraft bleibt entsprechend eingeschränkt. Wie die Testergebnisse unter Berücksichtigung der Teststärke einzuordnen sind, legt [ADR-0009](0009-backtesting-methodik.md) fest.
- Die Infrastrukturreihe profitiert von ihrer längeren Historie. Aufgrund der anderen Anlageklasse und der abweichenden Währung sind die Ergebnisse jedoch nicht unmittelbar mit denen von GRON vergleichbar.
- Die Infrastrukturreihe ist auf USD-Basis ausgewiesen. Für eine Betrachtung aus EUR-Anlegersicht ist eine Umrechnung erforderlich. Die Behandlung des Wechselkursrisikos wird in [ADR-0007](0007-berechnungswaehrung-und-wechselkursrisiko.md) festgelegt.
- Die monatliche Faktoranalyse umfasst lediglich 67 Renditebeobachtungen und einen Zinsfaktor. Die Untersuchung bleibt daher auf ein einfaches statistisches Modell beschränkt.
- Der Zinsschock des Jahres 2022 liegt innerhalb der verfügbaren GRON-Historie und bleibt Bestandteil der Faktoranalyse. Seine Auswirkungen können die geschätzten Zusammenhänge zwischen Zinsänderungen und ETF-Renditen beeinflussen.
- Die Ergebnisse der Untersuchung beziehen sich auf die ausgewählten ETFs und die jeweiligen historischen Marktphasen. Eine allgemeingültige Übertragbarkeit auf andere nachhaltige Finanzanlagen ist nicht gegeben.

## Offene Punkte

- Issue #37: Festlegung der Konvention für Zeitstempel, Handelskalender und Monatsendaggregation.
- Issue #44 und [ADR-0007](0007-berechnungswaehrung-und-wechselkursrisiko.md) (#39 erledigt): Festlegung und Umsetzung der Währungsumrechnung der Infrastrukturreihe von USD in EUR unter Verwendung des EZB-Referenzkurses.
- Erledigt (Issue #46): Statistische Bewertung der VaR- und ES-Backtests, siehe [ADR-0009](0009-backtesting-methodik.md).
- Issue #38: Zeitliche Zuordnung der EZB-Veröffentlichungen und Behandlung historischer Datenrevisionen.
- Issue #51: Deskriptive Gegenüberstellung der EZB-Klimaindikatoren CSEC und SHSS mit der Entwicklung der Zielreihe.