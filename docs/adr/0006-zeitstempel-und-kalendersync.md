# ADR-0006: Zeitstempel, Handelskalender und Periodenaggregation

- **Status:** teilweise ersetzt durch ADR-0010
- **Datum:** 2026-11-24
- **Bezug:** Issue #37
- **Konkretisiert:** ADR-0002 (offener Punkt Zeitstempel- und Kalenderkonvention)
- **Ändert teilweise:** ADR-0004
- **Geändert:** 2026-11-27 (Issue #39), 2026-11-27 (Issue #45), 2026-11-29 (Issue #38), 2026-12-01 (Status, ADR-0010), 2026-12-03 (Issue #103, Werte aus iShares-Daten ohne Zahlen)
- **Hinweis:** Die Regeln zum iShares-Export (Wachstumsblatt, Füllzeilen, Änderung vom 25.11.2026) und zur Umrechnung in EUR sind durch ADR-0010 gegenstandslos. Die allgemeinen Regeln zu Zeitstempeln, Handelskalender und Periodenaggregation gelten weiter.

## Kontext

Die ausgewählten Datenquellen verwenden unterschiedliche Frequenzen und Zeitstempelkonventionen:

- **iShares-Zielreihen:** tägliche Gesamtertragswerte aus den iShares-Exporten, insbesondere aus den Tabellenblättern „Historical NAVs“ und „Growth of Hypothetical 10,000“.
- **EZB-Zinsreihe (YC 5 Jahre AAA):** tägliche Beobachtungen an Arbeitstagen. Sie geht als Zinsfaktor in die monatliche Regression ein.
- **EZB CSEC:** monatliche Beobachtungen zum Bestand grüner Schuldtitel. Die Reihe dient ausschließlich als Kontextgröße.
- **EZB SHSS:** quartalsweise Beobachtungen grüner Schuldtitel bei Investmentfonds. Auch diese Reihe dient ausschließlich als Kontextgröße.
- **EZB-Wechselkursreihe (EXR):** tägliche Referenzkurse an TARGET-Arbeitstagen. Sie wird für die Umrechnung der Infrastrukturreihe von USD in EUR benötigt (Issues #39 und #44).

Die offiziellen iShares-Fondseiten weisen die Performance auf Basis des Nettoinventarwerts (NAV) aus. Die Gesamtertragsberechnung berücksichtigt reinvestierte Bruttoerträge. Damit handelt es sich bei den ausgewählten Reihen um NAV-basierte Gesamtertragswerte und nicht um Börsenschlusskurse. Die Fondseiten verwenden außerdem Stichtagsangaben („as of“). Die Zuordnung des Datums im Wachstumsblatt zum Bewertungsdatum des Fonds wurde anhand der Tagesrenditen aus dem Wachstumsblatt und der NAV-Renditen geprüft. Die Ergebnisse und die daraus abgeleitete Einleseregel sind unter „Änderung vom 25.11.2026“ dokumentiert.

Der EZB-Client bildet Monats- und Quartalsperioden derzeit auf den jeweils ersten Kalendertag ab (`ecb_client.py`). ADR-0004 hält diese Konvention ebenfalls fest. Für die Auswertung werden jedoch Periodenendzeitpunkte benötigt: Monatswerte sollen dem Monatsende, Quartalswerte dem Quartalsende und Jahreswerte dem Jahresende zugeordnet werden.

Zusätzlich müssen die unterschiedlichen Beobachtungskalender berücksichtigt werden. Insbesondere können die Bewertungstage der iShares-Infrastrukturreihe und die TARGET-Arbeitstage der EZB-Wechselkursreihe voneinander abweichen. Eine tägliche Umrechnung der Infrastrukturreihe von USD in EUR setzt daher eine eindeutige Synchronisierung voraus.

Die monatliche Aggregation muss außerdem verhindern, dass deutlich veraltete Beobachtungen als Monatswerte verwendet werden. Gleichzeitig soll die Regel ohne einen gesonderten Beobachtungskalender je Datenreihe implementierbar und testbar sein.

## Entscheidung

### Zeitstempel und tägliche Beobachtungen

Es gelten folgende Konventionen:

1. **Tägliche Beobachtungen:** Das Datum einer täglichen Beobachtung bleibt das von der jeweiligen Datenquelle gelieferte Beobachtungsdatum. Es wird nicht auf einen anderen Kalendertag verschoben.
2. **iShares-Fondswerte:** Die ausgewählten Reihen werden als NAV-basierte Gesamtertragswerte mit reinvestierten Bruttoerträgen behandelt. Die Datumswerte des Exports werden unverändert übernommen. Eine Zeitzonenumrechnung findet nicht statt. Das Datum im Wachstumsblatt des iShares-Exports entspricht dem Bewertungsdatum des Fonds.
3. **Tägliche EZB-Beobachtungen:** YC und EXR behalten ihr jeweiliges EZB-Beobachtungsdatum. Es erfolgt keine Verschiebung auf den ersten oder letzten Kalendertag eines Monats.
4. **Keine künstlichen Beobachtungen:** Wochenenden und Feiertage erzeugen keine zusätzlichen täglichen Werte. Es werden weder fehlende Werte fortgeschrieben noch interpoliert. Für die iShares-Wachstumsblätter wird eine Zeile nur dann als Füllzeile entfernt, wenn ihr Datum nicht im NAV-Blatt vorkommt und ihr Wert zugleich dem Wert der Vorzeile entspricht. Die vollständige Einleseregel und ihre Grenzen sind unter „Änderung vom 25.11.2026“ dokumentiert.

Die beiden ETF-Reihen werden für ihre jeweiligen täglichen Risikokennzahlen unabhängig voneinander ausgewertet. Es wird keine gemeinsame Handelstage-Schnittmenge zwischen GRON und Infrastruktur gebildet, da die Reihen keine Vergleichspaare mehr darstellen (ADR-0005).

Eine Synchronisierung ist dagegen für die Umrechnung der täglichen Infrastrukturwerte von USD in EUR erforderlich:

- Verwendet werden nur Tage, für die sowohl ein Fondsbewertungswert als auch ein EZB-Referenzkurs (EXR) vorliegen.
- Die Umrechnung erfolgt anhand des für dasselbe Datum vorliegenden Referenzkurses.
- Fehlt auf einer Seite eine Beobachtung, wird für diesen Tag kein umgerechneter EUR-Wert erzeugt.
- Es wird weder ein Wechselkurs noch ein Fondswert aus einem vorherigen Tag fortgeschrieben.

Dadurch kann die tägliche EUR-Stichprobe der Infrastrukturreihe kleiner sein als die ursprüngliche USD-Stichprobe. Der EZB-Referenzkurs wird gegen 14:10 Uhr festgestellt und ungefähr um 16:00 Uhr veröffentlicht. Das Kalenderdatum allein garantiert daher nicht, dass Fondsbewertungswert und Wechselkurs zum selben Informationszeitpunkt verfügbar waren. Die zeitliche Verfügbarkeit und die Vermeidung von Look-ahead-Bias regelt [ADR-0008](0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md). Die konkrete Umrechnungskonvention und die Behandlung der Wechselkursverfügbarkeit wurden in [ADR-0007](0007-berechnungswaehrung-und-wechselkursrisiko.md) festgelegt; die technische Umsetzung erfolgte in Issue #44.

**Negativ entschieden:**

- Keine Synchronisierung der beiden ETF-Reihen untereinander.
- Kein Forward-Fill und keine Interpolation für fehlende tägliche Beobachtungen.
- Keine Umrechnung der Fondsbewertungsdaten auf Börsenzeitzonen oder Börsenschlusszeiten.
- Keine Verwendung eines Wechselkurses von einem anderen Kalendertag für die tägliche USD/EUR-Umrechnung.
- Keine Annahme, dass ein identisches Kalenderdatum automatisch eine identische zeitliche Informationsverfügbarkeit bedeutet.

### Periodenenden und Monatsaggregation

Für niedrigere Frequenzen wird der Zeitstempel auf das Ende der jeweiligen Berichtsperiode gesetzt:

| Quellfrequenz | Zeitstempel |
|---|---|
| Täglich (D) | Unverändertes Beobachtungsdatum |
| Monatlich (M) | Letzter Kalendertag des Monats |
| Quartalsweise (Q) | Letzter Kalendertag des Quartals |
| Jährlich (A) | 31.12. des Jahres |

Dabei ist zwischen dem Zeitstempel einer EZB-Berichtsperiode und dem Veröffentlichungsdatum zu unterscheiden. Die Zuordnung zum Periodenende sagt nicht aus, dass der Wert bereits an diesem Tag veröffentlicht oder verfügbar war. Diese Frage regelt [ADR-0008](0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md).

Für die monatliche Aggregation der täglichen ETF- und YC-Reihen gilt:

- Maßgeblich ist der früheste zulässige Tag: Monatsende minus sieben Kalendertage (bei Monatsende 30.11. der 23.11.). Eine Beobachtung vom 23.11. ist gültig, eine vom 22.11. nicht.
- Die Grenze bezieht sich auf Kalendertage, nicht auf die Anzahl planmäßiger Beobachtungstage. Ein eigener Handels- oder Beobachtungskalender je Datenreihe ist für diese Prüfung nicht erforderlich.
- Es erfolgt keine Fortschreibung eines älteren Werts und keine Interpolation.
- Die Monatswerte erhalten als Zeitstempel den letzten Kalendertag des Monats, unabhängig davon, auf welchen tatsächlichen Beobachtungstag der verwendete Wert fällt.

Damit wird beispielsweise ein letzter gültiger Beobachtungswert vom 12.11.2026 für November als fehlend behandelt, weil er mehr als sieben Kalendertage vor dem Monatsende liegt.

Die Regel gilt sowohl für die monatliche Aggregation der ETF-Gesamterträge als auch für die tägliche YC-Zinsreihe. Die monatlichen ETF-Renditen werden aus den gültigen Monatsendwerten berechnet. Für den Zinsfaktor wird die Veränderung des Zinsniveaus verwendet, nicht eine ETF-artige Rendite.

Eine Monatsrendite beziehungsweise Zinsänderung wird nur gebildet, wenn die Monatsendwerte zweier unmittelbar benachbarter Kalendermonate gültig sind. Fehlt einer der beiden Monatsendwerte, ist auch die Rendite beziehungsweise Zinsänderung für diesen Monat fehlend. Es darf insbesondere keine Zweimonatsrendite oder Zinsänderung über einen ausgelassenen Monat hinweg als Monatsbeobachtung in die Regression eingehen.

Die in ADR-0005 ausgewiesenen 68 gemeinsamen Monatswerte und 67 daraus berechneten Renditen setzen entsprechend gültige, aufeinanderfolgende Monatsendwerte voraus. Die endgültige Anzahl kann sich nach Anwendung der hier festgelegten Aktualitätsregel und der Behandlung fehlender Werte ändern.

Bereits monatlich vorliegende CSEC-Werte werden dem letzten Kalendertag ihres Berichtsmonats zugeordnet. Für die quartalsweise SHSS-Reihe wird entsprechend der letzte Kalendertag des Berichtsquartals verwendet. Beide Kontextreihen werden nicht künstlich auf tägliche Frequenz hochgerechnet.

Nach der Aggregation werden GRON und YC anhand des Monatsendzeitstempels zusammengeführt. Für die Regression werden nur Monate verwendet, für die beide Reihen einen gültigen Monatswert und die erforderlichen benachbarten Monatsendwerte zur Berechnung der jeweiligen Rendite beziehungsweise Zinsänderung aufweisen. CSEC und SHSS werden nicht als Modelleingänge in diese Zusammenführung aufgenommen.

### Änderung am EZB-Client

Derzeit werden Monats- und Quartalsperioden in `ecb_client.py` auf den ersten Kalendertag abgebildet. Die aktuelle Implementierung verwendet für Quartalsdaten `PeriodIndex.to_timestamp()` ohne Angabe des Periodenendes. Monatsdaten werden mit `pd.to_datetime()` eingelesen und dadurch ebenfalls auf den ersten Kalendertag gesetzt. Tagesdaten behalten ihr tatsächliches Beobachtungsdatum.

Diese Zuordnung wird wie folgt geändert:

- **Tagesdaten (`D`):** `date` bleibt unverändert.
- **Monatsdaten (`M`):** `date` erhält den letzten Kalendertag des jeweiligen Monats.
- **Quartalsdaten (`Q`):** `date` erhält den letzten Kalendertag des jeweiligen Quartals.
- **Jahresdaten (`A`):** `date` erhält den 31.12. des jeweiligen Jahres.

Bei Monats- und Quartalsperioden muss die Umsetzung auf das jeweilige Periodenende erfolgen. Bei Quartalsperioden ist sicherzustellen, dass der Zeitstempel auf den Tagesbeginn normalisiert wird und kein Zeitanteil wie `23:59:59.999999999` verbleibt.

Der bestehende Vertrag `date`/`value` bleibt bestehen. Es ändert sich ausschließlich die Bedeutung beziehungsweise der konkrete Wert des Feldes `date` bei Monats-, Quartals- und Jahresreihen.

Daraus ergeben sich folgende notwendige Anpassungen:

- `_parse_periods()` muss Monats-, Quartals- und Jahresperioden explizit erkennen und auf das jeweilige Periodenende abbilden.
- Tagesdaten werden weiterhin unverändert geparst.
- Tests in `test_ecb_client.py` müssen die Periodenenddaten für Monats-, Quartals- und Jahresreihen erwarten.
- Die Ausgabe von `fetch_demo.py` muss entsprechend aktualisiert werden.

Die Änderung betrifft die Zeitstempelwerte, nicht die Struktur des Rückgabewerts. Die DataFrame-Spalten `date` und `value` bleiben unverändert.

ADR-0004 wird durch diese Entscheidung teilweise geändert. Die dortige Festlegung, Perioden auf ihren ersten Kalendertag abzubilden, gilt für Monats-, Quartals- und Jahresreihen nicht mehr. Der entsprechende Abschnitt erhält einen Hinweis auf ADR-0006.

Für die Implementierung ist ein eigenes Issue #71 angelegt: **„ecb_client: Perioden auf Periodenende abbilden“**. Es gehört zu Meilenstein M1 und muss vor Issues #41 und #51 abgeschlossen sein.

### Änderung vom 25.11.2026 (Issue #42)

#### Befund: Datum im Wachstumsblatt

Die Zuordnung des Datums im Wachstumsblatt zum Bewertungsdatum des Fonds wurde anhand der Tagesrenditen aus dem Wachstumsblatt und der NAV-Renditen überprüft. Dazu wurden die Logrenditen auf gemeinsamen Handelstagen verglichen (1.418 Renditepaare bei GRON, 5.119 bei Global Infrastructure), bei gleichem Datum und mit einem Tag Versatz in beide Richtungen.

Die höchste Korrelation ergibt sich jeweils bei identischem Datum; bei einem Tag Versatz ist kein Zusammenhang erkennbar. Die Werte sind nicht veröffentlicht (ADR-0010, Issue #103). Damit wird das Datum im Wachstumsblatt als Bewertungsdatum des Fonds behandelt.

Die niedrigere Korrelation bei GRON ist plausibel durch die auf zwei Nachkommastellen gerundeten NAV-Werte und Ausschüttungstage erklärbar. An Ausschüttungstagen kann der NAV sinken, obwohl der Gesamtertrag die Ausschüttung berücksichtigt.

Der Hinweistext des iShares-Exports bestätigt die Darstellung auf NIW-Basis und die mögliche Berücksichtigung reinvestierter Bruttoerträge in Fondswährung.

#### Regel für den iShares-Export

Die Einleselogik in `ishares.py` behandelt die Zeilen des Wachstumsblatts wie folgt:

1. **Vor der Auflegung:** Zeilen vor dem ersten Datum im NAV-Blatt werden entfernt. Es handelt sich um Platzhalter mit dem Wert 10.000.
2. **Füllzeilen:** Eine Zeile wird entfernt, wenn beide Bedingungen erfüllt sind:
   - Ihr Datum kommt nicht im NAV-Blatt vor.
   - Ihr Wert wiederholt den Wert der Vorzeile.
3. **Nur Indexwert:** Zeilen ohne Datum und ohne Fondswert werden übersprungen. Sie enthalten ausschließlich einen Indexwert.
4. **Lücken:** Bewertungstage ohne Wert im Wachstumsblatt bleiben fehlend. Es werden keine Werte eingefügt oder aufgefüllt. Die Validierung aus Issue #9 meldet diese Fälle.

Die Regel verhindert, dass künstliche Nullrenditen in die Zeitreihe eingehen und dadurch die Volatilität systematisch unterschätzt wird.

#### Gemessene Auswirkungen

| Kennzahl | GRON | Global Infrastructure |
| --- | ---: | ---: |
| Zeilen mit Datum im Wachstumsblatt | 1.458 | 5.222 |
| Platzhalter vor Auflegung | 2 | 0 |
| Entfernte Füllzeilen | 37 | 100 |
| Zeilen ohne NAV-Datum, aber mit neuem Wert | 0 | 2 |
| Übersprungene Zeilen nur mit Indexwert | 10 | 9 |
| Ergebnis nach Einleseregel | **1.419** | **5.122** |
| Zeitraum | 25.03.2021–12.11.2026 | 20.10.2006–12.11.2026 |

Bei GRON verbleiben sieben Bewertungstage ohne Wachstumswert, bei Global Infrastructure neun. Diese Lücken werden nicht künstlich geschlossen.

Die Standardabweichung der Tagesrenditen sinkt bei Verwendung aller Füllzeilen bei beiden Fonds spürbar (Werte nicht veröffentlicht, ADR-0010). Die Entfernung der Füllzeilen ist daher für die Risikomessung relevant.

#### Grenzen

- Die Regel setzt voraus, dass das NAV-Blatt bis zur Auflegung zurückreicht. Als Plausibilitätsprüfung muss der erste Wert ab Auflegung 10.000 betragen. Diese Prüfung erkennt allerdings nicht jede mögliche Kürzung: Bei GRON beträgt auch der Wert am 26.03.2021 zufällig 10.000.
- Zeilen ohne NAV-Datum, aber mit neuem Wert werden beibehalten. Ob es sich dabei tatsächlich um eine Fondsbewertung handelt, lässt sich anhand der vorliegenden Daten nicht abschließend feststellen. Dies betrifft zwei Zeilen von Global Infrastructure (20.09. und 23.09.2013).
- Es werden nur deutschsprachige Exporte unterstützt. Andere Sprachversionen führen zu einem Fehler, statt möglicherweise Zeilen stillschweigend zu verlieren.
- Bei GRON beträgt der Wert am 26.03.2021 noch 10.000, obwohl sich der NAV bereits geändert hat. Die erste Rendite ist dadurch null. Dieser Sachverhalt bleibt bestehen und wird über Issue #9 gemeldet.

### Änderung vom 27.11.2026 (Issue #45)

Die Sieben-Kalendertage-Regel erkennt einen laufenden Monat nur, wenn seine letzte Beobachtung älter als sieben Tage ist. Bei einer Reihe mit frischen Werten, etwa der Zinsreihe mit einem Wert vom 26.11.2026 bei Datenstand 27.11.2026, würde der unvollständige November sonst als gültiger Monatsendwert zählen.

Ergänzende Regel: Liegt das Monatsende hinter dem Datum des Datenstands, gilt der Monat als unvollständig und fehlt. Das Datum des Datenstands (`as_of`) ist bei der Monatsaggregation ein Pflichtparameter ohne Standardwert, damit Ergebnisse reproduzierbar bleiben (`monthly.month_end_values`).

## Betrachtete Alternativen

| Alternative | Entscheidung | Begründung |
|---|---|---|
| Erster Kalendertag der Periode | Abgelehnt | Passt nicht zur fachlichen Bedeutung der Monats-, Quartals- und Jahreswerte als Periodenwerte am Periodenende. |
| Letzte Beobachtung ohne Altersgrenze | Abgelehnt | Kann bei Datenlücken einen deutlich veralteten Wert als Monatswert ausgeben. |
| Letzte Beobachtung innerhalb der letzten sieben Kalendertage | Angenommen | Eindeutig implementierbar, ohne einen gesonderten Beobachtungskalender je Datenreihe zu benötigen. |
| Forward-Fill | Abgelehnt | Erzeugt künstliche Beobachtungen und verschleiert Datenlücken. |
| Interpolation | Abgelehnt | Erzeugt Werte, die nicht von der Datenquelle beobachtet wurden. |
| Letzter Kalendertag muss ein Beobachtungstag sein | Abgelehnt | Wochenenden und Feiertage würden regelmäßig zu unnötigen fehlenden Monatswerten führen. |
| Synchronisierung aller ETF-Reihen auf gemeinsame Handelstage | Abgelehnt | Die ETFs werden unabhängig ausgewertet; eine gemeinsame tägliche Stichprobe ist fachlich nicht erforderlich. |
| Synchronisierung von Fondsbewertung und EXR für die EUR-Umrechnung | Angenommen | Für die tägliche Umrechnung muss ein Wechselkurs zum jeweiligen Fondsbewertungsdatum vorliegen. |
| Verwendung des letzten verfügbaren EXR-Kurses unabhängig vom Datum | Abgelehnt | Würde Wechselkurse unterschiedlicher Beobachtungstage vermischen und fehlende tägliche Beobachtungen verdecken. |
| Renditeberechnung über nicht benachbarte gültige Monatswerte | Abgelehnt | Würde mehrmonatige Veränderungen fälschlich als Monatsrenditen beziehungsweise monatliche Zinsänderungen in die Regression übernehmen. |
| Alle Zeilen des Wachstumsblatts übernehmen | abgelehnt | 37 bzw. 100 künstliche Nullrenditen; Volatilität spürbar zu niedrig |
| Nur Daten aus dem NAV-Blatt behalten | abgelehnt | Verliert zwei echte Werte (20.09. und 23.09.2013). Zusätzliche NaN-Werte an Wochenend-Quartalsenden würden weitere Renditen verlieren lassen. |
| Nur gleiche Folgewerte entfernen | abgelehnt | Löscht echte Nullrenditen an Bewertungstagen. |
| Alle Zeilen mit is_nav_date liefern und erst später filtern | abgelehnt | Jede nachgelagerte Funktion müsste filtern. Ein vergessener Filter senkt die Volatilität unbemerkt. |
| Kein NAV-Datum und Wert wiederholt | angenommen | Entfernt die Füllzeilen und behält Werte mit Informationsgehalt. |

## Konsequenzen

### Positiv

- Einheitliche und reproduzierbare Zeitstempelkonvention für tägliche, monatliche, quartalsweise und jährliche Reihen.
- Monats-, Quartals- und Jahreswerte werden fachlich nachvollziehbar dem Ende ihrer Berichtsperiode zugeordnet.
- Veraltete Monatswerte werden durch die Sieben-Kalendertage-Grenze als fehlend erkannt.
- Die Aktualitätsprüfung benötigt keinen separaten Beobachtungskalender je Datenreihe.
- Die unabhängige tägliche Auswertung der ETF-Reihen bleibt erhalten.
- Die Synchronisierung für die USD/EUR-Umrechnung ist explizit geregelt.
- Monatsrenditen und Zinsänderungen werden nur aus zwei gültigen benachbarten Monatsendwerten gebildet.
- Die Struktur des EZB-Client-Rückgabewerts bleibt unverändert.

### Negativ und Grenzen

- Die tägliche EUR-Stichprobe der Infrastrukturreihe kann durch die Schnittmenge aus Fondsbewertungstagen und EXR-Tagen kleiner werden.
- Fehlende Beobachtungen können zu fehlenden Monatswerten führen und damit die Stichprobe der monatlichen Regression reduzieren.
- Die Sieben-Kalendertage-Regel berücksichtigt keine individuellen Handelskalender. Sie ist eine Aktualitätsregel und keine Garantie für die fachliche Gleichwertigkeit aller Beobachtungen.
- Die Periodenendzuordnung löst nicht das Problem verspäteter Veröffentlichungen oder nachträglicher Revisionen.
- Die gleiche Datumsangabe garantiert bei Fondsbewertungswert und EZB-Referenzkurs nicht dieselbe zeitliche Verfügbarkeit.
- Die Änderung der `date`-Werte im EZB-Client erfordert Anpassungen an bestehenden Tests und der Demo-Ausgabe.
- Die Grenzen der iShares-Einleseregel betreffen die Plausibilitätsprüfung des ersten NAV-Werts, Zeilen ohne NAV-Datum mit neuem Wert, die Beschränkung auf deutschsprachige Exporte und den unveränderten ersten GRON-Wert von 10.000 am 26.03.2021. Details siehe „Änderung vom 25.11.2026“.

## Offene Punkte

- [X] **Issue #71:** `ecb_client: Perioden auf Periodenende abbilden` – Implementierung der Periodenendzuordnung für M, Q und A einschließlich Anpassung von `test_ecb_client.py` und `fetch_demo.py`; Meilenstein M1, vor #41 und #51.
- [X] **Issue #45:** Monatsaggregation der täglichen Reihen gemäß der Sieben-Kalendertage-Regel implementieren und testen. Die Zusammenführung für die Regression betrifft GRON und YC, nicht CSEC. Testfälle müssen insbesondere Monatsenden mit Wochenenden, Feiertagen, veralteten Beobachtungen und fehlenden Monatswerten abdecken.
- [X] **Issue #39:** Einheitliche Berechnungswährung und Behandlung des Wechselkursrisikos festlegen. Dazu gehört auch die Konvention für die Verfügbarkeit und Verwendung des EZB-Referenzkurses. [ADR-0007](0007-berechnungswaehrung-und-wechselkursrisiko.md)
- [X] **Issue #44:** Infrastrukturreihe mit dem EZB-Referenzkurs (EXR) in EUR umrechnen; dabei die hier festgelegte tägliche Schnittmenge beachten.
- [X] **Issue #38:** Veröffentlichungszeitpunkte, historische Datenvintages und Revisionen berücksichtigen; Look-ahead-Bias vermeiden. [ADR-0008](0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md)
- [ ] **Issue #9:** Datenqualität und fehlende Beobachtungen prüfen; die hier festgelegten Kalender- und Zeitstempelkonventionen bei der Validierung berücksichtigen.
- [ ] **Issue #46:** Transformation des Zinsfaktors für die Regression festlegen; insbesondere Änderung des Zinsniveaus statt ETF-Rendite.
- [x] Quellendokumentation der iShares-Exporte ergänzt. Die Datumssemantik und die Einleseregel für Füllzeilen sind in `QUELLEN.md`, Abschnitt 3a, dokumentiert.