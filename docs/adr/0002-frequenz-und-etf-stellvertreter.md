# ADR-0002: Datenfrequenz und Auswahl der Untersuchungsobjekte

- **Status:** teilweise ersetzt durch ADR-0005 und ADR-0010
- **Datum:** 2026-11-15
- **Bezug:** Issue #4
- **Geändert:** 2026-11-24, 2026-11-29 (Verweise auf ADR-0007 und ADR-0008), 2026-11-30 (Verweis auf ADR-0009), 2026-12-01 (Verweis auf ADR-0010)
- **Hinweis:** Die Reihenauswahl (vier ETFs, zwei Vergleichspaare) und die Frequenz der Faktoranalyse sind durch ADR-0005 ersetzt. Die tägliche Frequenz der Risikokennzahlen gilt weiter. ETFs als Stellvertreter entfallen durch ADR-0010; an ihre Stelle treten Bundeswertpapiere und die Bundesbank-Zinsstruktur.

## Kontext

Das Projekt untersucht die Risikoeigenschaften nachhaltiger und konventioneller Anleihen- und Infrastruktur-ETFs. Die kurze Historie insbesondere der grünen ETFs begrenzt die verfügbare Stichprobe. Nach bisheriger, noch ungeprüfter Recherche verfügt der Green-Bond-ETF über Kursdaten seit etwa März 2021, während der bisher betrachtete nachhaltige Infrastruktur-ETF erst seit etwa August 2023 verfügbar ist.

Bei einer angenommenen Historie von rund 1.400 Handelstagen für das Anleihe-Vergleichspaar ergeben sich nach Abzug des in ADR-0001 festgelegten 250-Tage-Schätzfensters ungefähr 1.150 Beobachtungen für das Backtesting. Bei einem 95-%-VaR wären rund 58 Überschreitungen zu erwarten, bei einem 99-%-VaR rund 12.
Für das Infrastruktur-Vergleichspaar wird aufgrund der kürzeren gemeinsamen Historie mit rund 820 Handelstagen gerechnet. Nach Abzug des Schätzfensters verbleiben ungefähr 570 Backtesting-Beobachtungen. Bei einem 95-%-VaR wären rund 28 Überschreitungen zu erwarten, bei einem 99-%-VaR rund 6.

Die geringe Anzahl erwarteter Überschreitungen schränkt insbesondere beim 99-%-VaR die statistische Aussagekraft der Backtests ein. Eine geringe Teststärke erschwert die zuverlässige Erkennung fehlerhafter Risikomodelle.

Die genannten Startdaten und Beobachtungszahlen sind ungeprüfte Näherungswerte. Die genauen Historien und tatsächlich verfügbaren Beobachtungen werden in Issue #6 überprüft (Ergebnis: ADR-0003).

Für einen methodisch vergleichbaren Risikovergleich muss festgelegt werden, über welche Zeiträume die jeweiligen ETFs untersucht werden. Dabei ist insbesondere zu berücksichtigen, dass ein gemeinsamer Zeitraum aller vier ETFs den für Anleiherisiken relevanten Zinsschock des Jahres 2022 aus der primären Analyse ausschließen würde.

## Entscheidung

* Tägliche Datenfrequenz: Die Untersuchung erfolgt auf Basis täglicher Schlusskurse. Diese Frequenz ermöglicht eine größere Stichprobe als wöchentliche oder monatliche Daten und bietet eine geeignete Grundlage für die Untersuchung zeitvariabler Volatilität und das Backtesting.

* ETFs als Untersuchungsobjekte: ETFs dienen als handelbare und diversifizierte Stellvertreter für nachhaltige und konventionelle Anleihen- und Infrastrukturinvestments. Sie ermöglichen eine Untersuchung realer Finanzprodukte und deren tatsächlicher Marktentwicklung.

* Begrenzung auf vier Zeitreihen: Untersucht werden ein Green-Bond-ETF, ein konventioneller EUR-Anleihe-ETF, ein globaler Infrastruktur-ETF und ein nachhaltiger Infrastruktur-ETF. Die Begrenzung reduziert den Datenbeschaffungs- und Aufbereitungsaufwand und ermöglicht eine fokussierte Vergleichsanalyse.

* Paarweise gemeinsame Untersuchungszeiträume: Die primäre Analyse erfolgt anhand zweier Vergleichspaare mit jeweils einem gemeinsamen Untersuchungszeitraum:
    * Green-Bond-ETF und konventioneller EUR-Anleihe-ETF.
    * Nachhaltiger Infrastruktur-ETF und globaler Infrastruktur-ETF.

* Der Beginn des jeweiligen Untersuchungszeitraums richtet sich nach dem spätesten verfügbaren Startdatum innerhalb des Vergleichspaares. Das Ende wird durch das gemeinsame Ende der verfügbaren Daten bestimmt. Die verwendeten Beobachtungen werden auf die Schnittmenge der verfügbaren Handelstage beider ETFs beschränkt. Dadurch werden innerhalb jedes Vergleichspaares dieselben Marktphasen und eine identische Beobachtungsbasis sichergestellt.Die paarweise Betrachtung ermöglicht beim Anleihe-Vergleich die Einbeziehung des Zinsschocks von 2022, während der Infrastruktur-Vergleich aufgrund der kürzeren Historie einen entsprechend späteren Beginn aufweist. Die Ergebnisse der beiden Vergleichspaare werden getrennt ausgewiesen. Ein unmittelbarer Vergleich ihrer Risikokennzahlen ist aufgrund unterschiedlicher Untersuchungszeiträume und Marktbedingungen nur eingeschränkt möglich.

* Abgrenzung des Projektumfangs (v0.1): Die primäre Untersuchung beschränkt sich auf die beiden definierten Vergleichspaare und deren jeweils gemeinsame Untersuchungszeiträume. Ergänzende Auswertungen über individuelle maximale ETF-Historien, eine gemeinsame Viereranalyse sowie separate historische Indexanalysen sind nicht Bestandteil von v0.1.

## Betrachtete Alternativen

* Gemeinsamer Untersuchungszeitraum aller vier ETFs: Diese Variante würde eine identische Datenbasis für alle vier Zeitreihen ermöglichen und einen direkten Vergleich der Risikoeigenschaften unter denselben Marktbedingungen erleichtern. Allerdings würde der Untersuchungsbeginn durch den nachhaltigen Infrastruktur-ETF auf voraussichtlich August 2023 verschoben. Der Zinsschock von 2022, der für die Untersuchung von Anleiherisiken und Zinssensitivitäten besonders relevant ist, wäre damit nicht Bestandteil der primären Analyse. Zudem würde sich die verfügbare Stichprobe des Anleihe-Vergleichspaares erheblich reduzieren. Daher wird diese Alternative zugunsten der paarweisen Untersuchungszeiträume verworfen.

* Individuelle maximale ETF-Historien: Die Verwendung der jeweils maximal verfügbaren Historie würde die Anzahl der Beobachtungen für einzelne ETFs erhöhen. Allerdings würden sich die untersuchten Marktphasen und Stichprobengrößen auch innerhalb der Vergleichspaare unterscheiden. Unterschiede in den Ergebnissen könnten dadurch sowohl auf die ETF-Eigenschaften als auch auf unterschiedliche Marktregime zurückzuführen sein. Für die primäre Vergleichsanalyse wird diese Alternative deshalb verworfen.

* Wöchentliche Frequenz: Sie würde kurzfristige Schwankungen glätten und Effekte unterschiedlicher Handelszeiten teilweise reduzieren. Bei einer Historie von rund 1.400 Handelstagen im Anleihe-Vergleichspaar verblieben jedoch nur etwa 280 Wochenbeobachtungen. Ein Schätzzeitraum von rund 50 Wochen, entsprechend 250 Handelstagen, ließe ungefähr 230 Testbeobachtungen übrig. Damit wären nur rund 12 VaR-Überschreitungen auf dem 95-%-Niveau und etwa 2 auf dem 99-%-Niveau zu erwarten. Beim kürzeren Infrastruktur-Vergleichspaar wäre die Stichprobe nochmals geringer. Die wöchentliche Frequenz schränkt damit insbesondere die Validierung des 99-%-VaR weiter ein und wird verworfen.

* Monatliche Frequenz ab 2005: Sie würde eine längere historische EZB-Datenbasis ermöglichen. Die gemeinsame Stichprobe wird jedoch durch die kürzeren ETF-Historien begrenzt. Bei etwa drei bis fünf Jahren verbleiben nur rund 36 bis 60 Monatsbeobachtungen. Nach einem angemessenen Schätzzeitraum blieben zu wenige Beobachtungen für eine aussagekräftige Validierung. Eine GARCH-Schätzung auf einer derart kleinen Stichprobe wäre zudem wenig belastbar. Daher wird die monatliche Frequenz verworfen.

* Direkte Indexdaten als primäre Untersuchungsobjekte: Sie würden ETF-spezifische Effekte wie Gebühren und Tracking-Abweichungen vermeiden. Allerdings können historische Indexdaten kostenpflichtig oder lizenzrechtlich eingeschränkt sein. Zudem würde die Untersuchung realer handelbarer Finanzprodukte entfallen. Daher werden ETFs als primäre Untersuchungsobjekte beibehalten.

* Anleihe-Einzeltitel: Sie würden eine detailliertere Untersuchung einzelner Emittenten und Anleihen ermöglichen. Der höhere Aufwand für Datenbeschaffung und Aufbereitung sowie die eingeschränkte Vergleichbarkeit aufgrund unterschiedlicher Laufzeiten, Kupons und Bonitäten sprechen gegen diese Alternative.

## Konsequenzen

### Positiv

* Die tägliche Datenfrequenz ermöglicht eine größere Stichprobe als wöchentliche oder monatliche Beobachtungen und bietet eine geeignete Grundlage für die Untersuchung zeitvariabler Volatilität.

* Die paarweise gemeinsame Betrachtung verbessert die Vergleichbarkeit innerhalb der jeweiligen Anlageklasse, da beide ETFs eines Vergleichspaares dieselben Marktphasen abbilden.

* Der längere Untersuchungszeitraum des Anleihe-Vergleichspaares ermöglicht die Einbeziehung des Zinsschocks von 2022.

* Die Begrenzung auf vier ETFs und zwei Vergleichspaare hält den Datenbeschaffungs- und Aufbereitungsaufwand überschaubar.

### Negativ und Grenzen

* Die kurze Historie des nachhaltigen Infrastruktur-ETFs begrenzt die Stichprobengröße des Infrastruktur-Vergleichspaares. Insbesondere beim 99-%-VaR bieten die wenigen erwarteten Überschreitungen nur eine eingeschränkte Grundlage für statistische Backtests. Auch beim 95-%-VaR bleibt die Aussagekraft aufgrund der begrenzten Beobachtungszahl eingeschränkt.

* Die unterschiedlichen Untersuchungszeiträume der beiden Vergleichspaare schränken die unmittelbare Vergleichbarkeit ihrer Risikokennzahlen ein. Unterschiede können sowohl auf die Anlageklassen als auch auf unterschiedliche Marktphasen zurückzuführen sein.

* Die Verwendung paarweise gemeinsamer Zeiträume bedeutet, dass längere Historien einzelner ETFs innerhalb eines Vergleichspaares unberücksichtigt bleiben. Dadurch können historische Marktphasen, die nur in einer der beiden Zeitreihen enthalten sind, nicht in den direkten Vergleich einbezogen werden.

* Die tägliche Frequenz erhöht die Anforderungen an Datenqualität, zeitliche Synchronisierung und Behandlung fehlender Handelstage.

* Auch die längere Anleihe-Historie umfasst keine vollständigen historischen Finanzmarktzyklen wie die Finanzkrise 2008. Eine Übertragbarkeit der Ergebnisse auf extreme historische Marktbedingungen ist daher nur eingeschränkt möglich.

* ETF-Renditen können von der Entwicklung des zugrunde liegenden Index abweichen. Ursachen sind unter anderem Verwaltungsgebühren, Replikationsverfahren, Sampling und Liquidität. Die Untersuchungsergebnisse beziehen sich deshalb auf die ausgewählten ETFs und nicht unmittelbar auf die zugrunde liegenden Indizes.
Die Datenquellen unterliegen jeweils eigenen Nutzungsbedingungen und Lizenzbestimmungen. Rohdaten werden daher nicht in das Repository übernommen; die entsprechenden Einschränkungen werden in ADR-0001 berücksichtigt.

Die zeitliche Zuordnung niedrigerfrequenter EZB-Reihen zu täglichen ETF-Beobachtungen erfordert die Berücksichtigung der tatsächlichen Veröffentlichungszeitpunkte. Zusätzlich können historische EZB-Daten nach ihrer ursprünglichen Veröffentlichung revidiert werden. Die aktuelle Datenfassung bildet daher nicht zwangsläufig den Informationsstand zum damaligen Zeitpunkt ab. Ohne historische Datenvintages und eine korrekte Berücksichtigung der Veröffentlichungszeitpunkte können Revisionen zu Look-ahead-Bias führen. Wie damit umgegangen wird, legt [ADR-0008](0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md) fest (Issue #38).
Die Währung stellt eine weitere Einschränkung dar. Der bisher betrachtete globale Infrastruktur-ETF weist USD als Fondswährung auf, während die Anleihe-ETFs auf EUR ausgerichtet sind. Für einen sachgerechten Vergleich muss eine gemeinsame Berechnungswährung festgelegt und gegebenenfalls eine Umrechnung über Wechselkurse vorgenommen werden. Fondswährung, Handelswährung und tatsächliches Währungsrisiko sind dabei voneinander zu unterscheiden.
Die allgemeinen Einschränkungen der Übertragbarkeit der Ergebnisse sind in ADR-0001 beschrieben.

### Offene Punkte

* ADR-0003 (Issue #6, erledigt): Auswahl der konkreten Datenanbieter und ETF-Datenquellen sowie Entscheidung zwischen Börsenkurs und NAV. In diesem Zusammenhang werden die genauen Startdaten und verfügbaren Historien der ausgewählten ETFs verifiziert. Auch die Behandlung von Ausschüttungen und die Verwendung ausschüttungsbereinigter Kurse werden festgelegt.

* Erledigt (Issue #39): Festlegung einer einheitlichen Berechnungswährung und Behandlung des Wechselkursrisikos, siehe [ADR-0007](0007-berechnungswaehrung-und-wechselkursrisiko.md).

* Issue #9: Prüfung der Datenqualität, fehlender Handelstage, Datenlücken und Tracking-Abweichungen. Zusätzlich müssen die unterschiedlichen Handelskalender, Börsenzeitzonen und Schlusskurszeitpunkte der ETFs berücksichtigt werden. Die verwendeten Beobachtungen müssen anhand der tatsächlichen zeitlichen Überschneidung synchronisiert werden. Die Konvention für Zeitstempel und Kalender legt das geplante ADR in Issue #37 fest.

* Erledigt (Issue #38): Festlegung der zeitlichen Zuordnung von EZB-Veröffentlichungen zu täglichen ETF-Beobachtungen sowie des Umgangs mit historischen Datenvintages und nachträglichen Revisionen, siehe [ADR-0008](0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md). Issue #10 (Dataset-Builder) baut darauf auf.

* Erledigt (Issue #46): Methodik der Backtests einschließlich der Auswertung der 95-%- und 99-%-VaR-Niveaus, siehe [ADR-0009](0009-backtesting-methodik.md). Das in ADR-0001 festgelegte 250-Tage-Schätzfenster bleibt unverändert.