# ADR-0010: Öffentliche Datenquellen statt iShares-Exporten

- **Status:** angenommen
- **Datum:** 2026-12-01
- **Bezug:** Issue #92
- **Ersetzt:** ADR-0003
- **Ersetzt teilweise:** ADR-0005 (Reihenauswahl)
- **Macht gegenstandslos:** ADR-0007
- **Ergänzt:** ADR-0009 (Stichproben und Teststärke)
- **Geändert:** 2026-12-01 (Issue #100, Adressen und Aufbau der Monatsdateien); 2026-12-01 (Issue #99, Verzinsungskonvention der Spot-Raten); 2026-12-02 (Issue #101, Rundung, Stichtag und tatsächliche Stichproben); 2026-12-03 (Issue #117, Status angenommen); 2026-12-03 (Issue #124, Rollen der Reihen und grüne Prämie über alle Zwillingspaare); 2026-12-04 (Issue #127, Paar 2050 nicht in Version 0.1); 2026-12-15 (Issue #104, Zwillinge, Fälligkeit, Rundungen und Fehler in der Quelle); 2026-12-16 (Issue #138, vertauschte Werte in der Quelle)

## Kontext

Das Projekt soll seine Daten, Methoden und Ergebnisse öffentlich nachvollziehbar und reproduzierbar veröffentlichen können. Die bisher verwendeten iShares-Daten erfüllen diese Voraussetzung nicht.

Die iShares-Nutzungsbedingungen erlauben die Verwendung der Daten ausdrücklich nur für den persönlichen und internen Gebrauch. Sie untersagen darüber hinaus auch die Erstellung von Sekundärwerken. Eine Veröffentlichung der daraus abgeleiteten Daten und Ergebnisse im Projekt-Repository ist damit nicht vereinbar.

Die Anforderungen aus Issue #49 und #52 machen eine Veröffentlichung der Ergebnisse erforderlich. Deshalb wurde in Issue #92 untersucht, welche öffentlich zugänglichen Datenquellen die bisherigen Reihen ersetzen können.

Der Spike zur Veröffentlichung ([`docs/spike-veroeffentlichung/README.md`](../spike-veroeffentlichung/README.md), PR #98) hat dafür vorab festgelegte Auswahlkriterien verwendet. Diese umfassen Ausschlusskriterien, eine Bewertung der Kandidaten, die Zusammensetzung der Reihen und eine Rückfallregel.

Die Reihenfolge der Entscheidungen wird dabei ausdrücklich festgehalten: Die grundsätzliche Entscheidung, keine iShares-Daten mehr zu verwenden, stand bereits vor der Festlegung der Auswahlregeln fest. Die Regeln wurden am 30.11.2026 entworfen und anschließend nicht verändert. Die Auswahl der Ersatzreihen erfolgte anhand dieser Regeln.

## Entscheidung

### Keine weitere Verwendung von iShares-Daten

iShares-Daten werden im Projekt nicht mehr verwendet. Das gilt ausdrücklich auch für lokal gespeicherte Datenbestände. Die Einschränkung betrifft sowohl die Rohdaten als auch daraus abgeleitete Werte und Sekundärwerke.

Die bisherigen iShares-Daten werden schrittweise aus Datensatz, Report und Implementierung entfernt. Die Umstellung erfolgt so, dass `main` während der Migration lauffähig bleibt.

### Ausgewählte Datenreihen

Die Ersatzreihen werden anhand der im Spike vorab festgelegten Auswahlkriterien ausgewählt.

| Rolle | Datenreihe | Quelle und Kennung |
|---|---|---|
| Zielreihe | Grüne Bundesanleihe, 0 %, fällig am 15.08.2030 | Deutsche Bundesbank, „Kurse und Renditen börsennotierter Bundeswertpapiere“ (Monatsdateien); ISIN DE0001030708 |
| Vergleichsreihe | Konventioneller Zwilling, 0 %, fällig am 15.08.2030 | wie oben; ISIN DE0001102507 |
| Zinsreferenz | Bundesbank-Zinsstruktur, Spot-Rate mit fünf Jahren Laufzeit | Bundesbank SDMX Web Service, Datenfluss `BBSIS`, Schlüssel `D.I.ZST.ZI.EUR.S1311.B.A604.R05XX.R.A.A._Z._Z.A` |
| Global Infrastructure | Entfällt ersatzlos | Kein veröffentlichbarer Ersatz gefunden |

Die grüne Bundesanleihe und ihr konventioneller Zwilling bilden das neue Vergleichspaar. Beide Anleihen haben einen Kupon von 0 % und dasselbe Fälligkeitsdatum. Die Renditedifferenz zwischen ihnen kann deshalb als direkte Grundlage für die Untersuchung einer grünen Prämie verwendet werden.

Die Bundesbank-Zinsstruktur mit fünf Jahren Laufzeit dient als Referenz für eine konstruierte Nullkuponanleihe mit konstanter Restlaufzeit. Sie ist kein handelbares Wertpapier.

Für die Zinsreferenz wurde die Bundesbank-Reihe (Bewertung 11 Punkte) den EZB-Kurven (je 12 Punkte) vorgezogen. Die Zusammensetzungsregel verlangt für diesen Platz nur eine Reihe mit Historie vor 2010. Ausschlaggebend ist die Versatzprüfung im Spike: Die Bundesbank-Reihe hat denselben Emittenten und denselben Messzeitpunkt (Bundesbank-Referenzpreise um die Mittagszeit) wie das Anleihepaar. Tagesrenditen der EZB-Kurve werden später am Tag gemessen; ihre Korrelation mit der Bundesbank-Reihe liegt am selben Tag bei 0,60, am Folgetag bei 0,36 und auf Wochenbasis bei 0,87.

Global Infrastructure entfällt ersatzlos. Für diese Reihe wurde kein Ersatz gefunden, der die Anforderungen an Veröffentlichung und Reproduzierbarkeit erfüllt.

### Auswahlkriterium für reproduzierbare Downloads

Für K.o.-Kriterium 2 wird Lesart B verwendet: Eine committete Liste dauerhafter Download-Adressen gilt als reproduzierbarer Download.

Die dauerhaften Adressen werden versioniert im Repository abgelegt. Damit ist nachvollziehbar, welche Quelle für die jeweilige Datenreihe verwendet wird und wie die Daten erneut abgerufen werden können.

Die Daten selbst werden nicht ins Repository committet. Sie werden bei der Datenbeschaffung reproduzierbar von den öffentlichen Quellen abgerufen.

### Ergänzung vom 02.12.2026 (Issue #101): Rundung, Stichtag und tatsächliche Stichproben

**Rundung der Spot-Rate.** Die Bundesbank veröffentlicht die Spot-Rate mit zwei Nachkommastellen. Bis zum 30.11.2026 ändert sie sich an 943 von 7.441 Tagen nicht (12,67 %); die Datenprüfung meldet 114 Folgen von drei und mehr gleichen Werten. Die kleinste Änderung von 0,01 Prozentpunkten ergibt bei T = 5 eine Tagesrendite von rund 0,05 %, bei einer Tagesvolatilität von rund 0,23 % (3,71 % p. a.). Die Tagesrenditen der Bund-Referenz liegen damit auf einem Raster; an den Tagen ohne Änderung besteht die Rendite nur aus dem Carry. Für Volatilität und Drawdown ist das unerheblich. Bei der historischen Simulation (#12) und beim Backtest werden die Quantile der Bund-Referenz dadurch stufig. Die Rundung wird nicht korrigiert, aber im Baseline-Report und in den Grenzen (#52) genannt.

Alternative: Die Kapitalmarktstatistik veröffentlicht die Svensson-Parameter je Tag mit fünf Nachkommastellen. Daraus ließe sich die Spot-Rate ohne Rundung berechnen. Das ist eine weitere Quelle mit eigenem Format und bleibt ein offener Punkt nach v0.1.

**Stichtag.** Alle Reihen enden am letzten Tag des letzten Monats der Adressliste (`sources.py`). Die Monatsdateien enthalten nur abgeschlossene Monate mit Prüfsumme; die Spot-Rate der Bundesbank und die EZB-Zinsreihe wachsen täglich weiter. Mit dem gemeinsamen Stichtag sind Datensatz und Report bis zur nächsten Ergänzung der Adressliste reproduzierbar. Datenstand (ADR-0008, E4): für die Anleihekurse der Stichtag, für die Zinsreihen der Abrufzeitpunkt. Nachträgliche Änderungen vergangener Bundesbank-Werte werden nicht erkannt (offener Punkt Snapshots).

**Tatsächliche Stichproben (Stichtag 30.11.2026).** Grüne Anleihe 1.588 Tagesrenditen ab 08.09.2020, Zwilling 1.592 ab 02.09.2020, Bund-Referenz 7.441 ab 08.08.1997; Regression 74 Monate von Oktober 2020 bis November 2026. Kupiec-Test für die grüne Anleihe, gleiche Methode wie in der Tabelle oben:

| Reihe | Backtest-Tage | Niveau | Erwartete Überschreitungen | Annahmebereich | Power bei 1,5-facher Rate | Power bei 2-facher Rate |
|---|---:|---:|---:|---:|---:|---:|
| Grüne Anleihe | 1.338 | 95 % | 66,9 | 52–83 | 0,96 | 1,00 |
| Grüne Anleihe | 1.338 | 99 % | 13,4 | 7–21 | 0,36 | 0,85 |
| Grüne Anleihe, GARCH-Vergleich ab Tag 501 | 1.088 | 99 % | 10,9 | 6–17 | 0,37 | 0,82 |

Die Einordnung bleibt: Auf dem 99-%-Niveau ist die Teststärke für die grüne Anleihe gering. Die Werte für die Bund-Referenz (7.191 und 6.941 Tage) gelten unverändert.

## Quellenkennzeichnung und Veröffentlichung

Ergebnisse, die auf Daten der Deutschen Bundesbank beruhen, dürfen mit der Quellenangabe „Quelle: Deutsche Bundesbank“ im Repository veröffentlicht werden. Für EZB-Daten wird die Quellenangabe „Quelle: EZB-Statistiken“ verwendet.

Die Veröffentlichung der Ergebnisse setzt voraus, dass die jeweils geltenden Nutzungsbedingungen und Quellenhinweise eingehalten werden. Rohdaten werden weiterhin nicht committet, sondern über die dokumentierten Quellen abgerufen.

### E1 – Renditen der grünen Anleihe und des konventionellen Zwillings

Die Renditen beider Anleihen werden aus den Bundesbank-Referenzpreisen berechnet. Da beide Anleihen einen Kupon von 0 % haben, erfolgt keine Kuponbehandlung.

Verwendet wird die Log-Rendite aus der Bundesbank-Spalte „Kurs“. Eine gesonderte Behandlung von Kuponzahlungen ist nicht erforderlich.

Die Restlaufzeit der Anleihen sinkt im Beobachtungszeitraum von ungefähr zehn Jahren auf unter vier Jahre. Bei einer Nullkuponanleihe entspricht die Duration näherungsweise der Restlaufzeit. Das Zinsrisiko und damit auch die Volatilität der Renditen sinken deshalb im Zeitverlauf.

Für Version 0.1 werden die Renditen unverändert verwendet. Die sinkende Duration wird als Einschränkung bei der Interpretation der Ergebnisse dokumentiert. Das rollierende Schätzfenster von 250 Handelstagen passt sich der veränderten Duration im Zeitverlauf an.

Eine zusätzliche durationsbereinigte Auswertung wird zunächst nicht umgesetzt.

### E2 – Rendite der Bundesbank-Referenzreihe

Die Bundesbank-Spot-Rate mit fünf Jahren Laufzeit wird als Nullkuponanleihe mit konstanter Restlaufzeit interpretiert.

Die Rendite wird aus der Veränderung des theoretischen Preises dieser Anleihe abgeleitet. Die konkrete Berechnung hängt von der Verzinsungskonvention der Bundesbank-Zinsstruktur ab.

Bei stetiger Verzinsung gilt mit $T=5$ Jahren und $\Delta=1/252$:

$$
r_t \approx y_{t-1}\cdot\Delta - T\cdot(y_t-y_{t-1})
$$

Dabei wird der Roll-down-Effekt vernachlässigt.

Bei jährlicher Verzinsung wird stattdessen der logarithmierte Preis

$$
\ln P_t=-T\cdot\ln(1+y_t)
$$

verwendet. Daraus folgt:

$$
r_t \approx \ln(1+y_{t-1})\cdot\Delta - T\cdot\left(\ln(1+y_t)-\ln(1+y_{t-1})\right)
$$

Die Bundesbank-Spot-Raten sind jährlich verzinst; es gilt die zweite Formel. Die Prüfung steht in der Ergänzung vom 01.12.2026 (Issue #99).

Die daraus abgeleitete Reihe ist eine konstruierte Anleihe mit konstanter Restlaufzeit und kein tatsächlich handelbares Wertpapier. Diese Einschränkung wird bei der Interpretation der Ergebnisse berücksichtigt.

### E3 – Faktor der Zinsregression

Die Zielreihe der Zinsregression sind die Monatsrenditen der grünen Bundesanleihe.

Als erklärende Zinsreihe wird für Version 0.1 die EZB-Kurve für AAA-geratete Emittenten mit fünf Jahren Laufzeit beibehalten. Die bereits umgesetzten Änderungen aus #41 und #45 bleiben damit bestehen.

Die EZB-Kurve bildet einen anderen Anleihekorb ab als die einzelne deutsche Zielanleihe. Dieser Unterschied wird als Einschränkung dokumentiert. Auf Monatsbasis wird der Versatz im Messzeitpunkt als weniger relevant eingeschätzt.

Die Bundesbank-Zinskurve mit fünf Jahren Laufzeit bleibt eine mögliche Alternative. Sie hätte den Vorteil desselben Emittenten und eines vergleichbaren Messzeitpunkts, würde aber einen Umbau der bestehenden Umsetzung aus #45 und #10 erfordern.

Die geschätzte Steigung der Regression kann ergänzend mit der Duration der Nullkuponanleihe verglichen werden. Dabei ist zu berücksichtigen, dass sich die Duration der grünen Anleihe im Zeitverlauf verändert.

### E4 – Grüne Prämie als eigene Auswertung

Die Renditedifferenz zwischen der grünen Bundesanleihe und ihrem konventionellen Zwilling wird in Version 0.1 als eigene deskriptive Auswertung aufgenommen.

Die grüne Prämie wird als Zeitreihe in Basispunkten dargestellt. Ergänzend werden deskriptive Kennzahlen berechnet und ein Plot erstellt.

Diese Auswertung macht den Klimabezug des Projekts unmittelbar anhand des Vergleichs zweier ansonsten möglichst ähnlicher Anleihen sichtbar. Sie wird als kleines eigenes Feature umgesetzt.

Die Ergänzung vom 03.12.2026 (Issue #124) weitet die Auswertung auf alle grünen Zwillingspaare seit 2020 aus und legt fest, welche Reihe welche Aussage trägt.

### E5 – Verbleibende Rolle der EZB-Daten

Durch den Wechsel der Ziel- und Vergleichsreihen ändert sich die Rolle der bisher verwendeten EZB-Daten.

Folgende EZB-Daten bleiben Bestandteil des Projekts:

- **CSEC und SHSS:** Makroökonomischer und klimabezogener Kontext gemäß Issue #51.
- **EZB-Kurve AAA mit fünf Jahren Laufzeit:** Bleibt als erklärende Zinsreihe der Regression erhalten (E3).
- **Snapshots:** Die Snapshot-Strategie aus Issue #43 bleibt für die weiterhin verwendeten EZB-Reihen relevant.

Die EZB-Wechselkursreihe EXR entfällt. Mit dem Wegfall der iShares-Reihen und von Global Infrastructure wird die bisherige Währungsumrechnung nicht mehr benötigt.

### E6 – Umgang mit dem bestehenden iShares-Bestand

Die Entfernung des bisherigen iShares-Bestands erfolgt schrittweise, damit das Repository während der Umstellung lauffähig bleibt.

Die Reihenfolge lautet:

1. Neue Einleser für die öffentlichen Bundesbank-Daten implementieren.
2. Datensatz und Report auf die neuen Datenreihen umstellen.
3. Nicht mehr benötigten iShares- und Währungscode entfernen.
4. Dokumentation und Verweise bereinigen.

Bestehende ADRs werden nicht rückwirkend inhaltlich umgeschrieben. Stattdessen erhalten sie Statusvermerke, die ihre Ablösung durch diese Entscheidung dokumentieren.

Die vorgesehenen Statusvermerke sind:

- **ADR-0003:** ersetzt durch ADR-0010.
- **ADR-0007:** durch den Wegfall der bisherigen Währungsumrechnung gegenstandslos.
- **ADR-0005 und ADR-0006:** teilweise durch ADR-0010 ersetzt.
- **ADR-0001 und ADR-0002:** erhalten Verweise auf die neue Datenbasis.

Abgeleitete Werte aus dem iShares-Bestand (Kategorie K2 nach Regel 3 des Spikes) werden ohne konkrete Zahlen umformuliert. Issue #11 und PR #76 werden entsprechend bereinigt.

Die Behandlung der bisherigen Git-Historie wird nicht durch dieses ADR abschließend festgelegt. Die möglichen Vorgehensweisen – Veröffentlichung mit bereinigter Historie, neues Repository oder Weitergabe nur an eingeladene Personen – werden in Issue #54 entschieden.

### E7 – Zeitplan

Die Umstellung der Datenbasis erfordert zusätzliche Arbeit vor den bisher geplanten Issues #12 bis #14.

Voraussichtlich erforderlich sind:

- Bundesbank-Client
- Einleser für die Bundesbank-Monatsdateien
- Umstellung von Datensatz und Report
- Entfernung des iShares-Codes
- Bereinigung der Dokumentation
- Umsetzung der grünen Prämie als eigenes Feature (E4)

Dafür sind voraussichtlich vier bis fünf zusätzliche Issues erforderlich, zuzüglich des Feature-Issues für die grüne Prämie.

Der bisherige M2-Termin am 09.12.2026 ist damit nicht zu halten.

Als Planungsgrundlage wird vorgeschlagen, den Release auf Mitte Januar 2027 zu verschieben und vor Beginn der Klausurenphase einen festen Arbeitsstopp einzuplanen. Diese Variante berücksichtigt den verfügbaren Arbeitsumfang von ungefähr ein bis zwei Stunden pro Tag.

Die endgültige Anpassung der Meilensteine wird nach Aufteilung der zusätzlichen Arbeit in Issues vorgenommen.

## Betrachtete Alternativen

| Alternative | Bewertung |
|---|---|
| iShares-Daten weiterhin verwenden | Abgelehnt. Die Nutzungsbedingungen erlauben nur persönlichen und internen Gebrauch und untersagen auch die Erstellung von Sekundärwerken. Eine öffentliche Veröffentlichung der Ergebnisse ist damit nicht vereinbar. |
| Optionen (a) aggregierte iShares-Ergebnisse veröffentlichen, (c) nur synthetische Beispiele, (d) Zustimmung von BlackRock anfragen | Nicht ausgewählt. (a) ist ohne Zustimmung nicht gedeckt, (c) zeigt keine echten Ergebnisse, (d) ist im Ausgang und in der Dauer unsicher. Details in der Spike-Notiz. |
| EZB-Kurve AAA mit fünf Jahren Laufzeit als Ziel- oder Referenzreihe | Als Zielreihe nicht ausgewählt, weil eine grüne Reihe die K.o.-Kriterien erfüllt. Als Referenz nicht ausgewählt wegen des abweichenden Messzeitpunkts. Sie bleibt als erklärende Zinsreihe der Regression erhalten. |
| EZB-Kurve für alle Emittenten | Nicht ausgewählt. Abweichender Messzeitpunkt; die Bundesbank-Referenz bietet für die gewählte deutsche Bundesanleihe einen engeren Bezug. |
| Lesart A von K.o.-Kriterium 2 mit Rückfallregel | Nicht ausgewählt. Stattdessen gilt Lesart B: Eine committete Liste dauerhafter Adressen wird als reproduzierbarer Download akzeptiert. |
| PDF-Auslese | Nicht ausgewählt. Die Datenbeschaffung soll über die XLSX-Monatsdateien erfolgen, nicht über fehleranfällige PDF-Auslese. |
| Durationsbereinigte Renditen für die grüne Anleihe | Für Version 0.1 nicht umgesetzt. Die tatsächlichen Anleiherenditen werden verwendet; die sinkende Duration wird als Einschränkung dokumentiert. |
| Bundesbank-Zinskurve als Faktor der Zinsregression | Für Version 0.1 nicht umgesetzt. Die EZB-Kurve AAA bleibt zunächst erhalten, um den bereits umgesetzten Stand nicht erneut umzubauen. |
| Grüne Prämie erst nach Version 0.1 | Nicht ausgewählt. Die deskriptive Auswertung wird bereits in Version 0.1 aufgenommen. |

## Konsequenzen

### Positive Konsequenzen

- Die verwendeten Daten und die daraus berechneten Ergebnisse können unter Beachtung der Quellenangaben öffentlich im Repository veröffentlicht werden.
- Die Datenbeschaffung ist durch die versionierten dauerhaften Download-Adressen nachvollziehbar und reproduzierbar.
- Die grüne Prämie kann direkt anhand der Renditedifferenz zwischen der grünen Anleihe und ihrem konventionellen Zwilling untersucht werden.
- Die Bundesbank-Zinsstruktur liefert eine lange Referenzhistorie mit hoher statistischer Teststärke.
- Die neue Datenbasis reduziert die Abhängigkeit von proprietären Datenquellen.
- Die methodische Grundlage des Backtestings aus ADR-0009 bleibt erhalten und kann auf die neuen Reihen angewendet werden.

### Einschränkungen und negative Konsequenzen

- Die Umstellung erfordert zusätzliche Implementierungs- und Dokumentationsarbeit vor dem bisherigen M2-Termin.
- Global Infrastructure entfällt ersatzlos. Die bisherige Vergleichsreihe steht damit nicht mehr zur Verfügung.
- Die grüne Zielreihe ist eine einzelne Anleihe. Ihre Duration sinkt im Zeitverlauf, wodurch die Renditevolatilität ebenfalls zeitabhängig ist.
- Die Bundesbank-Referenzreihe ist eine konstruierte Nullkuponanleihe und kein handelbares Wertpapier.
- Die Liste dauerhafter Download-Adressen muss bei neu veröffentlichten Monatsdaten gepflegt werden.
- Die Teststärke bei 99 % Konfidenz ist für die grüne Anleihe trotz der etwas längeren Historie als bei GRON gering.

**Stichprobengrößen und Teststärke**

Die folgende Tabelle zeigt die neu berechneten Kennzahlen für den Kupiec-Test bei 5 % Signifikanz. Die Annahmebereiche und Teststärken wurden exakt anhand der Binomialverteilung berechnet.

| Reihe | Backtest-Tage | Niveau | Erwartete Überschreitungen | Annahmebereich | Power bei 1,5-facher Rate | Power bei 2-facher Rate |
|---|---:|---:|---:|---:|---:|---:|
| Grüne Anleihe (Schätzung) | ≈ 1.320 | 95 % | 66 | 52–82 | 0,96 | 1,00 |
| Grüne Anleihe (Schätzung) | ≈ 1.320 | 99 % | 13 | 7–20 | 0,42 | 0,88 |
| Grüne Anleihe, GARCH-Vergleich ab Tag 501 | ≈ 1.070 | 99 % | 11 | 5–17 | 0,35 | 0,80 |
| Bund 5 Jahre (Bundesbank) | 7.191 | 95 % | 360 | 324–396 | 1,00 | 1,00 |
| Bund 5 Jahre (Bundesbank) | 7.191 | 99 % | 72 | 57–89 | 0,97 | 1,00 |
| Bund 5 Jahre, GARCH-Vergleich ab Tag 501 | 6.941 | 99 % | 69 | 54–86 | 0,96 | 1,00 |

Die Zahl der Backtest-Tage für das grüne Anleihepaar ist eine Schätzung. Sie beruht auf ungefähr 1.629 Werktagen seit dem 02.09.2020 abzüglich Börsenfeiertagen. Die tatsächlichen Zahlen stehen in der Ergänzung vom 02.12.2026 (Issue #101).

Bei der grünen Anleihe ist die Teststärke auf dem 99-%-Niveau weiterhin gering. Bei einer tatsächlichen Überschreitungsrate von 1,5 % beträgt sie für die vollständige geschätzte Stichprobe nur 0,42 und für den GARCH-Vergleichszeitraum nur 0,35. Ein nicht signifikanter Testausgang darf deshalb nicht als Nachweis einer guten Modellkalibrierung interpretiert werden.

Die Bundesbank-Reihe ersetzt Global Infrastructure als Reihe mit hoher Teststärke. Sie umfasst 7.191 Backtest-Tage; insgesamt stehen seit August 1997 7.441 Renditen zur Verfügung. Auch nach dem Ausschluss der ersten 500 Tage für den GARCH-Vergleich bleibt die Teststärke hoch.

Die Methodik aus ADR-0009 wird durch diese neuen Stichprobenkennzahlen nicht geändert. ADR-0009 wird lediglich um die aktualisierten Stichprobengrößen und die daraus folgende Einordnung der Teststärke ergänzt.

### Zeitliche Konsequenzen

Der bisherige M2-Termin am 09.12.2026 kann aufgrund der zusätzlichen Arbeiten nicht gehalten werden.

Als bevorzugte Planung wird ein Release Mitte Januar 2027 vorgeschlagen. Damit bleibt ausreichend Zeit für die Datenbeschaffung, die Umstellung des Reports, die Entfernung des bisherigen Codes und die Dokumentationsbereinigung. Vor Beginn der Klausurenphase wird ein fester Stopp für die Projektarbeit eingeplant.

## Offene Punkte

- **Verzinsungskonvention der Bundesbank-Spot-Raten (Issue #99):** Erledigt, jährliche Verzinsung, siehe Ergänzung vom 01.12.2026 (Issue #99).
- **Beginn der XLSX-Monatsdateien (Issue #100):** Erledigt, siehe Ergänzung vom 01.12.2026.
- **Durationsbereinigte Auswertung (nach v0.1, kein Issue):** Es kann geprüft werden, ob eine zusätzliche durationsbereinigte Auswertung die Vergleichbarkeit der grünen Anleiherenditen über die Zeit verbessert.
- **Git-Historie (Issue #54):** Es ist zu entscheiden, ob die Historie bereinigt veröffentlicht, ein neues Repository erstellt oder das Repository nur mit eingeladenen Personen geteilt wird.
- **Spot-Rate ohne Rundung (nach v0.1, kein Issue):** Es kann geprüft werden, ob die Bund-Referenz aus den täglich veröffentlichten Svensson-Parametern statt aus der gerundeten Spot-Rate berechnet werden soll (Ergänzung vom 02.12.2026).
- **Paar 2050 als zweite grüne Risikoreihe (nach v0.1, kein Issue):** Am 04.12.2026 nach Abschluss von M2 entschieden: nicht in Version 0.1 (Issue #127). Siehe Ergänzung vom 03.12.2026 (Issue #124), R3.
- **Snapshots für Bundesbank-Reihen (nach v0.1, kein Issue):** Es ist zu prüfen, ob die Snapshot-Strategie aus ADR-0008 auch auf die Bundesbank-Reihen angewendet werden soll.
- **Vertauschte Werte in einzelnen Blättern (Issue #138):** Erledigt. Im Blatt vom 13.07.2026 sind bei fünf Zwillingspaaren Volumen, Kurs und Rendite vertauscht; der Einleser korrigiert sie über `VALUE_SWAPS`. Die Bobl/g 2025 am 30.04.2025 ist keine Vertauschung. Siehe Ergänzung vom 16.12.2026.

## Folgeänderungen in diesem Pull Request

- **ADR-0003:** Statusvermerk „ersetzt durch ADR-0010“.
- **ADR-0005:** Statusvermerk zur teilweisen Ersetzung der Reihenauswahl durch ADR-0010.
- **ADR-0007:** Statusvermerk „gegenstandslos“ aufgrund des Wegfalls der bisherigen Währungsumrechnung.
- **ADR-0001 und ADR-0002:** Verweise auf die neue Datenbasis.
- **ADR-0006:** Anpassung im Kopf und Ergänzung eines Verweises auf ADR-0010.
- **ADR-0009:** Ergänzung der neuen Stichprobenzahlen und der daraus folgenden Einordnung der Teststärke.
- **`docs/datenbeschaffung.md`:** Der Vermerk „Originaltext noch zu prüfen“ wird durch einen Verweis auf die Spike-Notiz und ADR-0010 ersetzt. Die vollständige Umstellung der Datenbeschaffung erfolgt in einem separaten Dokumentations-Issue.
- **Spike-Notiz:** Schritt 6 des Ablaufs wird als erledigt markiert.

Der Pull Request #98 schließt Issue #92.

## Ergänzung vom 01.12.2026 (Issue #100): Adressen der Monatsdateien

Vor der Umsetzung des Einlesers wurden die Monatsdateien „Kurse und Renditen börsennotierter Bundeswertpapiere“ mit einem lokalen Prüfskript untersucht (Abruf am 01.12.2026).

**Verfügbarkeit.** XLSX-Dateien liegen lückenlos für die Monate 2018-01 bis 2026-12 vor. Damit ist der gesamte Zeitraum des Anleihepaars ab September 2020 abgedeckt. Eine Auslese von PDF-Dateien ist nicht nötig; der offene Punkt zum Beginn der XLSX-Dateien ist erledigt.

**Adressen.** Die Adressen haben die Form `/resource/blob/{Blob-ID}/{Hash}/…/{JJJJ-MM}-excel-data.xlsx`. Der Hash in der Adresse ändert sich, wenn eine Datei neu veröffentlicht wird. Geprüft wurde:

| Abruf | Ergebnis |
|---|---|
| ältere Adresse mit anderem Hash | Datei wird geliefert, gleicher Inhalt wie unter der aktuellen Adresse |
| Hash durch Nullen ersetzt | Datei wird geliefert, gleicher Inhalt |
| Adresse ohne Hash-Segment | HTTP 404 |

Die Adressen bleiben also gültig; Lesart B trägt. Unter derselben Adresse liefert die Bundesbank aber immer den aktuellen Inhalt und keine feste Fassung. Der laufende Monat wird börsentäglich ergänzt, sein Inhalt ändert sich deshalb.

**Entscheidung.**

- Die Adressliste `quellen/bundesbank_kurse.toml` enthält je Monat die Adresse aus der Listenseite und eine sha256-Prüfsumme der Datei.
- Die Liste enthält nur abgeschlossene Monate. Neue Monate werden nach Monatsende ergänzt.
- Beim Download wird die Prüfsumme verglichen. Weicht sie ab, bricht der Download mit einem Hinweis ab, dass die Quelle die Datei geändert hat. So bleiben Datenstände nachvollziehbar (ADR-0008).
- Die Liste wird mit `scripts/bundesbank_adressliste.py` erzeugt; die Dateien selbst werden nicht committet.

**Aufbau der Dateien.** Der Abgleich über alle 75 Monate der Adressliste (2020-09 bis 2026-11) hat gezeigt, dass die Bundesbank den Aufbau der Arbeitsblätter mit der Datei für Juli 2026 umgestellt hat:

| | bis Juni 2026 (70 Monate) | ab Juli 2026 (5 Monate) |
|---|---|---|
| Titel | Zelle B1, Datum mit zweistelligem Jahr | Zelle A1, Datum mit vierstelligem Jahr |
| Kopf | über drei Zeilen, „ISIN“ in Spalte B, Datum der Kurse in der dritten Kopfzeile der Kursspalte | eine Zeile ab Spalte A |
| ISIN | auf drei Zellen verteilt („DE000“, sechsstellige frühere Wertpapier-Kenn-Nr., Prüfziffer); die Kenn-Nr. teils als Zahl gespeichert | eine Zelle |
| Kupon | Spalte D ohne Überschrift | eigene Spalte „Kupon“ |

Innerhalb des alten Aufbaus unterscheiden sich die Blätter nur in Fußnotenzeichen. Der Einleser erkennt den Aufbau an der Lage der Kopfzelle „ISIN“ und liest beide. Im alten Aufbau setzt er die ISIN aus den drei Zellen zusammen und ergänzt führende Nullen der Kenn-Nr. Die Lage von ISIN und Kupon prüft er über die Spalte „Bezeichnung“ in Spalte E. Das Datum prüft er doppelt, im Titel und im Kopf der Kursspalte. Jede andere Abweichung bricht mit einem Formatfehler ab.

**Fehler in den Dateien.** Eine Prüfung aller 1.593 Arbeitsblätter auf Wochenenden, fremde Monate, doppelte Daten und Abweichungen zwischen Blattname, Titel und Kursspalte ergab zwei fehlerhafte Blattnamen:

| Datei | Blattname | Titel und Kursspalte | Befund |
|---|---|---|---|
| 2021-03 | 24.04.2021 (ein Samstag) | 24.03.2021 | Monat im Blattnamen vertippt; Blatt steht zwischen 23.03. und 25.03., ein Blatt 24.03.2021 fehlt sonst |
| 2026-01 | 23.01.2023 | 23.01.2026 | Jahr im Blattnamen vertippt; Blatt steht zwischen 22.01. und 26.01., ein Blatt 23.01.2026 fehlt sonst |

Beide Blätter enthalten echte Handelstage und werden nicht übersprungen. Der Einleser führt sie in der Liste `SHEET_NAME_CORRECTIONS` (`bundesbank_kurse.py`) mit dem richtigen Datum. Er korrigiert nur ein dort aufgeführtes Paar aus Blattname und Datum, und auch das nur, wenn Titel und Kursspalte genau dieses Datum nennen. Ein neuer Fehler dieser Art bricht weiter ab und wird nach Prüfung in die Liste aufgenommen. In einzelnen Blättern steht außerdem ein Restwert in Zelle A1 (eine Excel-Datumszahl oder ein Komma); das betrifft nur den alten Aufbau, dessen Titel in B1 steht, und wird nicht gelesen.

## Ergänzung vom 01.12.2026 (Issue #99): Verzinsungskonvention der Spot-Raten

Die Formel für die Tagesrenditen der Zinsreferenz (E2) hängt davon ab, ob die Spot-Raten der Bundesbank stetig oder jährlich verzinst sind. Die Erläuterungen zur Fachreihe Kapitalmarktkennzahlen (Abschnitt Zinsstrukturdaten) und der Monatsbericht Oktober 1997 nennen die Svensson-Funktion, aber keine Verzinsungskonvention. Geprüft wurde deshalb auf zwei anderen Wegen.

**Methodenpapier.** Das Diskussionspapier 4/97 (Schich 1997) beschreibt das Schätzverfahren, das die Bundesbank 1997 eingeführt hat. Es verwendet ausdrücklich diskrete Verzinsung, weil sie in der Praxis gebräuchlich ist (Fußnote 3, S. 4). Der Diskontfaktor ist δ = (1 + z)^(−m) (Gleichung 6), der Zinssatz folgt aus dem Diskontfaktor als z = δ^(−1/m) − 1 (Gleichung 10, für die Schätzwerte Gleichung 24). Gleichung 23 setzt die Svensson-Funktion als z in die Form (1 + z) ein, nicht in exp(−z · m).

**Nachrechnung.** Die Kapitalmarktstatistik „Tägliche Zinsstruktur am Rentenmarkt“ veröffentlicht neben den Zinssätzen die Svensson-Parameter je Tag. Für die Börsentage 23. bis 27.11.2026 trifft die Svensson-Funktion mit diesen Parametern die veröffentlichten Zinssätze für 1 bis 10 Jahre auf ±0,01 Prozentpunkte, also auf die Rundung. Rechnet man den Funktionswert als stetigen Satz in einen jährlichen um, liegen alle Werte rund 0,05 Prozentpunkte zu hoch. Die Bundesbank veröffentlicht also den Funktionswert selbst, und nach Gleichung 6 und 24 ist das der jährlich verzinste Satz.

**Entscheidung.** Die Spot-Raten werden als jährlich verzinst behandelt. Die Tagesrendite der Nullkuponanleihe mit konstanter Restlaufzeit ist

$$
r_t \approx \ln(1+y_{t-1})\cdot\Delta - T\cdot\left(\ln(1+y_t)-\ln(1+y_{t-1})\right), \quad T = 5,\ \Delta = 1/252
$$

umgesetzt in `metrics.zero_coupon_returns`. Gegenüber der stetigen Formel sind die Tagesrenditen um den Faktor von etwa 1/(1 + y) kleiner, bei 2 % Zins also um rund 2 %. Die EZB-Zinsstrukturkurven sind dagegen stetig verzinst (technische Notiz der EZB). Für die Zinsregression (E3), die mit Zinsänderungen der EZB-Kurve auf Monatsbasis rechnet, hat der Unterschied keine Bedeutung.

**Grenze.** Das Methodenpapier stammt von 1997; eine spätere Änderung der Konvention ist nicht dokumentiert. Die Nachrechnung belegt die Konvention für den aktuellen Rand. Sie wird nicht automatisch wiederholt.

## Ergänzung vom 03.12.2026 (Issue #124): Rollen der Reihen und grüne Prämie über alle Zwillingspaare

### Kontext

Der Baseline-Report (Issue #101) zeigt für die grüne Bundesanleihe 2030 und ihren Zwilling praktisch dasselbe Risiko: 5,89 % und 5,88 % Volatilität p. a., −23,27 % und −23,25 % maximaler Drawdown. Bei zwei Anleihen desselben Emittenten mit gleichem Kupon und gleicher Fälligkeit ist das zu erwarten. Ein Risikovergleich dieses Paars allein trägt deshalb keine Aussage über grüne Anleihen. Hinzu kommt die geringe Teststärke auf dem 99-%-Niveau (Ergänzung vom 02.12.2026: 0,36 bei einer 1,5-fachen Überschreitungsrate).

Eine Recherche nach weiteren öffentlichen Daten hat ergeben:

- Die Teststärke lässt sich durch keine öffentliche Quelle erhöhen. Grüne Bundeswertpapiere gibt es erst seit September 2020; kein grünes Papier hat eine längere Historie.
- Der Bund hat seit 2020 zehn grüne Bundeswertpapiere begeben. Jedes hat einen konventionellen Zwilling mit gleichem Kupon und gleicher Fälligkeit (Finanzagentur). Alle stehen in denselben Bundesbank-Monatsdateien, die das Projekt bereits lädt (Ergänzung vom 01.12.2026, Issue #100).
- Die Literatur misst die Renditedifferenz deutscher Zwillinge in der Größenordnung weniger Basispunkte: Das IMF Working Paper 2023/080 zeigt für die Paare 2025, 2030, 2031 und 2050 Mittelwerte von etwa 2 bis 4 Basispunkten. D'Amico, Klausmann und Pancost schätzen im Mittel rund 4 Basispunkte. Nach ihrer Arbeit enthält die Differenz nicht nur grüne Präferenzen, weil konventionelle Bundesanleihen auch als sicherer Hafen und als Sicherheit genutzt werden.

Diese Ergänzung legt fest, welche Reihe welche Aussage trägt, und weitet die grüne Prämie (E4) auf alle Zwillingspaare aus.

### Entscheidung

**R1 – Rollen der Reihen**

| Reihe | Rolle | Grund |
|---|---|---|
| Bund 5 Jahre (konstruiert) | Hauptreihe der Modellvalidierung. Aussagen zur Güte von Baseline, EWMA und GARCH stützen sich auf diese Reihe. | lange Historie seit 1997, hohe Teststärke auch bei 99 % (ADR-0009) |
| Grüne Bundesanleihe 2030 und Zwilling | Anwendung derselben Modelle auf ein grünes Papier und seinen Zwilling. Die Aussage ist, ob sich beide gleich verhalten. | gleiche Ausstattung, aber nur rund 1.340 Backtest-Tage |
| Alle grünen Zwillingspaare seit 2020 | Grüne Prämie (E4): Renditedifferenz je Paar und Restlaufzeit | direkter Klimabezug des Projekts; dieselbe Quelle wie das Paar 2030 |

In jedem Report und jeder Tabelle steht die Bund-Referenz zuerst; ein Lesehinweis nennt die Rollen. Der Modellvergleich (#49) und das README (#52) formulieren Aussagen zur Modellgüte anhand der Bund-Referenz. Beim Anleihepaar wird nur festgestellt, ob es sich gleich verhält, mit Hinweis auf die kleine Stichprobe.

**R2 – Grüne Prämie über alle Zwillingspaare**

- **Umfang:** alle grünen Bundeswertpapiere seit 2020, einschließlich fälliger. Am 03.12.2026 sind das zehn Papiere (Tabelle unten), davon die Bobl/g 2025 fällig. Neue grüne Papiere kommen über die Zuordnungsliste hinzu.
- **Zuordnung:** Eine committete Liste ordnet jedem grünen Papier seinen konventionellen Zwilling zu (Vorschlag `quellen/gruene_zwillinge.toml`). Die grünen Papiere stammen aus der Liste der Finanzagentur. Die ISIN des Zwillings nennt die Finanzagentur nicht; sie wird einmal in den Monatsdateien über Kupon und Fälligkeit bestimmt und in die Liste eingetragen.
- **Prüfung beim Einlesen:** Beide Papiere eines Paars haben laut Monatsdatei denselben Kupon, und, soweit die Monatsdatei sie enthält, dieselbe Fälligkeit. Eine Abweichung führt zu einem Fehler.
- **Messgröße:** Differenz der Spalte „Rendite“ je Handelstag und Paar in Basispunkten, grün minus konventionell. Ein negativer Wert ist eine grüne Prämie. Weil die Rendite direkt verwendet wird, spielt der Kupon keine Rolle; Nullkupon- und Kuponpaare werden gleich behandelt.
- **Restlaufzeit unter einem Jahr:** Diese Tage gehen nicht in die Kennzahlen ein, werden aber gezählt und genannt. Kurz vor der Fälligkeit ändert schon eine kleine Kursänderung die Rendite stark, die Rundung von Kurs und Rendite schlägt entsprechend durch, und Geldmarkteffekte überlagern die Prämie. Die Grenze von einem Jahr ist vorab festgelegt und nicht aus den Daten gewählt.
- **Rundung:** Mit wie vielen Nachkommastellen die Spalte „Rendite“ veröffentlicht wird, prüft #104 und nennt es im Report. Bei Werten von wenigen Basispunkten ist das für die Deutung wesentlich.
- **Art der Aussage:** deskriptiv. Die Auswertung trennt die Prämie nicht in Ursachen (grüne Präferenz, Liquidität, sicherer Hafen, Nutzung als Sicherheit) und behauptet keine Kausalität.

Grüne Bundeswertpapiere seit 2020 (umlaufende Papiere laut Finanzagentur, Abruf 04.12.2026; die fällige Bobl/g 2025 aus der Recherche vom 03.12.2026, Kupon und Fälligkeit prüft #104 an den Monatsdateien):

| Papier | ISIN | Kupon | Fälligkeit |
|---|---|---:|---|
| Bobl/g 2025 (fällig) | DE0001030716 | 0,00 % | 10.10.2025 |
| Bobl/g 2027 | DE0001030740 | 1,30 % | 15.10.2027 |
| Bobl/g 2029 | DE000BU35025 | 2,10 % | 12.04.2029 |
| Bund/g 2030 | DE0001030708 | 0,00 % | 15.08.2030 |
| Bund/g 2031 | DE0001030732 | 0,00 % | 15.08.2031 |
| Bund/g 2033 | DE000BU3Z005 | 2,30 % | 15.02.2033 |
| Bund/g 2035 | DE000BU3Z047 | 2,50 % | 15.02.2035 |
| Bund/g 2041 | DE000BU3F007 | 2,60 % | 15.05.2041 |
| Bund/g 2050 | DE0001030724 | 0,00 % | 15.08.2050 |
| Bund/g 2053 | DE0001030757 | 1,80 % | 15.08.2053 |

**R3 – Keine weiteren Risikoreihen in Version 0.1**

VaR, ES, Backtest und Modellvergleich bleiben bei den drei Reihen aus der Tabelle „Ausgewählte Datenreihen“. Das Paar 2050 wäre eine geeignete zweite grüne Risikoreihe: Nullkupon wie das Paar 2030, rund 1.390 Tagesrenditen und mit rund 24 Jahren Restlaufzeit ein ganz anderes Zinsrisiko. Nach Abschluss von M2 wurde entschieden, es nicht in Version 0.1 aufzunehmen (04.12.2026, Issue #127). Kuponpaare kommen als Risikoreihen nicht in Frage: Sie bräuchten eine Kuponbehandlung, und die meisten haben weniger als 1.000 Tagesrenditen (K.o.-Kriterium 4 des Spikes zu Issue #92).

### Betrachtete Alternativen

| Alternative | Bewertung |
|---|---|
| Grüne Prämie nur für das Paar 2030 (bisherige E4) | Abgelehnt. Ein einzelnes Paar mit Werten von wenigen Basispunkten trägt keine belastbare Aussage. Die Daten der übrigen Paare liegen in denselben Dateien bereits vor. |
| Paar 2050 als zweite Risikoreihe in Version 0.1 | Für Version 0.1 abgelehnt (04.12.2026, Issue #127). Im Backtest zeigen grüne Anleihe 2030 und Zwilling fast dasselbe Marktrisiko; eine zweite grüne Reihe brächte vor allem eine andere Duration, aber keine neue Aussage zum Unterschied zwischen grün und konventionell. Der Aufwand für Datensatz, Reports, Tests und ADR-Zahlen vor dem Release wiegt schwerer. |
| Kuponpaare als Risikoreihen | Abgelehnt. Kuponbehandlung (Stückzinsen, Kupontermine) und meist weniger als 1.000 Tagesrenditen. |
| Neue Quellen (Zwillingsanleihen anderer Staaten, EU-Green-Bonds, CO2-Preis) | Für Version 0.1 abgelehnt. Jede neue Quelle braucht eine eigene Prüfung der Nutzungsbedingungen; der CO2-Preis stammt nicht von einer Zentralbank (K.o.-Kriterium 1). |
| Rendite der Nullkuponpaare aus dem Kurs berechnen statt Spalte „Rendite“ | Für Version 0.1 nicht umgesetzt. Genauer, aber nur für vier Paare möglich; eine einheitliche Messung über alle Paare hat Vorrang. |
| Alle Tage einschließlich Restlaufzeit unter einem Jahr | Abgelehnt. Kurz vor der Fälligkeit überlagern Rundung und Geldmarkteffekte die Prämie. |
| Differenz konventionell minus grün | Nicht gewählt. Beide Richtungen sind gleichwertig; festgelegt wird eine, damit das Vorzeichen in Code, Report und README übereinstimmt. Mit grün minus konventionell ist eine grüne Prämie negativ. |

### Konsequenzen

**Positiv**

- Der Klimabefund des Projekts stützt sich auf alle grünen Bundeswertpapiere statt auf ein Paar und deckt Restlaufzeiten von wenigen bis rund 27 Jahren ab.
- Die Rollen machen sichtbar, welche Aussage welche Datenbasis hat. Grenzen wie die geringe Teststärke des Anleihepaars werden ehrlich benannt, statt sie zu überdecken.
- Es kommt keine neue Quelle hinzu; die Lizenzlage aus diesem ADR bleibt unverändert.

**Negativ und Grenzen**

- Die grüne Prämie bleibt deskriptiv. Liquidität, sicherer Hafen und Nutzung als Sicherheit sind in der Differenz enthalten und werden nicht herausgerechnet.
- Neuere Paare haben eine kurze Historie; ihre Kennzahlen beruhen auf wenigen hundert Tagen.
- Die Zuordnungsliste muss bei jedem neuen grünen Papier gepflegt werden.
- Die Teststärke des Anleihepaars auf dem 99-%-Niveau bleibt gering. Das ist eine Eigenschaft des Marktes, keine Lücke der Datenauswahl.

### Folgeänderungen

- **E4:** Hinweis auf diese Ergänzung.
- **Offene Punkte:** Paar 2050 als zweite grüne Risikoreihe.
- **Issues (außerhalb dieses Pull Requests):** #104 wird auf alle Zwillingspaare erweitert; #94, #49 und #52 nennen die Rollen der Reihen.

## Ergänzung vom 15.12.2026 (Issue #104): Umsetzung der grünen Prämie

### Kontext

Die Ergänzung R2 vom 03.12.2026 hatte für die Berechnung der grünen Prämie noch drei Punkte offengelassen: die ISINs der konventionellen Zwillingsanleihen, die Verfügbarkeit der Fälligkeit in den Monatsdateien und die tatsächlich verfügbare Genauigkeit der Renditewerte. Insbesondere stand die Verwendung der Fälligkeit noch unter dem Vorbehalt, dass die jeweilige Monatsdatei sie enthält.

Zur Klärung wurde am 15.12.2026 ein Prüfskript über alle 75 verfügbaren Monatsdateien ausgeführt. Damit wurden die Zuordnung der grünen Anleihen zu ihren Zwillingen, die Verfügbarkeit der Stammdaten und die Genauigkeit der Renditewerte über den gesamten Datenbestand geprüft.

### Befunde

Die Fälligkeit ist in allen Monatsdateien vorhanden und lesbar. Bis einschließlich Juni 2026 liegt sie als Text vor, ab Juli 2026 als Datumswert. Der Wechsel des Zelltyps verhindert die Verwendung nicht.

Die Zwillingspaare lassen sich anhand von gleichem Kupon und gleicher Fälligkeit bestimmen. Die Bezeichnung allein ist dafür nicht ausreichend: „Bund 21 Green“ wird beispielsweise sowohl für das Paar 2031 als auch für das Paar 2050 verwendet. Die festgelegte Zuordnung der Paare wird deshalb über die ISINs dokumentiert.

Kupon und Fälligkeit aller zehn grünen Papiere stimmen mit der Tabelle in R2 überein. Bei keinem der 20 verwendeten Papiere gibt es eine Lücke zwischen der ersten und der letzten Notierung. Die Bobl/g 2025 ist bis einschließlich 07.10.2025 enthalten.

Die Rendite wird im Tabellenblatt mit dem Zellformat 0.00 in Prozent angezeigt. Die Anzeige ist damit auf zwei Nachkommastellen in Prozent beziehungsweise auf ganze Basispunkte gerundet. Die gespeicherten Werte enthalten jedoch meist sechs oder mehr Nachkommastellen. Für die Berechnung steht damit eine höhere Genauigkeit zur Verfügung, als die Tabellenanzeige erkennen lässt.

Bei der Prüfung wurde außerdem ein Fehler in den Quelldaten festgestellt: Am 13.07.2026 sind bei mehreren Anleihepaaren Werte zwischen den Zeilen des grünen Papiers und seines konventionellen Zwillings vertauscht. Ein vergleichbarer Fehler tritt bei der Bobl/g 2025 am 30.04.2025 auf. Betroffen sind jeweils unter anderem die Renditewerte. Der Fehler wirkt sich auch auf die Tagesrenditen des Anleihepaars 2030 aus.

### Entscheidung

Die Zuordnung der grünen Bundeswertpapiere zu ihren konventionellen Zwillingen wird zentral in `quellen/gruene_zwillinge.toml` gepflegt. Die Zwillingspaare werden anhand von Kupon und Fälligkeit bestimmt; die festgelegte Zuordnung wird über die ISINs dokumentiert. Die Bezeichnung eines Wertpapiers ist kein eindeutiger Identifikator.

Beim Einlesen werden die Zuordnungen gegen die Tagesdaten geprüft. Für beide Papiere eines Paars müssen die erwarteten Datensätze vorhanden und eindeutig sein. Kupon und Fälligkeit müssen übereinstimmen. Die Fälligkeit wird unabhängig davon verarbeitet, ob sie in der Quelldatei als Text oder als Datum gespeichert ist. Eine fehlende oder widersprüchliche Zuordnung führt zu einem Fehler; das Skript bricht in diesem Fall ab.

In die Auswertung gehen die gespeicherten Renditewerte ein, nicht die auf ganze Basispunkte gerundete Anzeige. Die Berechnung erfolgt damit mit der verfügbaren Quelldatengenauigkeit.

Ein Beobachtungstag wird aus den Kennzahlen ausgeschlossen, wenn er nach dem Datum liegt, das sich aus der Fälligkeit abzüglich eines Kalenderjahres ergibt. Bei genau einem Jahr Restlaufzeit bleibt der Tag eingeschlossen. Die betroffenen Tage werden weiterhin gezählt, im Report ausgewiesen und im Zeitverlauf grau dargestellt. Sie gehen lediglich nicht in die Kennzahlen ein. Die Grenze wird einheitlich auf alle Paare angewendet.

Der erkannte Quellenfehler wird in Issue #104 dokumentiert, aber nicht durch eine manuelle Änderung der Quelldateien behoben. Die Quelldateien bleiben unverändert. Die Korrektur erfolgt separat in Issue #138 beim Einlesen anhand einer dokumentierten Liste bekannter Fehler. Bis zu dieser Korrektur können einzelne Tageswerte und Extremwerte durch vertauschte Werte zwischen grünem Papier und Zwilling verfälscht sein.

### Konsequenzen

Die zentrale ISIN-Zuordnung macht die Paarbildung reproduzierbar und verhindert, dass gleichlautende oder uneindeutige Bezeichnungen zu falschen Zuordnungen führen. Die Prüfung beim Einlesen erkennt fehlende, doppelte oder in ihren Stammdaten widersprüchliche Paare und bricht bei solchen Fehlern ab. Der Vorbehalt zur Fälligkeit ist überholt, siehe Ergänzung vom 15.12.2026. Die Verwendung der gespeicherten Renditewerte vermeidet zusätzliche Rundungsfehler durch die formatierte Tabellenanzeige.

Die Ein-Jahres-Grenze wird ausschließlich bei der Berechnung der Kennzahlen angewendet. Die ausgeschlossenen Tage bleiben im Report und im Zeitverlauf sichtbar. Die Lösung erfordert die Pflege der Zuordnungstabelle und der dokumentierten Fehlerliste. Solange die Korrektur aus Issue #138 noch nicht umgesetzt ist, können insbesondere einzelne Tageswerte und Extremwerte durch vertauschte Werte zwischen grünem Papier und Zwilling verfälscht sein.

### Folgeänderungen

Der in R2 vom 03.12.2026 formulierte Vorbehalt zur Verfügbarkeit der Fälligkeit ist überholt: Die Prüfung über alle 75 Monatsdateien hat bestätigt, dass die Fälligkeit durchgehend vorhanden und lesbar ist.

Die Korrektur der bekannten Quellenfehler bleibt als Folgearbeit in Issue #138 offen.

## Ergänzung vom 16.12.2026 (Issue #138): Vertauschte Werte in der Quelle

### Kontext

Bei der Auswertung der grünen Prämie (Issue #104) fiel auf, dass mehrere Paare ihr Maximum am selben Tag, dem 13.07.2026, erreichen und die Prämie an diesem Tag mit fast gleichem Betrag das Vorzeichen wechselt. Die Ergänzung vom 15.12.2026 hat den Fehler benannt und die Korrektur an dieses Issue verwiesen. Sie nannte außerdem die Bobl/g 2025 am 30.04.2025 als vergleichbaren Fall; diese Angabe stammte aus einer Suche über die Prämie und war nicht am Volumen geprüft.

### Befunde

Am 16.12.2026 wurden alle 75 Monatsdateien mit allen 139 ISINs geprüft. Kriterium: Das Emissionsvolumen einer Zeile weicht an genau einem Handelstag vom Vortag ab, am Folgetag gilt wieder das Volumen des Vortags, und das abweichende Volumen entspricht dem üblichen Volumen einer anderen ISIN im selben Blatt. Eine echte Aufstockung bleibt dagegen bestehen und wird nicht gemeldet.

- **Fünf Vertauschungen, alle im Blatt vom 13.07.2026 (Datei 2026-07):** Bobl/g 2027, Bund/g 2030, 2031, 2050 und 2053, jeweils mit ihrem Zwilling. Vertauscht sind Emissionsvolumen, Kurs, Kurs plus Stückzinsen und Rendite; ISIN, Kupon, Bezeichnung und Fälligkeit stehen richtig. Bei allen fünf Paaren kippt das Vorzeichen der Differenz von Kurs, Kurs plus Stückzinsen und Rendite nur an diesem Tag.
- **Richtigstellung zur Ergänzung vom 15.12.2026:** Bei der Bobl/g 2025 am 30.04.2025 liegt keine Vertauschung vor. Das Volumen ist unverändert (8,5 und 27,5 Mrd. EUR), und an jedem Tag passt die Rendite zum Kurs. Die schwankende Prämie entsteht durch die Kursrundung bei rund fünf Monaten Restlaufzeit: Ein Kursunterschied von 0,005 entspricht dort etwa einem Basispunkt Rendite. Der Tag liegt unterhalb der Ein-Jahres-Grenze und geht nicht in die Kennzahlen ein.
- **Nebenbefund:** Bei DE000BU25018 steht am 23.10.2023 ein Volumen von 22 statt 26 Mrd. EUR, ohne Partner. Kurs und Rendite sind davon nicht betroffen.

### Entscheidung

- Der Einleser liest das Emissionsvolumen in beiden Dateiaufbauten mit (Spalte `volume`, Mrd. EUR).
- Bekannte Vertauschungen stehen in der Liste `VALUE_SWAPS` im Einleser: je Blatt die beiden ISINs mit ihren richtigen Volumen. Der Einleser tauscht Emissionsvolumen, Kurs, Kurs plus Stückzinsen und Rendite nur zurück, wenn das Blatt genau diese Volumen vertauscht zeigt. Zeigt es etwas anderes oder fehlt ein Partner, bricht er mit einem Fehler ab. Wird nur eine ISIN eines gelisteten Paars angefragt, liest er den Partner trotzdem.
- Die Quelldateien bleiben unverändert. Die Prüfsummen der Adressliste gelten weiter.
- Der Einleser erkennt Vertauschungen nicht selbst. Eine automatische Korrektur würde Daten ohne Prüfung verändern und könnte echte Marktbewegungen oder Aufstockungen falsch behandeln. Die Suche bleibt ein einmaliges Prüfskript; gefundene Fälle werden nach Sichtprüfung in die Liste aufgenommen, wie bei `SHEET_NAME_CORRECTIONS`.
- Der Nebenbefund bei DE000BU25018 wird nicht korrigiert. Das Volumen wird nicht ausgewertet, und weitere Plausibilitätsprüfungen der Quelle sind nicht Teil dieses Issues.

### Konsequenzen

- Betroffen sind die Tagesrenditen des Anleihepaars 2030 am 13. und 14.07.2026. Baseline-Report und der M2-Teil des Backtest-Reports bleiben in allen Kennzahlen unverändert. Im Modellvergleich ändern sich QLIKE-Werte in der vierten Nachkommastelle sowie der VaR-Backtest von GARCH bei 95 % für die grüne Anleihe (30 statt jetzt 31 Überschreitungen); keine Testentscheidung ändert sich.
- Bei der grünen Prämie ändern sich vor allem die Maxima der fünf Paare. Bei 2050 und 2053 ist die Prämie nach der Korrektur an jedem ausgewerteten Tag negativ.
- Die Liste muss gepflegt werden. Kommt ein neuer Monat hinzu, wird das Prüfskript erneut ausgeführt. Ändert die Bundesbank eine Datei, fällt das an der Prüfsumme auf.

### Folgeänderungen

- **Ergänzung vom 15.12.2026:** Die dort als offen genannte Korrektur ist mit dieser Ergänzung umgesetzt. Die Angabe zur Bobl/g 2025 ist oben richtiggestellt.
- **Offene Punkte:** Eintrag zu Issue #138 auf erledigt gesetzt.

## Quellen

Abgerufen am 01.12.2026. Fundstellen mit Abschnitten stehen in der Spike-Notiz.

- iShares: Impressum / Rechtliche Hinweise (Fassung für Privatanleger), Abschnitte „Inhalt und Benutzung dieser Website“ und „Rechte an geistigem Eigentum“, https://www.ishares.com/de/privatanleger/de/nutzungsbedingungen
- EZB: Policy regarding the reuse of ESCB statistics, https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html
- EZB: Disclaimer & copyright, https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html
- EZB: Euro area yield curves, technical notes, https://www.ecb.europa.eu/stats/financial_markets_and_interest_rates/euro_area_yield_curves/shared/pdf/technical_notes.pdf
- Deutsche Bundesbank: Nutzungsbedingungen für den allgemeinen Gebrauch der Website, Abschnitt 4.1, https://www.bundesbank.de/de/startseite/benutzerhinweise/nutzungsbedingungen-fuer-den-allgemeinen-gebrauch-der-website-763554
- Deutsche Bundesbank: Kurse und Renditen börsennotierter Bundeswertpapiere, https://www.bundesbank.de/dynamic/action/de/service/bundeswertpapiere/kurse-und-renditen/810554/kurse-und-renditen-boersennotierter-bundeswertpapiere
- Deutsche Bundesbank: SDMX Web Service, https://www.bundesbank.de/de/statistiken/zeitreihen-datenbanken/hilfe-zu-sdmx-webservice/webservice-schnittstelle-daten
- Deutsche Bundesbank: Tägliche Zinsstruktur für börsennotierte Bundeswertpapiere, https://www.bundesbank.de/de/statistiken/geld-und-kapitalmaerkte/zinssaetze-und-renditen/taegliche-zinsstruktur-fuer-boersennotierte-bundeswertpapiere-650724
- Deutsche Bundesbank: Monatsbericht Oktober 1997, „Schätzung von Zinsstrukturkurven“, S. 61 ff.
- Schich, S. T. (1997): Schätzung der deutschen Zinsstrukturkurve. Diskussionspapier 4/97, Volkswirtschaftliche Forschungsgruppe der Deutschen Bundesbank, https://bundesbank.de/resource/blob/615948/88f90681aa67f3c9b036cd0ba0e0ec66/472B63F073F071307366337C94F8C870/1997-10-01-dkp-04-data.pdf
- Deutsche Bundesbank: Kapitalmarktstatistik, „Tägliche Zinsstruktur am Rentenmarkt – Schätzwerte“, Stand 27.11.2026 (Zinssätze und Svensson-Parameter für den 23. bis 27.11.2026), abgerufen am 01.12.2026, https://www.bundesbank.de/resource/blob/650724/8bb28032f9edbfc466f5b531c10488f0/472B63F073F071307366337C94F8C870/zsbwp-data.pdf
- Deutsche Bundesbank: Erläuterungen zur Statistischen Fachreihe Kapitalmarktkennzahlen, Abschnitt Zinsstrukturdaten, https://www.bundesbank.de/resource/blob/804068/612c8500981eb11f9d2c04acb3da4f4a/mL/erlaeuterungen-data.pdf
- Projektintern: [`docs/spike-veroeffentlichung/README.md`](../spike-veroeffentlichung/README.md), PR #98

Für die Ergänzung vom 03.12.2026, abgerufen am 03.12. und 04.12.2026:

- Deutsche Finanzagentur: Umlaufende Grüne Bundeswertpapiere, https://www.deutsche-finanzagentur.de/bundeswertpapiere/bundeswertpapierarten/gruene-bundeswertpapiere/umlaufvolumen-handel
- Deutsche Finanzagentur: Rahmenwerk für Grüne Bundeswertpapiere 2026, Tabelle 1 (Erstemissionen), https://www.deutsche-finanzagentur.de/fileadmin/user_upload/Institutionelle-investoren/green/GreenBondFramework_Germany_2026_DE.pdf
- IMF Working Paper 2023/080: How Large is the Sovereign Greenium?, Tabelle 1, https://www.imf.org/-/media/files/publications/wp/2023/english/wpiea2023080-print-pdf.pdf
- D'Amico, S., Klausmann, J., Pancost, N. A.: The Benchmark Greenium, Journal of Financial Economics, https://afajof.org/management/viewp.php?n=103740
