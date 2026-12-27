# gruene-bundesanleihe-risiko

Dieses Projekt ist ein Showcase für meine Bewerbung. Es soll meine strukturierte Arbeitsweise, mein Code-Verständnis und meinen Umgang mit generativer KI zeigen.

## Auf einen Blick

**Frage:** Wie unterscheiden sich Markt- und Zinsrisiko der grünen Bundesanleihe 2030 von ihrem konventionellen Zwilling und einer Bundesanleihe-Referenz? Lässt sich über mehrere Zwillingspaare hinweg einen Renditeabschlag grüner Bundesanleihen beobachten?

**Methode:** Auswertung öffentlicher Bundesbank- und EZB-Daten. Vergleich einer historischen Volatilitäts-Baseline mit EWMA und GARCH(1,1) im Walk-forward-Backtest unter Verwendung ausschließlich bis zum Vortag verfügbarer Daten. Validierung mit VaR- und ES-Backtests sowie QLIKE und MSE.

**Ergebnis:**

* **Risiko:** Die grüne Bundesanleihe 2030 und ihr Zwilling weisen nahezu dasselbe Risiko auf (Volatilität 5,89 % gegenüber 5,88 %, Drawdown ebenfalls fast gleich).
* **Modelle:** EWMA und GARCH verbessern die Varianzprognose gegenüber der Baseline bei allen Reihen. Welches Modell besser ist, hängt von der Reihe ab; ein statistischer Signifikanztest fehlt. Alle Modelle unterschätzen den Expected Shortfall.
* **Grüne Prämie:** Grüne Bundesanleihen rentieren an fast allen Beobachtungstagen geringfügig niedriger als ihre Zwillinge. Bei den Paaren 2030, 2031 und 2050 nimmt der Abstand im Zeitverlauf ab.
* **Zinsrisiko:** Die Änderung der Fünfjahresrate erklärt 90 % der Streuung der Monatsrenditen; die implizite Duration von 6,62 Jahren liegt nahe an der mittleren Restlaufzeit von 6,83 Jahren. Die grüne Prämie macht beim Paar 2030 nur rund 0,15 % des Kurswerts aus, ein Zinsanstieg um einen Prozentpunkt dagegen rund 6,4 % Kursverlust.

Gemessen werden Markt- und Zinsrisiko sowie die grüne Prämie, kein Klimarisiko. Die EZB-Reihen CSEC und SHSS messen das Volumen grüner Anleihen und werden in v0.1 nicht ausgewertet (Issue #51). Das Repository hieß bis zur Veröffentlichung „climate-risk-tracker“; der Paketname `climate_risk_tracker` stammt aus dieser Zeit. Die öffentliche Historie beginnt mit dem Stand vom 03.12.2026. Issues, Pull Requests und die frühere Historie liegen in einem privaten Archiv und können auf Anfrage eingesehen werden; Issue- und PR-Nummern in Doku und Commit-Nachrichten beziehen sich auf dieses Archiv ([ADR-0011](docs/adr/0011-veroeffentlichung-und-git-historie.md)).

## Kernergebnisse

Stichtag 30.11.2026. Alle Daten sind öffentlich; Quelle: Deutsche Bundesbank, EZB-Statistiken, eigene Berechnungen ([ADR-0010](docs/adr/0010-oeffentliche-datenquellen.md)).

| Frage | Ergebnis | Deutung | Report |
|---|---|---|---|
| Unterscheidet sich das Risiko von grüner Anleihe und Zwilling? | Volatilität p. a. 5,89 % gegen 5,88 %, maximaler Drawdown −23,27 % gegen −23,25 % (1.588 gemeinsame Tage) | Das Markt- und Verlustrisiko ist praktisch identisch; ein eigenständiger Risikounterschied der grünen Anleihe ist nicht erkennbar. | [Baseline](docs/ergebnisse/baseline/baseline_report.md) |
| Schlagen EWMA und GARCH die Baseline? | QLIKE-Verbesserung gegenüber der Baseline: Bund-Referenz EWMA +0,0928, GARCH +0,0969; grüne Anleihe EWMA +0,0969, GARCH +0,0841 (positiv: Modell besser; ohne Signifikanztest) | Beide Modelle verbessern die Varianzprognose; welches besser abschneidet, hängt von der betrachteten Reihe ab. Ohne Signifikanztest ist die Verbesserung deskriptiv zu verstehen. | [Backtest](docs/ergebnisse/backtest/backtest_report.md), [Deutung](docs/ergebnisse/backtest/deutung_modellvergleich.md) |
| Ist der VaR auf 99 % kalibriert? | Normal-VaR der Baseline bei allen Reihen abgelehnt (Kupiec); GARCH bei der Bund-Referenz nicht abgelehnt (p = 0,069); beim Anleihepaar Teststärke nur rund 0,37 | Die Kalibrierung gelingt nicht durchgehend; bei GARCH für die Bund-Referenz liegt der p-Wert mit 0,069 nahe am 5-%-Signifikanzniveau. Beim Anleihepaar ist auch eine Nicht-Ablehnung wegen der geringen Teststärke von rund 0,37 bis 0,38 kein Beleg guter Kalibrierung. | [Backtest](docs/ergebnisse/backtest/backtest_report.md) |
| Gibt es eine grüne Prämie? | Renditedifferenz an 99,5 bis 100 % der Tage negativ; Mittelwert je Paar −0,62 bis −5,84 Basispunkte, Paar 2030 −2,14 Basispunkte | Grüne Bundeswertpapiere weisen fast durchgehend geringfügig niedrigere Renditen auf als ihre Zwillinge. Die Differenz belegt jedoch nicht, dass sie auf eine Zahlungsbereitschaft für das grüne Label zurückgeht; auch Unterschiede bei Liquidität und Emissionsvolumen können sie beeinflussen. | [Grüne Prämie](docs/ergebnisse/gruene-praemie/gruene_praemie_report.md), [Deutung](docs/ergebnisse/gruene-praemie/deutung_gruene_praemie.md) |
| Wie zinssensitiv ist die grüne Anleihe? | Steigung −0,0662 (95-%-Intervall mit HC1 −0,0721 bis −0,0604), implizite Duration 6,62 gegen mittlere Restlaufzeit 6,83 Jahre, R² = 0,90, 74 Monate | Die Veränderung der Fünfjahresrate erklärt einen großen Teil der monatlichen Renditevariation (R² = 0,90); die implizite Duration von 6,62 Jahren liegt nahe an der mittleren Restlaufzeit von 6,83 Jahren. Beim Paar 2030 entspricht die grüne Prämie rund 0,15 % des Kurswerts, gegenüber einem Kursverlust von rund 6,4 % bei einem Zinsanstieg um einen Prozentpunkt. | [Zinssensitivität](docs/ergebnisse/zinssensitivitaet/zinssensitivitaet_report.md), [Deutung](docs/ergebnisse/zinssensitivitaet/deutung_zinssensitivitaet.md) |

![Prognostizierte Tagesvolatilität von Baseline, EWMA und GARCH für die Bund-Referenz gegen den Betrag der Tagesrendite](docs/ergebnisse/backtest/modellvergleich_bund_5j.png)

Die EWMA- und GARCH-Prognosen reagieren stärker auf Veränderungen der Tagesrenditen als die geglättete Baseline; die Abbildung zeigt damit die Anpassung der prognostizierten Volatilität an wechselnde Marktbewegungen, nicht jedoch einen statistisch signifikanten Modellvorteil.

## Grenzen

* **Einzelne Anleihe mit sinkender Duration:** Die Restlaufzeit der Zielanleihe sinkt von rund zehn auf unter vier Jahre; damit sinken Zinsrisiko und Volatilität über die Zeit. Die Zinsregression schätzt eine einzige Steigung über diesen Zeitraum (ADR-0010, E1 und E3).
* **Kurze Historie, geringe Teststärke:** rund 1.590 Tagesrenditen ab September 2020, davon rund 1.340 Backtest-Tage. Eine um die Hälfte zu hohe Überschreitungsrate beim 99-%-VaR erkennt der Kupiec-Test für grüne Anleihe und Zwilling nur mit einer Wahrscheinlichkeit von 0,36 bis 0,38; ein nicht abgelehnter Test ist dort kein Beleg guter Kalibrierung. Die Aussage zur Kalibrierung trägt die Bund-Referenz mit rund 7.200 Backtest-Tagen (ADR-0009, Ergänzung vom 03.12.2026).
* **Konstruierte Referenzanleihe:** Die Bund-Referenz ist eine aus der Spot-Rate berechnete Nullkuponanleihe, kein handelbares Papier. Die Bundesbank veröffentlicht die Spot-Rate mit zwei Nachkommastellen; die Tagesrenditen liegen deshalb auf einem Raster.
* **Unterschiedlicher Messzeitpunkt:** Bundesbank-Daten beruhen auf Referenzkursen um die Mittagszeit, die EZB-Kurve wird später am Tag gemessen.
* **Anderer Anleihekorb in der Regression:** Die EZB-Kurve bildet AAA-Staatsanleihen des Euroraums ab, nicht allein Bundeswertpapiere.
* **Vorläufige Werte:** EZB-Reihen können vorläufige Werte enthalten; sie werden behalten und beim Laden gemeldet (ADR-0008). Spätere Änderungen historischer Bundesbank-Werte erkennt das Projekt nicht.
* **Quadrierte Tagesrendite als Proxy:** QLIKE und MSE vergleichen die Varianzprognose mit der quadrierten Tagesrendite. Der Proxy ist verrauscht; die Rangfolge der Modelle gilt nur im Erwartungswert, und ein Signifikanztest der Verlustdifferenzen (Diebold-Mariano) liegt nicht vor (ADR-0009, E4).
* **Eigenes Schätzfenster für GARCH:** GARCH wird auf einem wachsenden Fenster ab 500 Renditen geschätzt, Baseline und EWMA auf rollierenden 250. Der Modellvergleich beginnt deshalb erst am 501. Handelstag; die Baseline-Zahlen dort weichen vom Backtest ab Tag 251 ab. Beim Anleihepaar liegen viele GARCH-Schätzungen an der Randgrenze (ADR-0009, Ergänzungen vom 03.12. und 15.12.2026).
* **Normalverteilung:** Die ES-Prognosen liegen bei allen Modellen unter dem mittleren Verlust an den Überschreitungstagen.
* **Grüne Prämie ist nicht nur das grüne Label:** Grünes Papier und Zwilling unterscheiden sich auch in Emissionsvolumen und Liquidität (Paar 2030: 11 gegen 33,5 Mrd. EUR). Die Auswertung ist deskriptiv und zerlegt die Differenz nicht in Ursachen.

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

Die Datenbasis folgt [ADR-0010](docs/adr/0010-oeffentliche-datenquellen.md). Sie ersetzt die iShares-ETFs aus [ADR-0003](docs/adr/0003-auswahl-der-zeitreihen.md) und [ADR-0005](docs/adr/0005-monatsfrequenz-und-reihenauswahl.md), deren Nutzungsbedingungen keine Veröffentlichung abgeleiteter Ergebnisse erlauben. Die Reihen wurden im Spike zur Veröffentlichung (Issue #92) nach vorab festgelegten Kriterien ausgewählt: Vorgehen und Bewertung in [docs/spike-veroeffentlichung/](docs/spike-veroeffentlichung/), Ergebnis in ADR-0010. Global Infrastructure, die frühere Erweiterung, entfällt ohne Ersatz. Der erste Spike zur Zeitreihenauswahl (Issue #6, [docs/spike-zeitreihenauswahl/](docs/spike-zeitreihenauswahl/)) bleibt als Historie erhalten.

**Was die Kontextgrößen messen**

CSEC und SHSS messen das Volumen grüner Anleihen im Euroraum, kein Klimarisiko. Sie sollen den Risikokennzahlen nach v0.1 deskriptiv gegenübergestellt werden und gehen nicht als Faktor in ein Modell ein (Issue #51). Mit 74 Monatsrenditen (Oktober 2020 bis November 2026) trägt die Regression nur einen Faktor.

**Grüne Prämie statt Greenium-Faktor**

Die einschlägigen Studien zum Greenium (Renditeabschlag grüner gegenüber vergleichbaren konventionellen Anleihen) beruhen auf Einzelanleihedaten eines kostenpflichtigen Anbieters. Die Zwillingspaare machen eine freie Messung möglich: Die Bundesbank veröffentlicht für jedes grüne Bundeswertpapier und seinen konventionellen Zwilling mit gleichem Kupon und gleicher Fälligkeit täglich die Rendite. Die Differenz wird für alle zehn Paare seit 2020 als Zeitreihe beschrieben (Issue #104, ADR-0010, Ergänzung vom 03.12.2026), nicht als Faktor modelliert. Über Ursachen sagt sie nichts.

## Stand

**Läuft** (Details zu jeder Methode in [docs/methodik.md](docs/methodik.md))

* **Daten:** Clients für die SDMX-Schnittstellen von EZB und Bundesbank, Einleser der Bundesbank-Monatsdateien mit Adressliste und Prüfsummen, gemeinsamer Stichtag aller Quellen, Prüfung der Tagesreihen, Snapshots der EZB-Reihen
* **Kennzahlen:** Log-Renditen, Renditen der konstruierten Nullkuponanleihe, Monatsendwerte, Volatilität und maximaler Drawdown
* **Risikoprognose:** Walk-forward-Rahmen mit Daten bis t−1; historischer und Normal-VaR und -ES; Baseline, EWMA und GARCH(1,1)
* **Validierung:** Kupiec-, Christoffersen- und Conditional-Coverage-Test, Basel-Ampel, QLIKE und MSE auf gemeinsamen Prognosetagen
* **Grüne Prämie:** Renditedifferenz aller zehn grünen Bundeswertpapiere seit 2020 zu ihren Zwillingen
* **Zinssensitivität:** Regression der Monatsrenditen auf die Fünfjahresrate mit HC1-Standardfehler und Vergleich mit der Duration
* **Projekt:** Tests, Linting und CI, ADR-0001 bis ADR-0011, drei Spikes, Methodik-Dokument

**Geplant**

* Nach v0.1: deskriptive Gegenüberstellung mit CSEC und SHSS (#51); offene Punkte aus ADR-0009 (Diebold-Mariano-Test, Student-t-Verteilung, Sensitivität von λ) und eine durationsgewichtete Zinsregression

## Reproduzieren

Python 3.14 (in der CI getestet).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
git config core.hooksPath .githooks   # Schutz gegen versehentliche Daten-Commits
```

Tests: `pytest`. Tests gegen die echten Schnittstellen von EZB und Bundesbank laufen nur auf Wunsch mit `pytest -m integration`.

| Schritt | Befehl | Ausgabe | Netz |
|---|---|---|---|
| 1. Datensätze | `python scripts/analysis/build_dataset.py` | `ergebnis/datensatz/` (lokal, nicht im Repo) | ja |
| 2. Baseline-Report | `python scripts/reporting/baseline_report.py` | `docs/ergebnisse/baseline/` | ja |
| 3. Backtest-Report mit Modellvergleich | `python scripts/reporting/backtest_report.py` | `docs/ergebnisse/backtest/` | nein, braucht Schritt 1 |
| 4. Report grüne Prämie | `python scripts/reporting/green_premium_report.py` | `docs/ergebnisse/gruene-praemie/` | nur für fehlende Monatsdateien |
| 5. Report Zinssensitivität | `python scripts/reporting/interest_sensitivity_report.py` | `docs/ergebnisse/zinssensitivitaet/` | nein, braucht Schritt 1 |
| optional: EZB-Snapshots | `python scripts/data/snapshot_ecb.py` | `snapshots/ezb/` (lokal) | ja |

Alle Reihen enden am Stichtag, dem letzten Tag des letzten Monats der Adressliste `quellen/bundesbank_kurse.toml`. Bereits geladene Monatsdateien unter `daten/bundesbank/` werden nur gegen ihre Prüfsumme geprüft. Die Deutungen in den Ergebnisordnern sind von Hand geschrieben und datiert; die Skripte verlinken sie und warnen, wenn ihr Stichtag nicht zu den Zahlen passt. Wie man die Adressliste um neue Monate ergänzt, beschreibt [docs/datenbeschaffung.md](docs/datenbeschaffung.md).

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

## Daten

Rohdaten werden nicht committet. Die Skripte laden sie reproduzierbar aus öffentlichen Quellen ([ADR-0010](docs/adr/0010-oeffentliche-datenquellen.md)):

* Bundesbank-Monatsdateien über die committete Adressliste `quellen/bundesbank_kurse.toml`, mit einer Prüfsumme je Monat; welche ISINs gelesen werden, legen das Anleihepaar 2030 und die Zwillingsliste `quellen/gruene_zwillinge.toml` fest
* Bundesbank-Zinsstruktur über den SDMX Web Service der Bundesbank
* EZB-Reihen über die SDMX-Schnittstelle des ECB Data Portal ([ADR-0004](docs/adr/0004-datenzugriff-auf-die-ezb-api.md))

Ergebnisse mit Quellenangabe dürfen veröffentlicht werden und liegen unter `docs/ergebnisse/`. Wie die Daten geladen werden, wie man die Adressliste um neue Monate ergänzt und wo die Daten lokal liegen, beschreibt [docs/datenbeschaffung.md](docs/datenbeschaffung.md).

**Datenhaltung**

Im Repo liegen die Adressliste, die Zwillingsliste und die Kandidatenliste des ersten Spikes (`kandidaten.csv`), aber keine Rohdaten und keine Zwischendateien (`daten/`, `snapshots/`, `ergebnis/`). Ein Pre-commit-Hook in `.githooks/` bricht Commits ab, die solche Dateien enthalten. Dieselbe Prüfung läuft in der CI (`scripts/checks/pruefe_verbotene_dateien.sh`).

## Arbeitsweise

Entwicklung über Issues, Branches und Pull Requests mit automatischen Prüfungen (Linting und Tests). Regeln und der Umgang mit KI-Unterstützung stehen in [CONTRIBUTING.md](CONTRIBUTING.md). Wichtige Entscheidungen stehen als ADRs in [docs/adr/](docs/adr/). Jede Methode ist in eigenen Worten in [docs/methodik.md](docs/methodik.md) erklärt: Was, Warum, Alternative und Grenzen.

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
* [ADR-0011: Veröffentlichung und Git-Historie](docs/adr/0011-veroeffentlichung-und-git-historie.md)

## Lizenz

Der Code in diesem Repository steht unter der [MIT-Lizenz](LICENSE). Sie ist kurz und weit verbreitet und erlaubt die Wiederverwendung ohne Hürden.

Die Lizenz gilt nur für den eigenen Code. Daten Dritter (Deutsche Bundesbank, EZB) sind nicht Teil des Repos und bleiben unter den Nutzungsbedingungen ihrer Anbieter. Veröffentlichte Ergebnisse nennen die Quelle (ADR-0010).
