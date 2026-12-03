# ADR-0001: Fachliche Ausrichtung und Projektumfang

- **Status:** angenommen
- **Datum:** 2026-11-12
- **Bezug:** Issue #4
- **Geändert:** 2026-11-24 (siehe ADR-0005), 2026-11-30 (offene Punkte zur Backtesting-Methodik, siehe ADR-0009), 2026-12-01 (Datenbasis, siehe ADR-0010)
- **Hinweis:** Die Datenbasis ist durch ADR-0010 ersetzt: Statt ETF-Daten von iShares verwendet das Projekt öffentliche Daten der Deutschen Bundesbank (grüne Bundesanleihe und konventioneller Zwilling, Zinsstruktur) und der EZB.

## Kontext 

Dieses unabhängige Portfolio-Projekt untersucht die Risikoeigenschaften nachhaltiger Finanzanlagen anhand öffentlich verfügbarer Markt- und EZB-Daten. Es liegt an der Schnittstelle von Financial Risk Management, quantitativer Datenanalyse und Softwareentwicklung.

Ziel ist es, etablierte quantitative Risikomodelle praktisch anzuwenden, miteinander zu vergleichen und deren Ergebnisse nachvollziehbar zu dokumentieren.

Die Entwicklungsressourcen sind auf acht Wochen bei durchschnittlich ein bis zwei Stunden täglichem Aufwand begrenzt. Daher liegt der Fokus auf wenigen etablierten Risikomodellen und öffentlich verfügbaren Daten. Kurze Kurshistorien einzelner Green ETFs können die statistische Aussagekraft zusätzlich einschränken.

## Entscheidung 

Untersucht werden die Rendite- und Volatilitätsrisiken eines Green-Bond-ETFs (Zielreihe) und ergänzend eines Infrastruktur-ETFs (Erweiterung), siehe ADR-0003 und ADR-0005.

Der Untersuchungsumfang umfasst:
Zwei ETF-Zeitreihen als Stellvertreter für nachhaltige Anleihen und Infrastruktur.
* Risikokennzahlen: Volatilität, Value-at-Risk (95 % und 99 %), Expected Shortfall sowie maximaler Drawdown.
* Volatilitätsmodelle: historische Volatilität als Baseline, EWMA und GARCH(1,1).
* Walk-forward-Backtesting mit einem rollierenden 250-Handelstage-Fenster und Vergleich der Modellgüte mit der Baseline.
* Ergänzende Analyse historischer Zusammenhänge zwischen Zinsänderungen und ETF-Renditen; diese dient der Erklärung und nicht der Renditeprognose.

Umfang von v0.1: Die erste Version umfasst Datenverarbeitung, Risikokennzahlen, historische Volatilität und EWMA sowie die vergleichende Validierung. GARCH(1,1) ist als Erweiterung vorgesehen. Die Zinsanalyse gehört zum angestrebten Umfang von v0.1. Reicht die verfügbare Entwicklungszeit nicht aus, wird die Abgrenzung durch ein ergänzendes ADR angepasst.

## Nicht-Ziele 

* Prognose zukünftiger ETF-Renditen oder Anlageempfehlungen.
* Vollständige Abbildung sämtlicher finanzieller und klimabezogener Risiken.
* Einsatz von Machine Learning über die vorgesehenen statistischen Modelle hinaus.
* Entwicklung eines produktiven Risikomanagement- oder Handelssystems.
* Dashboard, Datenbank oder produktiver Deployment-Betrieb.
Betrachtete Alternativen
* Renditeprognosen: Werden ausgeschlossen, da der Schwerpunkt auf Risikomessung und -bewertung liegt.
* Weitere Risikokategorien: Werden aufgrund des begrenzten Entwicklungsumfangs zunächst nicht berücksichtigt.
* Machine-Learning-Modelle: Werden zugunsten etablierter und besser interpretierbarer statistischer Verfahren zurückgestellt.
* Ausschließliche Nutzung makroökonomischer EZB-Daten: Wird verworfen, da Marktpreisdaten für die Berechnung der ETF-Risikokennzahlen erforderlich sind.
* Einzelne Wertpapiere statt ETFs: Werden aufgrund des höheren Datenbeschaffungs- und Aufbereitungsaufwands sowie der eingeschränkten Vergleichbarkeit unterschiedlicher Einzeltitel nicht verwendet.

## Konsequenzen

Die begrenzte Auswahl an ETFs ermöglicht eine überschaubare und reproduzierbare Analyse. Der Vergleich einer historischen Baseline mit EWMA und GARCH(1,1) schafft eine Grundlage zur Bewertung unterschiedlicher Modellansätze.

Die Ergebnisse sind durch die Auswahl und Historie der ETFs sowie die getroffenen Modellannahmen eingeschränkt. ETFs bilden die zugrunde liegenden Anlageklassen nur näherungsweise ab. Aus den Ergebnissen lassen sich weder allgemeingültige Aussagen über nachhaltige Anlagen noch deren tatsächliche ökologische Wirkung ableiten.

## Offene Punkte

* ADR-0002: Wahl der Datenfrequenz und Begründung der Verwendung von ETFs als Stellvertreter.
* ADR-0003: Auswahl der konkreten Datenquellen und Untersuchungsobjekte.
* Erledigt (Issue #46): Verteilungsannahmen für die parametrische VaR- und ES-Berechnung, siehe [ADR-0009](0009-backtesting-methodik.md).
* Erledigt (Issue #46): Statistische Validierungsverfahren für das VaR- und ES-Backtesting, siehe [ADR-0009](0009-backtesting-methodik.md).
* Erledigt (Issue #46): Referenzgröße und Verlustfunktionen zur Bewertung der Volatilitätsprognosen, siehe [ADR-0009](0009-backtesting-methodik.md). Da keine Intraday-Daten vorliegen, dient die quadrierte Tagesrendite als Proxy für die Tagesvarianz; die hier zuvor genannte „realisierte Volatilität“ ist in diesem Sinn zu verstehen.
* Auswahl geeigneter Zinsreihen und gegebenenfalls zusätzlicher Indikatoren.