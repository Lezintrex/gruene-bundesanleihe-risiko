# Datenbeschaffung

Dieses Dokument beschreibt, woher jede Datenreihe kommt, wie sie geladen wird, wie man die Quellen pflegt und wo die Daten lokal liegen. Es richtet sich an jemanden, der die Analyse auf einem frischen Klon nachvollziehen will.

Stand: 02.12.2026 (Issue #93, nach [ADR-0010](adr/0010-oeffentliche-datenquellen.md))

## Überblick

| Quelle | Reihen | Zugriff | Lokal gespeichert | Nutzungsbedingungen |
|---|---|---|---|---|
| Deutsche Bundesbank, Monatsdateien „Kurse und Renditen börsennotierter Bundeswertpapiere“ | Kurs und Rendite der grünen Bundesanleihe 2030 und ihres Zwillings | Download über die committete Adressliste mit Prüfsummen | ja, unter `daten/bundesbank/`, nie im Repo | Weitergabe mit „Quelle: Deutsche Bundesbank“ |
| Deutsche Bundesbank, SDMX Web Service | Zinsstruktur börsennotierter Bundeswertpapiere, Spot-Rate 5 Jahre | SDMX-Schnittstelle, ohne Anmeldung | nein, Abruf bei Bedarf | Weitergabe mit „Quelle: Deutsche Bundesbank“ |
| EZB Data Portal | Zinsstrukturkurve AAA 5 Jahre, CSEC, SHSS | SDMX-Schnittstelle, ohne Anmeldung | nein, Abruf bei Bedarf; Snapshots lokal | freie Wiederverwendung mit Quellenangabe |

Für Datensatz und Baseline-Report ist kein manueller Schritt nötig. `scripts/analysis/build_dataset.py` und `scripts/reporting/baseline_report.py` laden alle drei Quellen über `src/climate_risk_tracker/data/sources.py` und schneiden sie am gemeinsamen Stichtag ab (Abschnitt [Stichtag und Datenstand](#4-stichtag-und-datenstand)). Der erste Lauf braucht Netz und lädt rund 75 Monatsdateien.

Rohdaten und daraus abgeleitete Zwischendateien kommen nie ins Repo; die Skripte erzeugen sie reproduzierbar neu. Ergebnisse mit Quellenangabe dürfen veröffentlicht werden und liegen unter `docs/ergebnisse/` (ADR-0010). `.gitignore`, der Pre-commit-Hook und die CI-Prüfung (`scripts/checks/pruefe_verbotene_dateien.sh`) setzen das durch ([Lokale Ablage](#6-lokale-ablage)).

## 1. Bundesbank-Monatsdateien

### Anleihen

| Rolle (ADR-0010) | Bezeichnung | ISIN | erster Kurs in den Monatsdateien |
|---|---|---|---|
| Zielreihe | Grüne Bundesanleihe, 0 %, fällig 15.08.2030 | DE0001030708 | 07.09.2020 |
| Vergleichsreihe | Konventioneller Zwilling, 0 %, fällig 15.08.2030 | DE0001102507 | 01.09.2020 |

Verwendet wird die Spalte „Kurs“, der Bundesbank-Referenzpreis um die Mittagszeit. Bei 0 % Kupon ist die Log-Rendite aus dem Kurs der ganze Ertrag (ADR-0010, E1). Die Spalte „Rendite in %“ wird mitgelesen und ist die Grundlage der grünen Prämie (#104). Die ISINs stehen an einer Stelle in `bundesbank_kurse.py` (`GREEN_BOND`, `TWIN_BOND`).

### Adressliste

Die Bundesbank veröffentlicht je Monat eine XLSX-Datei auf der [Listenseite](https://www.bundesbank.de/dynamic/action/de/service/bundeswertpapiere/kurse-und-renditen/810554/kurse-und-renditen-boersennotierter-bundeswertpapiere). Welche Dateien das Projekt verwendet, steht in `quellen/bundesbank_kurse.toml` (Lesart B aus ADR-0010: eine committete Liste dauerhafter Adressen gilt als reproduzierbarer Download):

```toml
[[monat]]
monat = "2020-09"
url = "https://www.bundesbank.de/resource/blob/842954/…/2020-09-excel-data.xlsx"
sha256 = "6b26180c…"
```

- Die Liste enthält nur abgeschlossene Monate, derzeit 2020-09 bis 2026-11 (75 Monate, erzeugt am 01.12.2026). Die Datei des laufenden Monats ändert sich börsentäglich.
- Unter derselben Adresse liefert die Bundesbank immer den aktuellen Inhalt, keine feste Fassung. Die Prüfsumme macht eine Änderung an der Quelle sichtbar (ADR-0010, Ergänzung vom 01.12.2026; ADR-0008).
- Die Liste liegt außerhalb von `daten/` und ist keine `.csv`, weil der Hook beides sperrt.

### Download und Prüfung

`load_prices` (`bundesbank_kurse.py`) ruft `download_month_files` (`bundesbank_download.py`) auf:

- Fehlende Dateien werden nach `daten/bundesbank/JJJJ-MM-excel-data.xlsx` geladen; vorhandene werden nicht erneut geladen.
- Jede Datei, auch eine vorhandene, wird gegen die Prüfsumme der Adressliste geprüft. Weicht sie ab, bricht der Lauf mit `DownloadError` ab. Ist die lokale Datei beschädigt, hilft Löschen und neu Laden. Hat die Bundesbank die Datei geändert, muss die Adressliste erneuert werden (nächster Abschnitt).

Prüfen ohne Datensatz und Report:

```bash
python scripts/data/bundesbank_abgleich.py
```

Das Skript lädt fehlende Dateien, liest beide Anleihen aus allen Monaten und gibt nur Zählwerte aus: Handelstage, erster und letzter Tag je ISIN und Lücken nach der ersten Notierung. Kurse gibt es nicht aus.

### Neuen Monat ergänzen

1. Nach Monatsende die Liste neu erzeugen:
   ```bash
   python scripts/data/bundesbank_adressliste.py
   ```
   Das Skript durchsucht die Listenseite und lädt jeden Monat von 2020-09 bis zum letzten abgeschlossenen Monat einmal, um die Prüfsumme zu bilden. Es schreibt die Liste immer vollständig neu. `--von` und `--bis` nur verwenden, um einen Zeitraum ausdrücklich zu wählen, nicht zum Anhängen: mit `--von 2026-12` stünde danach nur noch dieser Monat in der Liste.
2. Änderungen prüfen: `git diff quellen/bundesbank_kurse.toml`. Erwartet sind ein neuer Eintrag `[[monat]]` und das neue Datum im Kopfkommentar. Ändert sich die Prüfsumme eines älteren Monats, hat die Bundesbank diese Datei neu veröffentlicht. Dann vor dem Commit prüfen, was sich geändert hat (ADR-0008).
3. Datensatz und Report neu erzeugen, damit der veröffentlichte Report denselben Stichtag hat wie die Liste, und beides im selben Pull Request committen.

### Aufbau der Dateien

Jede Monatsdatei hat ein Arbeitsblatt je Handelstag, benannt nach dem Datum, mit einer Zeile je börsennotiertem Bundeswertpapier. Mit der Datei für Juli 2026 hat die Bundesbank den Aufbau der Blätter umgestellt; der Einleser erkennt beide Fassungen an der Lage der Kopfzelle „ISIN“. Zwei Blätter haben einen vertippten Namen (März 2021, Januar 2026); der Einleser korrigiert nur diese, aufgeführt in `SHEET_NAME_CORRECTIONS`. Einzelheiten stehen in ADR-0010, Ergänzung vom 01.12.2026. Im Blatt vom 13.07.2026 sind bei fünf Zwillingspaaren Emissionsvolumen, Kurs, Kurs plus Stückzinsen und Rendite zwischen grünem Papier und Zwilling vertauscht; der Einleser tauscht sie zurück, aufgeführt in `VALUE_SWAPS`, und nur wenn das Blatt genau die vertauschten Volumen zeigt (Issue #138).

Jede andere Abweichung bricht mit `BundesbankFormatError` ab, statt Zeilen still zu verlieren: fehlende ISIN, unerwarteter Kopf, verschiedene Daten in Blattname, Titel und Kursspalte, bei 0 % Kupon ein Unterschied zwischen „Kurs“ und „Kurs plus Stückzinsen“ (ADR-0010, E1) oder eine gelistete Vertauschung, die das Blatt nicht zeigt.

## 2. Bundesbank-Zinsstruktur

### Schlüssel

Abruf über `bbk_client.fetch(flow, key, start)` vom [SDMX Web Service der Bundesbank](https://www.bundesbank.de/de/statistiken/zeitreihen-datenbanken/hilfe-zu-sdmx-webservice/webservice-schnittstelle-daten) (`https://api.statistiken.bundesbank.de/rest/data`). Die Antwort ist CSV mit Semikolon als Trennzeichen und Dezimalkomma. Die Reihe ist an einer Stelle in `src/climate_risk_tracker/data/series.py` konfiguriert (`BUND_SPOT_5Y`).

| Rolle | Datenfluss | Schlüssel | Frequenz | Einheit | Umsetzung |
|---|---|---|---|---|---|
| Zinsreferenz: Spot-Rate 5 Jahre, Zinsstruktur börsennotierter Bundeswertpapiere (Svensson) | `BBSIS` | `D.I.ZST.ZI.EUR.S1311.B.A604.R05XX.R.A.A._Z._Z.A` | täglich (Börsentage), ab 07.08.1997 | Prozent p. a., jährliche Verzinsung | `series.load_bund_spot_5y()` (#99) |

### Eigenschaften

- **Fehlende Werte:** Tage ohne Wert liefert die Schnittstelle mit „.“; der Client lässt sie weg. Einen Status für vorläufige Werte wie bei der EZB gibt es nicht.
- **Verzinsung:** Die Spot-Raten sind jährlich verzinst (ADR-0010, Ergänzung vom 01.12.2026). Daraus berechnet `metrics.zero_coupon_returns` die Tagesrenditen einer Nullkuponanleihe mit konstanter Restlaufzeit (T = 5, Δ = 1/252, ADR-0010, E2). Das ist eine konstruierte Reihe, kein handelbares Papier.
- **Rundung:** Die Bundesbank veröffentlicht die Spot-Rate mit zwei Nachkommastellen. Die Tagesrenditen liegen deshalb auf einem Raster von rund 0,05 % (ADR-0010, Ergänzung vom 02.12.2026).
- **Messzeitpunkt:** Die Zinsstruktur beruht auf den Bundesbank-Referenzpreisen um die Mittagszeit, wie die Anleihekurse aus den Monatsdateien. Die EZB-Kurve misst später am Tag (ADR-0010).

## 3. EZB-Reihen

### Schlüssel

Abruf über `ecb_client.fetch(dataflow, key, start)` ([ADR-0004](adr/0004-datenzugriff-auf-die-ezb-api.md)). Reihen, die das Projekt verwendet, stehen mit Dataflow, Key und Startdatum an einer Stelle in `src/climate_risk_tracker/data/series.py` und werden mit `series.load_series(...)` geladen. Der Key steht **ohne** das Dataset-Präfix, das das Data Portal anzeigt (`YC.B.U2...` im Portal ist `B.U2...` in der Schnittstelle); sonst antwortet die Schnittstelle mit HTTP 400.

| Rolle | Dataflow | Key | Frequenz | Einheit | Umsetzung |
|---|---|---|---|---|---|
| Zinsfaktor der Regression: 5 Jahre Spot, AAA-Staatsanleihen | `YC` | `B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y` | täglich (TARGET-Arbeitstage), geladen ab 01.09.2020 | Prozent p. a., stetige Verzinsung | `series.load_yield_5y_aaa()` (#41) |
| Kontext: Gesamtbestand grüner Schuldverschreibungen (S11) | `CSEC` | `M.N.U2.W0.S11.S1.N.L.LE.F3.T._Z.EUR._T.F.V.N.G_XX` | monatlich | Bestand in Euro | `series.CSEC_GREEN_S11`, Snapshots (#43); Auswertung #51 |
| Kontext: grüne Schuldtitel bei Investmentfonds (S124) | `SHSS` | `Q.N.U2.W0.S124.S1.N.A.LE.F3.T._Z.XDC._T.F.V.N.G_XX` | quartalsweise | Bestand in Landeswährung (Euro) | `series.SHSS_GREEN_S124`, Snapshots (#43); Auswertung #51 |

Abfrage im Browser zum Nachsehen, z. B.:
`https://data-api.ecb.europa.eu/service/data/YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y?format=csvdata&lastNObservations=5`

### Datumssemantik

Tageswerte behalten ihr Datum, Monats- und Quartalswerte werden auf das Periodenende gelegt ([ADR-0006](adr/0006-zeitstempel-und-kalendersync.md), #74). Wann eine Monats- oder Quartalszahl veröffentlicht wird und wie mit Revisionen umgegangen wird, regelt [ADR-0008](adr/0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md). Änderungen zwischen zwei Abrufen zeigt das [Revisionsprotokoll](#revisionsprotokoll).

### Vorläufige Werte

Die EZB kennzeichnet jede Beobachtung mit einem Status (`OBS_STATUS`). `A` ist ein normaler Wert. Andere Codes, z. B. `P` (vorläufig) oder `E` (geschätzt), können sich noch ändern.

- `ecb_client.fetch(..., with_status=True)` liefert den Status als Spalte `status` mit.
- `series.load_series` behält solche Werte, damit keine Beobachtungen still wegfallen, und meldet sie mit einer `ProvisionalValueWarning` (Anzahl, Codes, Zeitraum). Fehlt der Status in der Antwort ganz, erscheint dieselbe Warnung, weil sich vorläufige Werte dann nicht erkennen lassen.
- Vorläufige Werte bleiben in der Analyse erhalten und werden ausgewiesen ([ADR-0008](adr/0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md)). Ob sie sich später ändern, zeigt das [Revisionsprotokoll](#revisionsprotokoll).

Die Zinsreihe (YC) wird laut EZB an jedem TARGET-Arbeitstag gegen 12:00 MEZ aktualisiert, Daten gibt es ab dem 06.09.2004 ([Euro area yield curves](https://www.ecb.europa.eu/stats/money/yc/html/index.en.html)). Ob die EZB YC-Werte nachträglich revidiert, sagt die Seite nicht. Beim Abruf am 27.11.2026 waren alle Werte der Zinsreihe ab 2021 als normal (`A`) gekennzeichnet.

### Revisionsprotokoll

Die EZB liefert frühere Versionen einer Reihe nicht nachweislich mit (`includeHistory`, ADR-0008). Deshalb wird jeder Abruf lokal als Snapshot gesichert und mit dem vorherigen verglichen. Revisionen und Statusänderungen werden so ab dem ersten Snapshot sichtbar; frühere Stände lassen sich nicht rekonstruieren.

```bash
python scripts/data/snapshot_ecb.py
```

- Das Skript ruft alle Reihen aus `series.ALL_SERIES` ab (YC, CSEC, SHSS), jeweils mit `OBS_STATUS`. Bundesbank-Reihen gehören nicht dazu; Snapshots für sie sind ein offener Punkt von ADR-0010.
- Ein Snapshot enthält `date`, `value` und `status` und liegt unter `snapshots/ezb/<reihe>/<Abrufzeit in UTC>.csv`, z. B. `snapshots/ezb/csec_gruen_s11/2026-11-29T124357Z.csv`. Der Dateiname ist der Datenstand (`as_of`).
- Der Vergleich mit dem vorherigen Snapshot meldet geänderte Werte (Anzahl, größte Abweichung, betroffene Perioden), Statusänderungen (z. B. `P` → `A`), neue und weggefallene Perioden. Unterschiede im Bereich der Rechengenauigkeit zählen nicht als Revision.
- Schlägt der Abruf einer Reihe fehl, laufen die übrigen weiter; das Skript endet dann mit Exit-Code 1.

Nicht umgesetzt (#43, „Nicht Teil dieses Issues“): vollständige Vintage-Verwaltung, regelmäßige automatische Abrufe und die Nutzung der Snapshots in Analysen.

#### Erster Vergleich

Abruf vom 29.11.2026, 18:33 UTC, verglichen mit dem Abruf vom 30.11.2026, 16:13 UTC. Damals gehörte noch der Wechselkurs EXR zu den Snapshots; er entfällt seit ADR-0010 (#102).

| Reihe | Werte | Status ungleich `A` | geänderte Werte | Statusänderungen | neue Perioden | weggefallene Perioden |
|---|---|---|---|---|---|---|
| `zins_5y_aaa` (YC) | 1.512 | 0 | 0 | 0 | 1 (27.11.2026) | 0 |
| `eur_usd` (EXR) | 5.161 | 0 | 0 | 0 | 1 (30.11.2026) | 0 |
| `csec_gruen_s11` (CSEC) | 71 | 2 | 0 | 0 | 0 | 0 |
| `shss_gruen_s124` (SHSS) | 23 | 1 | 0 | 0 | 0 | 0 |

- Zwischen den beiden Abrufen wurde kein Wert revidiert und kein Status geändert. Bei einem Abstand von einem Tag ist das zu erwarten. Ob und wie stark revidiert wird, zeigen erst Vergleiche über längere Zeiträume, bei CSEC und SHSS über ihre nächsten Veröffentlichungen hinweg.
- YC: Der Wert mit Datum 27.11.2026 (Freitag) fehlte im Abruf vom Sonntag und kam erst am Montag hinzu. Das spricht dafür, dass `TIME_PERIOD` den Geschäftstag der Schlusskurse bezeichnet und nicht den Veröffentlichungstag (offener Punkt „YC-Datumssemantik“ in ADR-0008). Eine einzelne Beobachtung reicht nicht, um den Punkt zu schließen.
- CSEC und SHSS enthalten 2 bzw. 1 Wert mit Status ungleich `A`. Ob sie sich noch ändern, zeigen die nächsten Abrufe.

## 4. Stichtag und Datenstand

`sources.load_sources` schneidet alle Reihen am Stichtag ab, dem letzten Tag des letzten Monats der Adressliste (derzeit 30.11.2026). Die Monatsdateien enthalten nur abgeschlossene Monate, die beiden Zinsreihen wachsen täglich weiter. Mit dem gemeinsamen Stichtag sind Datensatz und Report reproduzierbar, bis die Adressliste ergänzt wird (ADR-0010, Ergänzung vom 02.12.2026).

Datenstand (`as_of`, ADR-0008, E4), festgehalten in `ergebnis/datensatz/datenstand.json` und im Kopf des Baseline-Reports:

| Quelle | Datenstand | Nachträgliche Änderungen vergangener Werte |
|---|---|---|
| Bundesbank-Monatsdateien | Stichtag | werden über die Prüfsummen erkannt |
| Bundesbank-Zinsstruktur | Abrufzeitpunkt | werden nicht erkannt (keine Snapshots, offener Punkt ADR-0010) |
| EZB-Zinsstrukturkurve | Abrufzeitpunkt | Revisionsprotokoll, sofern Snapshots angelegt wurden |

## 5. Nutzungsbedingungen und Quellenangaben

**Deutsche Bundesbank.** Von der Bundesbank erstellte Informationen dürfen mit der Quellenangabe „Quelle: Deutsche Bundesbank“ weitergegeben und vervielfältigt werden, ohne gesonderte Genehmigung ([Nutzungsbedingungen für den allgemeinen Gebrauch der Website](https://www.bundesbank.de/de/startseite/benutzerhinweise/nutzungsbedingungen-fuer-den-allgemeinen-gebrauch-der-website-763554), Abschnitt 4.1). Die Bewertung für beide Bundesbank-Quellen steht in der [Spike-Notiz](spike-veroeffentlichung/README.md).

**EZB.** Die EZB erlaubt die freie Wiederverwendung öffentlich verfügbarer ESZB-Statistiken, sofern die Quelle genannt wird (z. B. „Quelle: EZB-Statistiken“) und die Statistiken einschließlich Metadaten nicht verändert werden ([Policy regarding the reuse of ESCB statistics](https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html)). Für Daten Dritter gilt das nicht.

Beide Quellen dürfen also mit Ergebnissen im Repo erscheinen, wenn die Quelle genannt ist. Die Rohdaten liegen trotzdem nicht im Repo, sondern werden über die dokumentierten Wege geladen: Die Adressliste mit Prüfsummen legt den verwendeten Stand fest, ohne die Dateien zu kopieren.

**Frühere Quellen.** Bis zum 01.12.2026 verwendete das Projekt iShares-Exporte (GRON, Global Infrastructure) und für die Umrechnung den EZB-Wechselkurs EXR. Nach Prüfung des Originaltexts der iShares-Nutzungsbedingungen verwendet es keine iShares-Daten mehr, auch nicht lokal ([ADR-0010](adr/0010-oeffentliche-datenquellen.md), [Spike-Notiz](spike-veroeffentlichung/README.md)). Wer noch einen Ordner `daten/ishares/` aus einem älteren Klon hat, löscht ihn.

## 6. Lokale Ablage

```text
daten/
├── README.md                          # im Repo (einzige erlaubte Datei)
└── bundesbank/
    └── JJJJ-MM-excel-data.xlsx        # lokal, ignoriert
snapshots/
└── ezb/
    └── <reihe>/
        └── <Abrufzeit>.csv            # lokal, ignoriert
ergebnis/
└── datensatz/                         # lokal, ignoriert, jederzeit neu erzeugbar
quellen/
└── bundesbank_kurse.toml              # im Repo (Adressliste)
docs/ergebnisse/                       # im Repo (veröffentlichte Ergebnisse mit Quellenangabe)
```

Schutz gegen versehentliches Committen:

| Ebene | Wirkung |
|---|---|
| `.gitignore` | `daten/*` außer `daten/README.md`, `snapshots/`, `ergebnis/`, außerdem `*.xls`, `*.xlsx`, `*.xlsm` und `*.csv` außer `kandidaten.csv` |
| Pre-commit-Hook | bricht den Commit ab, wenn eine solche Datei gestagt ist, auch nach `git add -f`. Einmal pro Klon aktivieren: `git config core.hooksPath .githooks` |
| CI | dieselbe Prüfung über alle getrackten Dateien (`scripts/checks/pruefe_verbotene_dateien.sh --tracked`), Schritt „Keine Rohdaten im Repo“ |

Geprüft am 02.12.2026 mit einer leeren Testdatei `daten/bundesbank/2099-01-excel-data.xlsx`, die nicht committet wurde:
- `git status` zeigt die Datei nicht an.
- `git add daten/bundesbank/2099-01-excel-data.xlsx` wird von Git wegen `.gitignore` abgelehnt.
- Nach `git add -f` bricht der Commit im Hook ab und nennt die Datei.
- `scripts/checks/pruefe_verbotene_dateien.sh --tracked` meldet die Datei ebenfalls, sobald sie getrackt ist (Fall der CI).
