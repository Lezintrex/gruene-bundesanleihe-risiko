# climate-risk-tracker

Dieses Projekt ist ein Showcase für meine Bewerbung. Es soll meine strukturierte Arbeitsweise, mein Code-Verständnis und meinen Umgang mit generativer KI zeigen.

Das Projekt liest öffentliche Daten der Deutschen Bundesbank und der Europäischen Zentralbank ein und berechnet Risikokennzahlen für eine grüne Bundesanleihe, ihren konventionellen Zwilling und eine Bund-Referenz. Es vergleicht einfache Risikomodelle mit einer Baseline und prüft sie per Walk-forward-Backtest. Ziel ist eine nachvollziehbare, reproduzierbare Analyse des Markt- und Zinsrisikos einer grünen Anleihe im Vergleich zu einer konventionellen. Alle Daten sind öffentlich; Ergebnisse stehen mit Quellenangabe im Repo (siehe Abschnitt "Daten" und [docs/datenbeschaffung.md](docs/datenbeschaffung.md)).

## Fragestellung

* **Zielreihe:** Grüne Bundesanleihe 0 % 2030 (DE0001030708), Börsenkurs, täglich.
* **Vergleichsreihe:** ihr konventioneller Zwilling mit gleichem Kupon und gleicher Fälligkeit (DE0001102507).
* **Zinsreferenz mit langer Historie:** Nullkuponanleihe mit konstanter Restlaufzeit von 5 Jahren, berechnet aus der Bundesbank-Zinsstruktur (ab 1997). Sie ist konstruiert, kein handelbares Papier.
* **Risikogrößen:** Volatilität, Value-at-Risk (95 % und 99 %), Expected Shortfall, maximaler Drawdown, Zinssensitivität.
* **Modelle:** Baseline (historische Volatilität), EWMA und GARCH(1,1).
* **Gütemaß:** Walk-forward-Backtest nach [ADR-0009](docs/adr/0009-backtesting-methodik.md): Die Prognose für Tag t nutzt nur Daten bis t−1; VaR und ES werden auf Überschreitungen getestet, Volatilitätsprognosen mit QLIKE und MSE gegen die Baseline verglichen.
* **Grüne Prämie:** Renditedifferenz zwischen grüner Anleihe und Zwilling in Basispunkten, deskriptiv ausgewertet.
* **Zinssensitivität:** Regression der Monatsrenditen der grünen Anleihe auf Zinsänderungen der EZB-Zinsstrukturkurve (5 Jahre, AAA). Sie ist eine Erklärungsanalyse, keine Prognose.

Die Datenbasis folgt [ADR-0010](docs/adr/0010-oeffentliche-datenquellen.md). Sie ersetzt die iShares-ETFs aus [ADR-0003](docs/adr/0003-auswahl-der-zeitreihen.md) und [ADR-0005](docs/adr/0005-monatsfrequenz-und-reihenauswahl.md), deren Nutzungsbedingungen keine Veröffentlichung abgeleiteter Ergebnisse erlauben.

## Nicht-Ziele

Dashboard, Datenbank, Deployment, Anlageempfehlungen, Machine-Learning-Modelle über GARCH hinaus. Dies ist kein Handelssystem und keine Anlageberatung.

## Datenbasis

| Rolle | Reihe | Quelle | Tageswerte ab |
|---|---|---|---|
| Zielreihe | Grüne Bundesanleihe 0 %, fällig 15.08.2030 (DE0001030708) | Deutsche Bundesbank, Monatsdateien „Kurse und Renditen börsennotierter Bundeswertpapiere“ | 07.09.2020 |
| Vergleichsreihe | Konventioneller Zwilling 0 %, fällig 15.08.2030 (DE0001102507) | wie oben | 01.09.2020 |
| Zinsreferenz | Spot-Rate 5 Jahre der Zinsstruktur börsennotierter Bundeswertpapiere (`BBSIS`) | Deutsche Bundesbank, SDMX Web Service | 07.08.1997 |
| Zinsfaktor der Regression | Zinsstrukturkurve AAA-Staatsanleihen Euroraum, Spot-Rate 5 Jahre (`YC`) | EZB Data Portal | 06.09.2004 (geladen ab September 2020) |
| Kontext | Bestand grüner Schuldverschreibungen (`CSEC`), grüne Schuldtitel bei Investmentfonds (`SHSS`) | EZB Data Portal | monatlich bzw. quartalsweise |

Quellenangaben: „Quelle: Deutsche Bundesbank“ und „Quelle: EZB-Statistiken“. Risikokennzahlen und Backtests nutzen die Tagesdaten; nur für die Zinsregression werden sie auf Monatsende aggregiert ([ADR-0005](docs/adr/0005-monatsfrequenz-und-reihenauswahl.md), [ADR-0006](docs/adr/0006-zeitstempel-und-kalendersync.md)).

Die Reihen wurden im Spike zur Veröffentlichung (Issue #92) nach vorab festgelegten Kriterien ausgewählt: Vorgehen und Bewertung in [docs/spike-veroeffentlichung/](docs/spike-veroeffentlichung/), Ergebnis in ADR-0010. Global Infrastructure, die frühere Erweiterung, entfällt ohne Ersatz. Der erste Spike zur Zeitreihenauswahl (Issue #6, [docs/spike-zeitreihenauswahl/](docs/spike-zeitreihenauswahl/)) bleibt als Historie erhalten.

**Was die Kontextgrößen messen**

CSEC und SHSS messen das Volumen grüner Anleihen im Euroraum, kein Klimarisiko. Sie sollen den Risikokennzahlen nur deskriptiv gegenübergestellt werden und gehen nicht als Faktor in ein Modell ein (Issue #51, für v0.1 nicht vorgesehen). Mit 74 Monatsrenditen (Oktober 2020 bis November 2026) trägt die Regression nur einen Faktor.

**Grüne Prämie statt Greenium-Faktor**

Die einschlägigen Studien zum Greenium (Renditeabschlag grüner gegenüber vergleichbaren konventionellen Anleihen) beruhen auf Einzelanleihedaten eines kostenpflichtigen Anbieters. Die Zwillingspaare machen eine freie Messung möglich: Die Bundesbank veröffentlicht für jedes grüne Bundeswertpapier und seinen konventionellen Zwilling mit gleichem Kupon und gleicher Fälligkeit täglich die Rendite. Die Differenz wird für alle zehn Paare seit 2020 als Zeitreihe beschrieben (Issue #104, ADR-0010, Ergänzung vom 03.12.2026), nicht als Faktor modelliert. Über Ursachen sagt sie nichts.

## Grenzen

* Die Zielreihe ist eine einzelne Anleihe. Ihre Restlaufzeit sinkt von rund zehn auf unter vier Jahre; damit sinken Zinsrisiko und Volatilität über die Zeit (ADR-0010, E1).
* Die Historie ist kurz (rund 1.590 Tagesrenditen ab September 2020, davon rund 1.340 Backtest-Tage). Auf dem 99-%-Niveau ist ein nicht signifikanter VaR-Backtest für grüne Anleihe und Zwilling deshalb kein Beleg guter Kalibrierung: Eine um die Hälfte zu hohe Überschreitungsrate erkennt der Kupiec-Test nur mit einer Wahrscheinlichkeit von rund 0,4 (ADR-0009, Ergänzung vom 03.12.2026). Die Aussage zur Kalibrierung trägt die Bund-Referenz mit rund 7.200 Backtest-Tagen.
* Die Bund-Referenz ist konstruiert, kein handelbares Papier. Die Bundesbank veröffentlicht die Spot-Rate mit zwei Nachkommastellen; die Tagesrenditen liegen deshalb auf einem Raster.
* Die EZB-Kurve in der Regression bildet einen anderen Anleihekorb ab als die Zielanleihe und wird später am Tag gemessen als die Bundesbank-Daten.

## Stand

**Läuft**

* Projektgerüst mit Tests, Linting und CI (Ruff, pytest, Prüfung auf Rohdaten im Repo)
* Clients für die SDMX-Schnittstellen der EZB (`src/climate_risk_tracker/data/ecb_client.py`) und der Bundesbank (`src/climate_risk_tracker/data/bbk_client.py`), mit Unit-Tests und Integrationstests auf Wunsch
* Konfiguration der Zinsreihen an einer Stelle (`src/climate_risk_tracker/data/series.py`): EZB-Kurve AAA 5 Jahre mit Meldung vorläufiger Werte, Bundesbank-Spot-Rate 5 Jahre
* Bundesbank-Monatsdateien: Adressliste mit Prüfsummen (`quellen/bundesbank_kurse.toml`), Download und Einleser mit Kurs, Rendite, Kupon und Fälligkeit, beide Dateiaufbauten (`src/climate_risk_tracker/data/bundesbank_download.py`, `src/climate_risk_tracker/data/bundesbank_kurse.py`)
* Laden aller Quellen mit gemeinsamem Stichtag (`src/climate_risk_tracker/data/sources.py`)
* Kennzahlen (`src/climate_risk_tracker/analysis/metrics.py`): Log-Renditen, Renditen der Nullkuponanleihe mit konstanter Restlaufzeit, annualisierte Volatilität (gesamt und rollierend) und maximaler Drawdown, mit von Hand gerechneten Tests
* Monatsendwerte nach der Sieben-Tage-Regel, Monatsrenditen, monatliche Zinsänderungen und gemeinsame Monate für die Regression (`src/climate_risk_tracker/analysis/monthly.py`, ADR-0006)
* Dataset-Builder (`src/climate_risk_tracker/analysis/dataset.py`, `scripts/analysis/build_dataset.py`): Regressionsdatensatz und tägliche Log-Renditen der drei Reihen, mit Datenstand (ADR-0008)
* Prüfung täglicher Reihen (`src/climate_risk_tracker/data/validation.py`): Strukturfehler, Lücken, Sprünge und unveränderte Werte als Bericht, ohne die Daten zu ändern
* Baseline-Report (`scripts/reporting/baseline_report.py`): Volatilität und maximaler Drawdown der drei Reihen, je über die volle Historie und den gemeinsamen Zeitraum, als Tabelle und Plot unter `docs/ergebnisse/baseline/`
* VaR und Expected Shortfall für einen Handelstag (`src/climate_risk_tracker/analysis/risk.py`): historische Simulation und Normalverteilung, 95 % und 99 %, mit von Hand gerechneten Tests (ADR-0009)
* Walk-forward-Rahmen (`src/climate_risk_tracker/analysis/backtest.py`): Prognose für Tag t nur aus Renditen bis t−1, Baseline mit der Standardabweichung der letzten 250 Renditen (ADR-0008, ADR-0009)
* VaR-Backtest (`src/climate_risk_tracker/analysis/var_backtest.py`): Kupiec-Test, Christoffersen-Unabhängigkeitstest, Conditional Coverage und Basel-Ampel
* Backtest-Report (`src/climate_risk_tracker/analysis/var_evaluation.py`, `scripts/reporting/backtest_report.py`): VaR- und ES-Backtest der drei Reihen unter `docs/ergebnisse/backtest/`
* Verlustfunktionen für Varianzprognosen (`src/climate_risk_tracker/analysis/losses.py`): QLIKE und MSE je Tag und Vergleich zweier Modelle auf ihren gemeinsamen Prognosetagen (ADR-0009, E4)
* EWMA-Volatilitätsmodell (`src/climate_risk_tracker/analysis/volatility_models.py`): exponentiell gewichtete Varianz der letzten 250 Renditen mit λ = 0,94 und Mittelwert null, im Walk-forward-Rahmen mit denselben Prognosetagen wie die Baseline (ADR-0009)
* GARCH(1,1)-Volatilitätsmodell (`src/climate_risk_tracker/analysis/volatility_models.py`): Schätzung mit `arch` auf wachsendem Fenster ab 500 Renditen, monatliche Neuschätzung mit täglicher Fortschreibung, Mittelwert null; nicht konvergierte Schätzungen und Randlösungen werden gezählt (ADR-0009, Ergänzung vom 03.12.2026)
* Modellvergleich (`src/climate_risk_tracker/analysis/model_comparison.py`): Baseline, EWMA und GARCH je Reihe auf ihren gemeinsamen Prognosetagen, mit QLIKE und MSE, Normal-VaR- und ES-Backtest je Modell und GARCH-Kennzahlen (ADR-0009, Ergänzung vom 15.12.2026); dargestellt im Backtest-Report mit einem Plot je Reihe (`src/climate_risk_tracker/reporting/model_comparison.py`)
* Methodik-Dokument (`docs/methodik.md`): Zweck, Annahme und Schwäche jeder umgesetzten Methode
* Grüne Prämie (`src/climate_risk_tracker/analysis/green_premium.py`, `scripts/reporting/green_premium_report.py`): Renditedifferenz aller zehn grünen Bundeswertpapiere seit 2020 zu ihren Zwillingen in Basispunkten, Zuordnung in `quellen/gruene_zwillinge.toml` und beim Einlesen an Kupon und Fälligkeit geprüft; Report unter `docs/ergebnisse/gruene-praemie/`
* Zinssensitivität (`src/climate_risk_tracker/analysis/interest_sensitivity.py`, `scripts/reporting/interest_sensitivity_report.py`): Regression der Monatsrenditen der grünen Bundesanleihe 2030 auf die Zinsänderung der EZB-Kurve AAA 5 Jahre mit heteroskedastie-robustem Standardfehler (HC1), Vergleich der Steigung mit −Duration/100; Report unter `docs/ergebnisse/zinssensitivitaet/` (ADR-0010, E3)
* Revisionsprotokoll für die EZB-Reihen (`src/climate_risk_tracker/data/snapshot.py`, `scripts/data/snapshot_ecb.py`): lokale Snapshots mit Status und Vergleich mit dem vorherigen Abruf (ADR-0008, [docs/datenbeschaffung.md](docs/datenbeschaffung.md#revisionsprotokoll))
* Architekturentscheidungen ADR-0001 bis ADR-0010 und drei Spikes (Zeitreihenauswahl, Klimaindikatoren, Veröffentlichung)

**Geplant**

* Release v0.1: Ergebnisse und Grenzen im README (#52), Methodik-Dokument (#53), Release (#97), Prüfung vor dem Teilen (#54)

## Projektstruktur

```text
src/climate_risk_tracker/
  data/       Datenabruf, Einlesen, Datenstand, Prüfung
  analysis/   Renditen, Kennzahlen, Datensätze
  reporting/  Reports und Plots
scripts/      dünne Einstiegsskripte, gleich gegliedert (data/, analysis/, reporting/)
  checks/     Prüfung auf gesperrte Dateien (CI und Pre-commit-Hook)
tests/        Tests mit pytest, gleich gegliedert wie src/
quellen/      Adressliste der Bundesbank-Monatsdateien, Zuordnung grüner Papiere zu ihren Zwillingen
docs/       Dokumentation, Architekturentscheidungen (docs/adr/) und veröffentlichte Ergebnisse (docs/ergebnisse/)
notebooks/  Exploration, keine Logik
```

## Installation

Python 3.14 (in der CI getestet).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
git config core.hooksPath .githooks   # Schutz gegen versehentliche Daten-Commits
```

Tests: `pytest`. Tests gegen die echten Schnittstellen von EZB und Bundesbank laufen nur auf Wunsch mit `pytest -m integration`.

## Baseline-Report

Ein Befehl lädt die öffentlichen Bundesbank-Daten und erzeugt den Report (braucht Netz; bereits geladene Monatsdateien unter `daten/bundesbank/` werden nur gegen ihre Prüfsumme geprüft):

```bash
python scripts/reporting/baseline_report.py
```

Das Skript prüft die Reihen (Issue #9) und berechnet Volatilität und maximalen Drawdown der grünen Bundesanleihe 2030, ihres konventionellen Zwillings und der Bund-Referenz (5 Jahre, konstruierte Nullkuponanleihe), je über die volle Historie und über den gemeinsamen Zeitraum ab dem 07.09.2020. Alle Reihen enden am Stichtag, dem letzten Tag des letzten Monats der Adressliste `quellen/bundesbank_kurse.toml`. Es schreibt `baseline_report.md`, `baseline_kennzahlen.png` und `validierung.txt` nach `docs/ergebnisse/baseline/`. Die Daten sind öffentlich; die Ergebnisse stehen mit Quellenangabe im Repo (ADR-0010).

[docs/ergebnisse/baseline/baseline_report.md](docs/ergebnisse/baseline/baseline_report.md)

![Baseline-Kennzahlen: grüne Bundesanleihe 2030, Zwilling und Bund 5 Jahre](docs/ergebnisse/baseline/baseline_kennzahlen.png)

## Datensätze erzeugen

Ein Befehl erzeugt beide Datensätze aus denselben Quellen, dazu die EZB-Zinsstrukturkurve AAA 5 Jahre für die Regression:

```bash
python scripts/analysis/build_dataset.py
```

Das Skript schreibt nach `ergebnis/datensatz/`:

* `regression_monatlich.csv`: je gemeinsamem Monat Log-Rendite der grünen Bundesanleihe und Zinsänderung in Prozentpunkten, nach Monat zugeordnet (ADR-0008, ADR-0010)
* `tagesrenditen_gruen_2030.csv`, `tagesrenditen_zwilling_2030.csv` und `tagesrenditen_bund_5j.csv`: tägliche Log-Renditen nach Beobachtungsdatum; die Regel „Prognose für t nur mit Daten bis t−1“ setzt der Backtest um
* `datenstand.json`: Stichtag, Datenstand und Quelle je Reihe, Zeiträume, Anzahl und fehlende Handelstage

Die Dateien sind Zwischenergebnisse, die das Skript jederzeit neu erzeugt; sie bleiben lokal.

## Backtest-Report

Der Report prüft die VaR- und ES-Prognosen der Baseline im Walk-forward-Backtest nach [ADR-0009](docs/adr/0009-backtesting-methodik.md). Er liest die Tagesrenditen aus `ergebnis/datensatz/` und braucht kein Netz; vorher muss `scripts/analysis/build_dataset.py` gelaufen sein (Abschnitt „Datensätze erzeugen“).

```bash
python scripts/reporting/backtest_report.py
```

Für jeden Tag t berechnet das Skript VaR und ES für einen Handelstag aus den 250 Renditen bis t−1, mit Normalverteilung und mit historischer Simulation, auf den Niveaus 95 % und 99 %. Der Report enthält je Reihe, Zeitraum, Methode und Niveau die erwarteten und beobachteten Überschreitungen mit Kupiec-Test, Christoffersen-Unabhängigkeitstest und Conditional Coverage, den Vergleich von mittlerem Verlust und mittlerer ES-Prognose an Überschreitungstagen und die Basel-Ampel für die letzten 250 Backtest-Tage als Kontext. Die Bund-Referenz erscheint über die volle Historie und auf dem Zeitraum des Anleihepaars.

Der Abschnitt „Modellvergleich“ vergleicht Baseline, EWMA und GARCH(1,1) je Reihe auf ihren gemeinsamen Prognosetagen: QLIKE und MSE mit der Verbesserung gegenüber der Baseline, Normal-VaR- und ES-Backtest je Modell und die GARCH-Schätzungen. Je Reihe zeigt ein Plot die prognostizierte Tagesvolatilität der Modelle gegen den Betrag der Tagesrendite, die Bund-Referenz auf dem Zeitraum des Anleihepaars. Die Deutung steht von Hand geschrieben und datiert in `deutung_modellvergleich.md`; das Skript verlinkt sie und warnt, wenn ihr Stichtag nicht zu den Zahlen passt. Wegen der GARCH-Schätzungen dauert ein Lauf einige Sekunden.

Das Skript schreibt `backtest_report.md` und die Plots `modellvergleich_*.png` nach `docs/ergebnisse/backtest/`.

[docs/ergebnisse/backtest/backtest_report.md](docs/ergebnisse/backtest/backtest_report.md)

## Report grüne Prämie

Der Report beschreibt die Renditedifferenz jedes grünen Bundeswertpapiers zu seinem konventionellen Zwilling (ADR-0010, Ergänzung vom 03.12.2026, R2). Er liest die Bundesbank-Monatsdateien der Adressliste (fehlende werden geladen) und die Zuordnung `quellen/gruene_zwillinge.toml`.

```bash
python scripts/reporting/green_premium_report.py
```

Das Skript prüft zuerst, dass beide Papiere jedes Paars an jedem Tag Kupon und Fälligkeit der Zuordnungsliste haben, und bricht sonst ab. Die Prämie ist die Rendite des grünen Papiers minus die Rendite des Zwillings in Basispunkten, an den Tagen, an denen beide notiert sind; **negativ heißt grüne Prämie**. Tage mit weniger als einem Jahr Restlaufzeit werden gezählt, gehen aber nicht in die Kennzahlen ein. Der Report enthält je Paar Zeitraum, Zahl der Tage, Mittelwert, Median, Minimum, Maximum, Standardabweichung und Anteil der Tage mit grüner Prämie, die nicht enthaltenen Tage, einen Abschnitt zur Rundung der Spalte „Rendite“ und die Grenzen der Auswertung. Die Deutung steht von Hand geschrieben und datiert in `deutung_gruene_praemie.md`; das Skript verlinkt sie und warnt, wenn ihr Stichtag nicht zu den Zahlen passt.

Das Skript schreibt `gruene_praemie_report.md` und die Plots `gruene_praemie_zeitverlauf.png` (ein Feld je Paar) und `gruene_praemie_restlaufzeit.png` (mittlere Prämie je Paar über der mittleren Restlaufzeit) nach `docs/ergebnisse/gruene-praemie/`.

[docs/ergebnisse/gruene-praemie/gruene_praemie_report.md](docs/ergebnisse/gruene-praemie/gruene_praemie_report.md)

## Report Zinssensitivität

Der Report beschreibt, wie stark die Monatsrenditen der grünen Bundesanleihe 2030 mit den Zinsänderungen der EZB-Zinsstrukturkurve AAA (5 Jahre) zusammenhängen. Er ist eine Erklärungsanalyse, keine Prognose ([ADR-0010](docs/adr/0010-oeffentliche-datenquellen.md), E3). Er liest den Regressionsdatensatz aus `ergebnis/datensatz/` und die Fälligkeit aus `quellen/gruene_zwillinge.toml` und braucht kein Netz; vorher muss `scripts/analysis/build_dataset.py` gelaufen sein (Abschnitt „Datensätze erzeugen“).

```bash
python scripts/reporting/interest_sensitivity_report.py
```

Das Skript schätzt r_m = a + b · Δy_m mit kleinsten Quadraten, ohne Verzögerung zwischen Zinsänderung und Rendite (ADR-0008, E1). Ausgewiesen werden die Steigung b (Log-Rendite je Prozentpunkt) mit heteroskedastie-robustem Standardfehler (HC1) und zum Vergleich dem klassischen, das 95-%-Intervall, R², die Zahl der Monate und die Autokorrelation der Residuen. Die Steigung wird mit −D/100 verglichen, D ist die mittlere Restlaufzeit zu Beginn der Renditemonate; bei einer Nullkuponanleihe entspricht sie der Duration. Der Vergleich unterstellt, dass sich die Rendite der Anleihe wie die Fünfjahresrate bewegt; der Report nennt diese und die übrigen Grenzen. Die Deutung steht von Hand geschrieben und datiert in `deutung_zinssensitivitaet.md`.

Das Skript schreibt `zinssensitivitaet_report.md` und das Streudiagramm `zinssensitivitaet_streuung.png` (Punkte nach Restlaufzeit eingefärbt) nach `docs/ergebnisse/zinssensitivitaet/`.

[docs/ergebnisse/zinssensitivitaet/zinssensitivitaet_report.md](docs/ergebnisse/zinssensitivitaet/zinssensitivitaet_report.md)

## Daten

Rohdaten werden nicht committet. Die Skripte laden sie reproduzierbar aus öffentlichen Quellen ([ADR-0010](docs/adr/0010-oeffentliche-datenquellen.md)):

* Bundesbank-Monatsdateien über die committete Adressliste `quellen/bundesbank_kurse.toml`, mit einer Prüfsumme je Monat; welche ISINs gelesen werden, legen das Anleihepaar 2030 und die Zwillingsliste `quellen/gruene_zwillinge.toml` fest
* Bundesbank-Zinsstruktur über den SDMX Web Service der Bundesbank
* EZB-Reihen über die SDMX-Schnittstelle des ECB Data Portal ([ADR-0004](docs/adr/0004-datenzugriff-auf-die-ezb-api.md))

Ergebnisse mit Quellenangabe dürfen veröffentlicht werden und liegen unter `docs/ergebnisse/`. Wie die Daten geladen werden, wie man die Adressliste um neue Monate ergänzt und wo die Daten lokal liegen, beschreibt [docs/datenbeschaffung.md](docs/datenbeschaffung.md).

**Datenhaltung**

Im Repo liegen die Adressliste, die Zwillingsliste und die Kandidatenliste des ersten Spikes (`kandidaten.csv`), aber keine Rohdaten und keine Zwischendateien (`daten/`, `snapshots/`, `ergebnis/`). Ein Pre-commit-Hook in `.githooks/` bricht Commits ab, die solche Dateien enthalten. Dieselbe Prüfung läuft in der CI (`scripts/checks/pruefe_verbotene_dateien.sh`).

## Arbeitsweise

Entwicklung über Issues, Branches und Pull Requests mit automatischen Prüfungen (Linting und Tests). Regeln und der Umgang mit KI-Unterstützung stehen in [CONTRIBUTING.md](CONTRIBUTING.md). Wichtige Entscheidungen stehen als ADRs in [docs/adr/](docs/adr/). Jede Methode ist in eigenen Worten in [docs/methodik.md](docs/methodik.md) erklärt: Zweck, Annahme und bekannte Schwäche.

## Architekturentscheidungen

* [ADR-0001: Fachliche Ausrichtung und Projektumfang](docs/adr/0001-projektziel-und-scope.md) (Datenbasis ersetzt durch ADR-0010)
* [ADR-0002: Datenfrequenz und Auswahl der Untersuchungsobjekte](docs/adr/0002-frequenz-und-etf-stellvertreter.md) (teilweise ersetzt durch ADR-0005 und ADR-0010)
* [ADR-0003: Auswahl der Zeitreihen](docs/adr/0003-auswahl-der-zeitreihen.md) (ersetzt durch ADR-0010)
* [ADR-0004: Datenzugriff auf die EZB-API](docs/adr/0004-datenzugriff-auf-die-ezb-api.md)
* [ADR-0005: Monatsfrequenz und reduzierte Reihenauswahl](docs/adr/0005-monatsfrequenz-und-reihenauswahl.md) (teilweise ersetzt durch ADR-0010)
* [ADR-0006: Zeitstempel, Handelskalender und Periodenaggregation](docs/adr/0006-zeitstempel-und-kalendersync.md) (teilweise ersetzt durch ADR-0010)
* [ADR-0007: Berechnungswährung und Behandlung des Wechselkursrisikos](docs/adr/0007-berechnungswaehrung-und-wechselkursrisiko.md) (gegenstandslos durch ADR-0010)
* [ADR-0008: Veröffentlichungszeitpunkte, Revisionen und historische Datenstände](docs/adr/0008-veroeffentlichungszeitpunkte-revisionen-datenstaende.md)
* [ADR-0009: Backtesting von VaR-, ES- und Volatilitätsprognosen](docs/adr/0009-backtesting-methodik.md)
* [ADR-0010: Öffentliche Datenquellen statt iShares-Exporten](docs/adr/0010-oeffentliche-datenquellen.md)

## Lizenz

Der Code in diesem Repository steht unter der [MIT-Lizenz](LICENSE). Sie ist kurz und weit verbreitet und erlaubt die Wiederverwendung ohne Hürden.

Die Lizenz gilt nur für den eigenen Code. Daten Dritter (Deutsche Bundesbank, EZB) sind nicht Teil des Repos und bleiben unter den Nutzungsbedingungen ihrer Anbieter. Veröffentlichte Ergebnisse nennen die Quelle (ADR-0010).
