# ADR-0008: Veröffentlichungszeitpunkte, Revisionen und historische Datenstände

- **Status:** angenommen
- **Datum:** 2026-11-28
- **Bezug:** Issue #38
- **Konkretisiert:** [ADR-0002](0002-frequenz-und-etf-stellvertreter.md) (geplantes ADR zu Veröffentlichungszeitpunkten und Revisionen), [ADR-0006](0006-zeitstempel-und-kalendersync.md) (Datenstand `as_of`)

## Kontext

Die verwendeten Datenquellen veröffentlichen ihre Beobachtungen zu unterschiedlichen Zeitpunkten. Außerdem können bereits veröffentlichte Werte nachträglich revidiert werden. Ein heute abgerufener Datenbestand muss deshalb nicht dem Informationsstand entsprechen, der zu einem früheren Zeitpunkt tatsächlich verfügbar war.

Zu unterscheiden sind drei Zeitangaben: das Beobachtungsdatum eines Werts, sein Veröffentlichungszeitpunkt und der Zeitpunkt, zu dem er lokal abgerufen oder exportiert wurde.

Die Bedeutung dieser Unterscheidung hängt vom Anwendungsfall ab:

- **Prognosen und Backtests:** Es dürfen nur Beobachtungen verwendet werden, die zum simulierten Prognosezeitpunkt bereits veröffentlicht waren. Sonst entsteht Look-ahead-Bias. Maßgeblich ist der Veröffentlichungszeitpunkt, nicht der heutige Abrufzeitpunkt.
- **Erklärende Regression:** Die monatliche Zinsregression (ADR-0005) untersucht Zusammenhänge im Nachhinein. Ihre Ergebnisse werden nicht als Prognose verwendet.
- **Deskriptive Kontextanalysen:** CSEC und SHSS dienen nur der Beschreibung und Einordnung (ADR-0005). Beobachtungsdatum und verwendeter Datenstand müssen nachvollziehbar bleiben.

### Veröffentlichungszeitpunkte der Datenquellen

| Datenquelle | Veröffentlichung und bekannte Einschränkungen | Verwendung |
|---|---|---|
| iShares-NAV (GRON und Global Infrastructure) | Bewertungszeitpunkt und Veröffentlichungszeitpunkt sind getrennt zu betrachten; der Veröffentlichungszeitpunkt ist noch nicht verifiziert | Renditereihen beider Backtests |
| EZB EXR (`D.USD.EUR.SP00.A`) | Feststellung gegen 14:10 MEZ/MESZ, Veröffentlichung ungefähr 16:00 MEZ/MESZ an TARGET-Arbeitstagen | Umrechnung der Infrastrukturreihe in EUR (ADR-0007) |
| EZB YC (5 Jahre, AAA) | Veröffentlichung gegen 12:00 MEZ/MESZ an TARGET-Arbeitstagen auf Basis der Schlusskurse des vorherigen Geschäftstags; Verzögerungen oder Verschiebung auf den folgenden TARGET-Arbeitstag möglich | Erklärende Zinsregression; keine Eingabe der Backtests |
| EZB CSEC | ungefähr zehn Arbeitstage nach Ende des Referenzmonats | Deskriptiver Kontext |
| EZB SHSS | Veröffentlichungszeitpunkt noch nicht dokumentiert | Deskriptiver Kontext |

Ein YC-Wert wird damit möglicherweise erst am Folgetag seines Beobachtungsdatums veröffentlicht. Ob `TIME_PERIOD` in der API den Geschäftstag der zugrunde liegenden Schlusskurse oder den Veröffentlichungstag bezeichnet, ist nicht geprüft. Da YC nicht in die Backtests eingeht, betrifft diese Frage die Entscheidung derzeit nicht.

### Revisionen und historische Datenversionen

Die EZB-API bietet den Parameter `updatedAfter`, der seit einem Zeitpunkt hinzugefügte, geänderte oder gelöschte Beobachtungen liefert. Mit `includeHistory=true` sollen laut Dokumentation auch frühere Versionen der Daten zurückgegeben werden. Welche Werte der Parameter akzeptiert und wie weit die Historie reicht, dokumentiert die EZB nicht.

Die Verfügbarkeit wurde am 28.11.2026 für die benötigten Reihen geprüft:

- **CSEC:** Abrufe mit und ohne `includeHistory=true` lieferten für den untersuchten Zeitraum gleich viele Zeilen (jeweils vier einschließlich Kopfzeile), also keine zusätzlichen Versionen.
- **YC:** Der Test ließ sich nicht auswerten; das ECB Data Portal lehnte die Anfrage mit HTTP 400 und einer Sicherheitsmeldung ab.

Für CSEC gibt es zudem einen konkreten Befund: Die Beobachtung für Oktober 2026 war im Spike vom 15.11.2026 als vorläufig (`P`) gekennzeichnet, im Abruf vom 28.11.2026 mit Status `A`. Der frühere Status ließ sich über `includeHistory=true` nicht abrufen. Der Befund belegt, dass sich der Status einer Beobachtung ändern kann und ein späterer Abruf den früheren Stand nicht rekonstruiert. Er belegt nicht, dass die API generell keine historischen Versionen liefert.

Die iShares-Exporte enthalten nur den jeweils aktuellen Datenstand; eine Versionshistorie gibt es nicht.

Zur Implementierung: `ecb_client.fetch` liefert `OBS_STATUS` auf Wunsch mit. `series.load_series` prüft den Status und meldet vorläufige Werte mit einer `ProvisionalValueWarning`; zurückgegeben werden nur `date` und `value`.

## Entscheidung

### E1 – Zeitliche Zuordnung nach Anwendungsfall

Die zeitliche Zuordnung wird nach dem Anwendungsfall festgelegt. Eine pauschale Verzögerung für alle Auswertungen wird nicht eingeführt.

#### Prognosen und Backtests

Die Prognose für Tag $t$ entsteht nach der Veröffentlichung der benötigten Werte für $t-1$ und vor dem Bewertungszeitpunkt von $t$. Es dürfen nur Beobachtungen mit Beobachtungsdatum bis einschließlich $t-1$ verwendet werden; ein Wert mit Datum $t$ geht nicht in die Prognose für $t$ ein. Eine feste Uhrzeit wird nicht festgelegt.

Für historische Backtests wird die Regel anhand der Beobachtungsdaten umgesetzt. Maßgeblich ist, ob ein Wert nach den dokumentierten Veröffentlichungsregeln bis zum Prognosezeitpunkt verfügbar sein konnte, nicht der spätere Abrufzeitpunkt.

Die Regel gilt für beide Backtests:

- **GRON:** Renditen aus den NAV-Werten bis einschließlich $t-1$.
- **Global Infrastructure:** NAV-Werte in USD bis einschließlich $t-1$, je Tag mit dem EXR desselben Tages in EUR umgerechnet (ADR-0007); daraus die Renditen. Der EXR von $t-1$ ist am Nachmittag von $t-1$ veröffentlicht.

YC ist keine Eingabe der Backtests. Der nicht verifizierte Veröffentlichungszeitpunkt der NAV-Werte blockiert die Umsetzung nicht, weil die Regel am Beobachtungsdatum ansetzt. Weitere Datenquellen dürfen erst als Prognoseeingabe verwendet werden, wenn ihre zeitliche Zuordnung festgelegt ist.

#### Erklärende Regression

Für die erklärende Zinsregression wird keine zusätzliche Verzögerung eingeführt. GRON-Monatsrenditen und Zinsänderungen werden nach Beobachtungsmonat gleichzeitig zugeordnet (ADR-0006, Issue #45).

Die Ergebnisse dürfen nicht als zum damaligen Zeitpunkt verfügbare Prognoseinformation gedeutet werden. Soll die Regression später prognostisch genutzt werden, ist die zeitliche Zuordnung neu zu entscheiden.

#### Deskriptive Kontextanalysen

Deskriptive Analysen dürfen den jeweils verwendeten Datenstand nutzen. Beobachtungsdatum und Datenstand werden ausgewiesen; vorläufige Werte und mögliche Revisionen sind bei der Interpretation zu berücksichtigen.

### E2 – Aktueller Datenstand und lokale Snapshots

Es wird mit dem jeweils aktuellen Datenstand der Quellen gearbeitet. Eine Versionshistorie der Anbieter wird nicht vorausgesetzt. Für die Nachvollziehbarkeit werden lokale Snapshots und Vergleiche zweier Abrufe vorgesehen; die Umsetzung ist Gegenstand von Issue #43.

Snapshots halten fest, welcher Datenstand zu welchem Zeitpunkt vorlag. Sie rekonstruieren nicht, welche Werte zu einem historischen Prognosezeitpunkt veröffentlicht waren.

### E3 – Vorläufige Werte bleiben erhalten und werden gemeldet

Vorläufige Werte werden nicht pauschal ausgeschlossen. Ihr Status wird beim Laden geprüft; bei Status ungleich `A` wird eine `ProvisionalValueWarning` ausgegeben. Ob `OBS_STATUS` zusätzlich in den Snapshots gespeichert wird, wird in Issue #43 entschieden.

### E4 – Bedeutung von `as_of`

`as_of` bezeichnet den Datenstand: für EZB-Daten den Abrufzeitpunkt, für iShares-Daten das Exportdatum. `monthly.month_end_values` verwendet `as_of` in diesem Sinn, um unvollständige Monate auszuschließen (ADR-0006, Änderung vom 27.11.2026).

`as_of` ist nicht gleichzusetzen mit dem Beobachtungsdatum, dem Veröffentlichungszeitpunkt einer Beobachtung, dem Bewertungszeitpunkt eines NAV oder dem historischen Informationsstand zu einem früheren Prognosezeitpunkt.

## Betrachtete Alternativen

### E1 – Zeitliche Zuordnung

| Alternative | Bewertung |
|---|---|
| Alle Reihen strikt nach Veröffentlichungszeitpunkt verwenden (bisherige Vorgabe in Issue #10) | Nicht gewählt. Für Backtests geeignet, für erklärende Regression und deskriptive Analysen aber unnötig streng; erfordert Veröffentlichungskalender je Reihe. |
| Feste Uhrzeit als Prognosezeitpunkt (z. B. 08:00 Uhr) | Nicht gewählt. Setzt verifizierte Veröffentlichungszeitpunkte aller Eingaben voraus; der NAV-Zeitpunkt ist nicht belegt. |
| Regel nach Anwendungsfall mit relativem Prognosezeitpunkt | Gewählt. Schließt Look-ahead im Backtest aus und behandelt Regression und Kontext ihrem Zweck entsprechend. |
| Veröffentlichungszeitpunkte nicht berücksichtigen | Nicht gewählt. Führt in Backtests zu Look-ahead-Bias. |

### E2 – Historische Datenstände

| Alternative | Bewertung |
|---|---|
| Versionshistorie der Anbieter (`includeHistory`) | Nicht gewählt. Für die benötigten Reihen nicht nachgewiesen. |
| Aktueller Datenstand mit lokalen Snapshots | Gewählt. Mit den verfügbaren Quellen umsetzbar; Änderungen werden ab dem ersten Snapshot nachvollziehbar. |
| Aktueller Datenstand ohne Snapshots | Nicht gewählt. Spätere Änderungen wären nicht nachvollziehbar. |

### E3 – Vorläufige Werte

| Alternative | Bewertung |
|---|---|
| Behalten und beim Laden melden | Gewählt. Keine Beobachtungen gehen verloren; der vorläufige Charakter bleibt erkennbar. |
| Grundsätzlich ausschließen | Nicht gewählt. Verkürzt die Reihen unnötig, besonders am aktuellen Rand. |
| Ohne Statusprüfung verwenden | Nicht gewählt. Der vorläufige Charakter wäre nicht erkennbar. |

## Konsequenzen

### Positiv

- Beide Backtests haben eine eindeutige, prüfbare Regel gegen Look-ahead-Bias (Issue #13).
- Die Regel hängt nicht an unbelegten Uhrzeiten.
- Erklärende Regression und deskriptive Analysen werden nicht unnötig verzögert.
- Vorläufige Werte bleiben nutzbar und werden gemeldet.
- Der verwendete Datenstand ist über `as_of` gekennzeichnet.

### Negativ und Grenzen

- Der aktuelle Datenstand ist nicht der damalige Informationsstand. Analysen mit revidierten Werten zeigen, was heute bekannt ist, nicht was damals bekannt war.
- `as_of` und lokale Snapshots sichern Datenstände erst ab ihrer Erfassung; frühere Stände sind nicht rekonstruierbar.
- Eine nutzbare Versionshistorie über `includeHistory` ist für die benötigten Reihen nicht nachgewiesen; der YC-Test war nicht auswertbar.
- Der frühere Status der CSEC-Beobachtung für Oktober 2026 ließ sich nicht rekonstruieren.
- `series.load_series` gibt den Status nicht mit zurück.
- Die iShares-Exporte haben keine Versionshistorie; der NAV-Veröffentlichungszeitpunkt ist nicht verifiziert.
- Die Datumssemantik von YC und der Veröffentlichungszeitpunkt von SHSS sind ungeklärt.

### Folgeänderungen in diesem Pull Request

- **ADR-0002:** Verweise auf das geplante ADR zu Issue #38 (Kontext und Offene Punkte) durch ADR-0008 ersetzen.
- **ADR-0006:** Verweise auf Issue #38 (Kontext zur Kalendersynchronisierung, Periodenende, Offene Punkte) durch ADR-0008 ergänzen bzw. abhaken; die Angabe „EXR gegen 14:15 Uhr veröffentlicht“ auf Feststellung 14:10 und Veröffentlichung 16:00 korrigieren.
- **Spike Klimaindikatoren:** Verweise auf das geplante ADR zu Revisionen durch ADR-0008 ersetzen; Status der CSEC-Beobachtung für Oktober 2026 als Stand 15.11.2026 kennzeichnen.
- **ADR-0003:** „Revisionen noch nicht geprüft“ bei YC durch den Verweis auf ADR-0008 ersetzen.

## Offene Punkte

- [x] **Issue #43:** Lokale Snapshots und Vergleich zweier Abrufe umgesetzt (`snapshot.py`, `scripts/snapshot_ecb.py`); `OBS_STATUS` wird mitgespeichert, damit Statusänderungen wie `P` → `A` sichtbar werden.
- [ ] **Issue #10:** Vorgabe „EZB-Reihen nach Veröffentlichungstermin zuordnen“ an E1 anpassen.
- [ ] **Issue #13:** Test, dass die Prognose für $t$ nur Beobachtungen bis $t-1$ verwendet.
- [ ] **NAV-Veröffentlichung:** Veröffentlichungszeitpunkt der iShares-NAV-Werte für GRON und Global Infrastructure anhand der Fondsunterlagen dokumentieren.
- [ ] **YC-Datumssemantik:** Prüfen, ob `TIME_PERIOD` den Geschäftstag der Schlusskurse oder den Veröffentlichungstag bezeichnet. Relevant, sobald YC als Prognoseeingabe genutzt wird.
- [ ] **SHSS:** Veröffentlichungszeitpunkt dokumentieren.

## Quellen

- [ECB Data Portal API – Data](https://data.ecb.europa.eu/help/api/data): `updatedAfter`, `includeHistory`
- [ECB – Euro foreign exchange reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html): Feststellung und Veröffentlichung der Referenzkurse
- [ECB – Euro area yield curves](https://www.ecb.europa.eu/stats/financial_markets_and_interest_rates/euro_area_yield_curves/html/index.en.html): Veröffentlichung gegen 12:00 Uhr, Verschiebungen
- [ECB – Pressemitteilung vom 10.07.2007 zu den Zinskurven](https://www.ecb.europa.eu/press/pr/date/2007/html/pr070710.en.html): Schlusskurse des vorherigen Geschäftstags
- [ECB Data Portal – CSEC](https://data.ecb.europa.eu/data/datasets/CSEC): Veröffentlichung rund zehn Arbeitstage nach Monatsende
- [ADR-0005](0005-monatsfrequenz-und-reihenauswahl.md), [ADR-0006](0006-zeitstempel-und-kalendersync.md), [ADR-0007](0007-berechnungswaehrung-und-wechselkursrisiko.md)