# ADR-0003: Auswahl der Zeitreihen

- **Status:** ersetzt durch ADR-0010
- **Datum:** 2026-11-16
- **Geändert:** 2026-11-19 (siehe Abschnitt 11), 2026-11-29 (Revisionen, ADR-0008), 2026-12-01 (Status, ADR-0010), 2026-12-03 (Issue #103, Werte aus iShares-Daten ohne Zahlen)
- **Hinweis:** Die Auswahl der iShares-Reihen ist durch ADR-0010 ersetzt (Lizenz erlaubt keine Veröffentlichung). Der Inhalt bleibt als Historie erhalten; nur Werte aus iShares-Daten stehen seit Issue #103 ohne Zahlen.
- **Bezug:** Issue #6
- **Zeitaufwand:** 4 von 4 h (Timebox)

## 1. Entscheidungsregeln (VOR der Sichtung bestätigen oder ändern)
Die Werte sind Vorschläge. Jede Änderung hier gilt, danach darf nichts mehr angepasst werden.

| Regel | Vorschlag | Bestätigt/Geändert |
|---|---|---|
| Mindesthistorie Zielreihe (K.-o.) | 5 Jahre | bestätigt |
| Gemeinsame Zielfrequenz | monatlich (Monatsende) | bestätigt |
| Mindestlänge gemeinsamer Zeitraum | 60 Monate; unter 36 Monaten kein Prognosemodell, nur Beschreibung | bestätigt |
| Abrufbarkeit (K.-o.) | per API, Skript oder reproduzierbarem Download, ohne Login | bestätigt|
| Lizenz (K.-o.) | Nutzung im Repo/Skript erlaubt oder Daten werden nicht eingecheckt | bestätigt |
| Varianz (K.-o. für Faktoren) | Anteil 12-Monats-Fenster mit Std = 0 höchstens 0,2 | bestätigt |
| Revisionen | Abweichung zwischen zwei Abrufen dokumentieren, kein K.-o. | bestätigt |

Punkte für Nicht-K.-o.-Kriterien (1 = schwach, 3 = stark): Themenpassung, Lückenanteil, Frequenz-Passung, Aufwand der Anbindung.

## 2. Rückfallregeln (VORHER festlegen, damit unter Zeitdruck nicht improvisiert wird)
1. **Keine Zielreihe mit mind. 5 Jahren frei verfügbar:** Zielreihe mit längster Historie nehmen, Prognoseteil im Projekt als "Demonstration" kennzeichnen und die Grenze im README nennen.
2. **Gemeinsamer Zeitraum unter 36 Monaten wegen eines Umweltfaktors:** diesen Faktor als beschreibende Zusatzreihe führen, nicht als Modelleingang.
3. **Keine freie Infrastruktur-Reihe:** Projektumfang auf Green Bonds eingrenzen. Infrastruktur als Erweiterung im README nennen.
4. **Greenium nicht frei abbildbar:** Optionen aus QUELLEN.md Abschnitt 4 abwägen. Standard: streichen und im README begründen, Umweltfaktoren = ECB-Klimaindikatoren.
5. **Zinsreihe:** Laufzeit nach Duration der Zielreihe wählen; bei Unklarheit 10 Jahre AAA als Standard.

## 3. Longlist
Aus `kandidaten.csv` übernehmen (id, Rolle, Quelle).
 
| id | Rolle | Quelle/Key |
|---|---|---|
| zins_10y_aaa | Zins | ECB YC, B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y |
| zins_5y_aaa | Zins | ECB YC, ...SR_5Y |
| zins_10y_alle | Zins | ECB YC, B.U2.EUR.4F.G_N_C.SV_C_YM.SR_10Y |
| zins_spread_10y_3m | Zins | ECB YC, ...SRS_10Y_3M |
| umwelt_csec_netto | Umweltfaktor | ECB CSEC, M.N.U2.W0.S1.S1.N.L.F.F3.T._Z.EUR._T.F.V.N.G_XX |
| umwelt_csec_brutto | Umweltfaktor | ECB CSEC, M.N.U2.W0.S1.S1.N.LI.F.F3.T._Z.EUR._T.F.V.N.G_XX |
| ziel_gron_gesamtertrag | Zielreihe | iShares-Export GRON (IE00BMDBMN04) |
| ziel_index_sri | Zielreihe | selber Export |
| ziel_infra_ishares | Zielreihe (Erweiterung) | iShares-Export Global Infrastructure (IE00B1FZS467), USD |
| ziel_infra_index | Zielreihe (Erweiterung) | selber Export |
 
## 4. Sichtungsergebnisse
Stand 16.11.2026. Reihenwahl für den Kontextfaktor am 19.11.2026 geändert, siehe Abschnitt 11.
 
Ergebnis von `python sichtung.py kandidaten.csv` (Datum des Laufs: 16.11.2026), Tabelle aus `ergebnis/sichtung_<datum>.csv` einfügen.
 
| id | Start | Ende | Jahre | Abstand (Tage) | Lücken | Std0-Fenster | max. Abw. vs. früher |
|---|---|---|---|---|---|---|---|
| zins_10y_aaa | 2004-09-06 | 2026-11-12 | 22,2 | 1 | 2,0 % | 0 % | erster Lauf |
| zins_5y_aaa | 2004-09-06 | 2026-11-12 | 22,2 | 1 | 2,0 % | 0 % | erster Lauf |
| zins_10y_alle | 2004-09-06 | 2026-11-12 | 22,2 | 1 | 2,0 % | 0 % | erster Lauf |
| zins_spread_10y_3m | 2004-09-06 | 2026-11-12 | 22,2 | 1 | 2,0 % | 0 % | erster Lauf |
| umwelt_csec_netto | 2020-12-01 | 2026-10-01 | 5,8 | 31 | 0 % | 0 % | erster Lauf |
| umwelt_csec_brutto | 2020-12-01 | 2026-10-01 | 5,8 | 31 | 0 % | 0 % | erster Lauf |
| ziel_gron_gesamtertrag | 2021-03-25 | 2026-11-12 | 5,6 | 1 | 1,0 % | 0 % | erster Lauf |
| ziel_index_sri | 2021-03-25 | 2026-11-12 | 5,6 | 1 | 1,0 % | 0 % | erster Lauf |
| ziel_gron_nav_dist | 2021-03-25 | 2026-11-13 | 5,6 | 1 | 3,1 % | 0 % | erster Lauf |
| ziel_infra_ishares | 2006-10-20 | 2026-11-12 | 20,1 | 1 | ca. 0,2 %* | 0 % | erster Lauf |
| ziel_infra_index | 2006-10-20 | 2026-11-12 | 20,1 | 1 | ca. 0,2 %* | 0 % | erster Lauf |
 
Gemeinsamer Zeitraum (monatlich), Tabelle aus der Skriptausgabe:
 
| ohne | Start | Ende | n_Monate |
|---|---|---|---|
| (alle Reihen mit Werten) | 2021-03 | 2026-10 | 68 |
| jede einzelne Reihe weggelassen | 2021-03 | 2026-10 | 68 |

## 5. Bewertungsmatrix
Stand 16.11.2026. Reihenwahl für den Kontextfaktor am 19.11.2026 geändert, siehe Abschnitt 11.
 
| Kandidat | Rolle | K.-o.: abrufbar | K.-o.: Historie | K.-o.: Lizenz | K.-o.: Varianz | Themenpassung | Lücken | Frequenz | Aufwand | Summe | Ergebnis |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ziel_gron_gesamtertrag | Zielreihe | ja | ja | ja* | ja | 3 | 3 | 2 | 2 | 10 | gewählt |
| ziel_index_sri | Zielreihe | ja | ja | ja* | ja | 3 | 3 | 2 | 2 | 10 | abgelehnt (gleiche Information, Rechte Dritter) |
| ziel_gron_nav_dist | Zielreihe | ja | ja | ja* | ja | 2 | 1 | 2 | 2 | 7 | abgelehnt (ohne Ausschüttungen) |
| ziel_infra_ishares | Erweiterung | ja | ja | ja* | ja | 2 | 3 | 2 | 2 | 9 | gewählt (USD) |
| ziel_infra_index | Erweiterung | ja | ja | ja* | ja | 2 | 3 | 2 | 2 | 9 | abgelehnt (wie GRON) |
| umwelt_csec_netto | Umweltfaktor | ja | ja | ja | ja | 3 | 3 | 3 | 3 | 12 | gewählt |
| umwelt_csec_brutto | Umweltfaktor | ja | ja | ja | ja | 3 | 3 | 3 | 3 | 12 | abgelehnt (fast identisch) |
| zins_5y_aaa | Zins | ja | ja | ja | ja | 3 | 2 | 2 | 3 | 10 | gewählt (Regel 5) |
| zins_10y_aaa | Zins | ja | ja | ja | ja | 2 | 2 | 2 | 3 | 9 | Standard bei Unklarheit, nicht nötig |
| zins_10y_alle | Zins | ja | ja | ja | ja | 2 | 2 | 2 | 3 | 9 | nicht gewählt |
| zins_spread_10y_3m | Zins | ja | ja | ja | ja | 2 | 2 | 2 | 3 | 9 | nicht gewählt, später als Zusatzfaktor möglich |
 


## 6. Antworten auf die offenen Fragen
1. Zielreihe mit mind. 5 Jahren frei verfügbar? 
Ja. Der GRON-Gesamtertrag liegt seit 25.03.2021 vor (5,6 Jahre, EUR), per Excel-Export der iShares-Fondsseite. Der Abruf ist ein manueller, aber reproduzierbarer Download ohne Login.

2. Relevante CSEC-/SHSS-Klimaindikatoren (Keys) und ihr Beginn? 
CSEC Gesamtbestand und SPO-Bestand (S11, `LE`) sowie SHSS (S124), Keys in Abschnitt 7 und `kandidaten.csv`. CSEC: monatlich ab Dezember 2020, 71 Werte bis Oktober 2026, Einheit Mio. EUR. SHSS: 22 Quartale von 2021-Q1 bis 2026-Q2. Vorläufige Werte laut Klimaindikator-Spike: 2022-12 und 2026-10 (CSEC), 2026-Q2 (SHSS). Ausstehende Bestände gibt es innerhalb von CSEC (`LE`), ein eigener Datensatz ist nicht nötig. Stand 16.11.2026 waren die S1-Reihen netto und brutto in Abschnitt 3 und 4 geprüft, siehe Abschnitt 11.

3. Greenium: streichen / Proxy / Literaturwert, und warum? Streichen (Standard nach Rückfallregel 4). Die Studien beruhen auf Bloomberg-Einzelanleihedaten, ein frei reproduzierbarer Zeitreihenfaktor ist nicht möglich. Begründung im README.

4. Welche Zinsreihe und Laufzeit, und warum? 
YC 5 Jahre AAA. Die optionsbereinigte Duration von GRON laut Fondsseite (Stand 12.11.2026) liegt der 5-Jahres-Laufzeit am nächsten. Rückfallregel 5 greift nicht auf den Standard 10 Jahre zurück, weil die Duration klar ist.

5. Reicht die gemeinsame Frequenz für VaR/ES, Max Drawdown, Volatilität, Zinssensitivität? Einschätzung: Für Volatilität, Max Drawdown und VaR/ES der Zielreihe selbst eignen sich die täglichen Daten. Für die Regression auf den Zinsfaktor bleiben 68 Monate (67 Renditen), das reicht für ein einfaches Modell mit einem Faktor, aber nicht für viele Variablen. (Geändert 19.11.2026: CSEC ist Kontextgröße, kein Modelleingang.)

## 7. Entscheidung
| Rolle | Gewählte Reihe | Quelle/Key | Frequenz | Zeitraum | Bekannte Probleme |
|---|---|---|---|---|---|
| Zielreihe | iShares € Green Bond UCITS ETF (GRON), Gesamtertrag | iShares-Export, IE00BMDBMN04 | täglich, auf Monatsende aggregiert | 25.03.2021 bis 12.11.2026 | Lizenz: keine Daten im Repo; Fondswert 29.03.2021 fehlt; November 2026 unvollständig |
| Kontextgröße (geändert 19.11.2026) | CSEC Gesamtbestand grüne Schuldverschreibungen (S11) | CSEC/M.N.U2.W0.S11.S1.N.L.LE.F3.T._Z.EUR._T.F.V.N.G_XX | monatlich | 2020-12 bis 2026-10 | nicht saisonbereinigt; vorläufige Werte laut Spike; Euroraum mit wechselnder Zusammensetzung |
| Kontextgröße (geändert 19.11.2026) | SHSS grüne Schuldtitel bei Investmentfonds (S124) | SHSS/Q.N.U2.W0.S124.S1.N.A.LE.F3.T._Z.XDC._T.F.V.N.G_XX | quartalsweise | 2021-Q1 bis 2026-Q2 | letztes Quartal vorläufig; nur 22 Beobachtungen |
| Zinsfaktor | YC 5 Jahre Spot, AAA | YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y | täglich, auf Monatsende aggregiert | 2004-09 bis 2026-11 | beim Abruf am 27.11.2026 alle Werte ab 2021 mit Status `A` (#41); Umgang mit Revisionen: [ADR-0008](0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md) |
| Erweiterung Infrastruktur | IShares Global Infrastructure UCITS ETF(USD), Gesamtertrag | iShares-Export,IE00B1FZS467 | täglich, auf Monatsende aggregiert | 20.10.2006 bis 12.11.2026 | USD statt EUR (Umrechnung als Folge-Issue); Aktien statt Anleihen |

Greenium gestrichen (Rückfallregel 4, siehe Abschnitt 11)

Projektumfang nach der Entscheidung (eingegrenzt): Green Bonds als Zielreihe, Infrastruktur als Erweiterung in USD. Das Greenium entfällt. Die ECB-Klimaindikatoren (CSEC Bestand, SHSS) dienen als Kontextgrößen, nicht als Modelleingang.

## 8. Abgelehnt
| Kandidat | Grund (ein Satz) |
|---|---|
| Index BBG MSCI Euro Green Bond SRI | Gleiche Information wie der Fonds (nahezu gleicher Verlauf der Monatsrenditen), zusätzlich Rechte Dritter. |
| GRON NAV (ausschüttend) | Ohne Ausschüttungen und auf 2 Nachkommastellen gerundet. |
| CSEC Brutto | Fast identisch zu Netto (Korrelation 0,91). |
| CSEC Nettoemissionen (S1) | Als Umweltfaktor gewählt (Stand 16.11.2026), am 19.11.2026 durch den Bestand als Kontextgröße ersetzt, siehe Abschnitt 11. |
| CSEC SPO-Bestand | Anteil am Gesamtbestand fast konstant (89,8 bis 95,0 %), taugt nicht als eigene Größe. |
| zins_10y_aaa, zins_10y_alle, zins_spread_10y_3m | Die Duration von GRON spricht für 5 Jahre; Spread später als Zusatzfaktor möglich. |
| iShares € Green Bond ETF (CBUP) | Listing erst seit 05.08.2022, zu kurz. |
| iShares Green Bond Index Fund (IE) | Nicht geladen; gehedgt und global, kein reiner Euro-Raum. |
| Bloomberg MSCI Global Green Bond Index | Historie nur mit Zugang. |
| BNP Paribas Easy ECPI Global ESG Infrastructure | Der Download enthält nur Bestände eines Stichtags, keine Zeitreihe. |
| infra_index | Gleiche Information wie der Infrastrukturfonds, gleiche Lizenzfrage. |


## 9. Risiken
- Stichprobe: 68 gemeinsame Monate (67 Renditen) tragen nur ein einfaches Modell mit einem Faktor (Zins).
- Revisionen: Laut Klimaindikator-Spike waren am 15.11.2026 2022-12 und 2026-10 (CSEC) und 2026-Q2 (SHSS) vorläufig. Seit Issue #41 liefert der Client den Status; am 28.11.2026 war CSEC 2026-10 mit `A` gekennzeichnet. Den Umgang mit vorläufigen und revidierten Werten regelt [ADR-0008](0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md); der Vergleich zweier Abrufe folgt in Issue #43.
- Euroraum mit wechselnder Zusammensetzung kann bei Beitritten Niveausprünge in CSEC und YC erzeugen.
- Der iShares-Export ist ein manueller Download; das Dateiformat kann sich ändern.
- November 2026 ist unvollständig, für den 29.03.2021 fehlt der Fondswert; die Pipeline muss beides behandeln.
- Die Infrastrukturreihe ist in USD, ein Euro-Anleger trägt zusätzlich Währungsrisiko.


## 10. Folge-Issues
- [ ] Kontextgrößen CSEC Bestand und SHSS abrufen und gegenüberstellen (Issue #51)
- [ ] Ingestion YC 5 Jahre AAA (Issue #41)
- [ ] Ingestion GRON Gesamtertrag (iShares-Export, Daten nicht im Repo) (Issues #42, #8)
- [ ] Ingestion iShares Global Infrastructure (USD) (Issues #42, #8)
- [ ] Datenvalidierung und Revisionsprotokoll (Issues #9, #43)
- [ ] Baseline-Lauf (Volatilität, Max Drawdown) (Issues #11, #15)
- [ ] Umrechnung der Infrastrukturreihe in EUR mit dem EZB-Referenzkurs (Issue #44)
- [ ] README: Greenium-Begründung und Datenlizenz (Issues #31, #40)

## 11. Änderung vom 19.11.2026
Die Rolle der Klimaindikatoren und die gewählte CSEC-Reihe wurden nach Abschluss dieses ADR geändert. Die Regeln aus Abschnitt 1 bleiben unverändert, die Abschnitte 4 und 5 geben den Stand vom 16.11.2026 wieder.

- **Entscheidung:** CSEC und SHSS sind Kontextgrößen und werden den Risikokennzahlen deskriptiv gegenübergestellt (Issue #51). Als Modelleingang dient allein der Zinsfaktor (YC 5 Jahre AAA, Issue #50). Das folgt den Entscheidungen 2 und 3 des Klimaindikator-Spikes.
- **Gewählt:** CSEC Gesamtbestand (S11, `LE`, `umwelt_csec_bestand`) und SHSS (`umwelt_shss_gruen`). Der SPO-Bestand (`umwelt_csec_bestand_spo`) wird nicht verwendet.
- **Nicht mehr gewählt:** CSEC Nettoemissionen (S1), vorher als Umweltfaktor gewählt.
- **Gründe:** CSEC misst das Volumen grüner Anleihen und kein Klimarisiko, mit 67 Monatsrenditen trägt die Regression nur einen Faktor und der Bestand beschreibt das Marktwachstum anschaulicher als die Nettoemission.
- **Prüfung:** Abruf per API am 19.11.2026 getestet (CSEC 71 Monate von 2020-12 bis 2026-10, SHSS 22 Quartale). Die K.-o.-Kriterien Abrufbarkeit, Historie und Lizenz sind erfüllt. Das Varianzkriterium gilt für Faktoren und entfällt für Kontextgrößen. Eine Bewertung in der Matrix (Abschnitt 5) erfolgt nicht.
- **Ausführliche Fassung:** Issue #36.## 10. Folge-Issues
- [ ] Kontextgrößen CSEC Bestand und SHSS abrufen und gegenüberstellen (Issue #51)
- [ ] Ingestion YC 5 Jahre AAA (Issue #41)
- [ ] Ingestion GRON Gesamtertrag (iShares-Export, Daten nicht im Repo) (Issues #42, #8)
- [ ] Ingestion iShares Global Infrastructure (USD) (Issues #42, #8)
- [ ] Datenvalidierung und Revisionsprotokoll (Issues #9, #43)
- [ ] Baseline-Lauf (Volatilität, Max Drawdown) (Issues #11, #15)
- [ ] Umrechnung der Infrastrukturreihe in EUR mit dem EZB-Referenzkurs (Issue #44)
- [ ] README: Greenium-Begründung und Datenlizenz (Issues #31, #40)