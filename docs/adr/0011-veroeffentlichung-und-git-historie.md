# ADR-0011: Veröffentlichung und Git-Historie

- **Status:** angenommen
- **Datum:** 2026-12-27
- **Bezug:** Issue #54
- **Ergänzt:** ADR-0010 (offener Punkt Git-Historie)

## Kontext

ADR-0010 schließt die Veröffentlichung von Werten aus, die aus iShares-Daten abgeleitet wurden (K2). Im Rahmen von Issue #103 und PR #114 wurden diese Werte am 03.12.2026 aus den aktuellen Dateien und GitHub-Texten entfernt. Die Git-Historie wurde dabei nicht verändert.

In Commits vor PR #114 befinden sich K2-Werte in unterschiedlichen Fassungen und Formulierungen in rund 13 Dateien, darunter README, mehrere ADRs, `datenbeschaffung.md`, Spike-Dateien und `kandidaten.csv`. Auch außerhalb der Git-Historie sind diese Inhalte auf GitHub weiterhin einsehbar: in den Diffs früherer Pull Requests sowie in der Bearbeitungshistorie von PR #75 und #78 und Issue #9 (sowie #11 und #76). Bereits veröffentlichte PR-Diffs lassen sich nachträglich nicht ändern.

Zusätzlich enthält Commit `e5d4320` vom 27.11.2026 die private E-Mail-Adresse des Autors. Eine Suche über alle Commits nach Zugangsdaten, Schlüsseln, Tokens und Passwörtern ergab dagegen keine entsprechenden Treffer.

Der bisherige Repository-Name `climate-risk-tracker` beschreibt den Schwerpunkt auf grünen Bundeswertpapieren und deren Zwillingen nur unzureichend. Die Paket- und Distributionsnamen `climate_risk_tracker` beziehungsweise `climate-risk-tracker` bleiben bestehen. In Issue #52 wurde entschieden, Imports, Tests und `pyproject.toml` kurz vor dem Release nicht mehr umzubauen.

## Entscheidung

Die öffentliche Projektversion wird in einem neuen GitHub-Repository mit dem Namen `gruene-bundesanleihe-risiko` veröffentlicht. Das bisherige Repository `climate-risk-tracker` bleibt als privates Archiv mit seiner vollständigen Historie, Issues, Pull Requests, Reviews und CI-Läufen bestehen. Einsicht in das Archiv ist auf Anfrage per Einladung möglich.

Die neue Git-Historie beginnt mit einem neuen Ausgangs-Commit, dessen Dateistand dem geprüften Commit `60bd166` nach PR #114 vom 03.12.2026 entspricht. Dieser Stand wurde im Rahmen von PR #114 auf K2-Freiheit geprüft. An diesen Ausgangs-Commit schließen sich die 25 Commits von #115 bis #147 inhaltlich unverändert an. Ihre Nachrichten, Daten und Autoren bleiben erhalten; die Commit-Hashes ändern sich durch das Umschreiben der Historie. Die GitHub-Signaturen der ursprünglichen Commits bleiben dabei nicht erhalten.

Der Ausgangs-Commit wird mit dem Dateistand von `60bd166` und einer neuen Commit-Nachricht erstellt. Die ursprüngliche Historie vor diesem Stand wird nicht übernommen.

Der Tag `v0.1.0` wird im neuen Repository auf den letzten Commit der neuen Historie gesetzt, der ADR-0011 enthält. Die Versionsnummer bleibt `0.1.0`. Damit zeigt der Tag im neuen Repository auf einen anderen Commit als im Archiv (`95e16ce`). Das Release wird im neuen Repository neu angelegt.

Issues und Pull Requests werden künftig im neuen Repository geführt. Die noch offenen Issues #51 und #83 werden dorthin übertragen. Verweise auf ältere Issue- und PR-Nummern in Dokumentation und Commit-Nachrichten beziehen sich weiterhin auf das private Archiv.

Das Paket und die Distribution behalten ihre bisherigen Namen. Der neue Repository-Name ändert keine Importpfade oder Installationsnamen.

## Betrachtete Alternativen

**Gesamte Historie übernehmen und K2-Werte nachträglich ersetzen (A1).** Mit `git filter-repo --replace-text` könnten bekannte K2-Werte in allen historischen Commits ersetzt und die private E-Mail-Adresse über eine Mailmap anonymisiert werden. Dagegen spricht, dass die Werte in wechselnden Fassungen und Formulierungen vorkommen. Eine vollständige Ersetzungsliste wäre fehleranfällig; übersehene Stellen könnten veröffentlicht werden. Zudem würden die Inhalte früherer Commits nachträglich verändert, während die Diffs der alten Pull Requests auf GitHub weiterhin bestehen blieben.

**Das bisherige Repository privat lassen und nur Einladungen vergeben (B).** Dadurch bliebe die vollständige Projektgeschichte einschließlich Issues und Pull Requests erhalten. Es gäbe jedoch keinen öffentlich zugänglichen Link für den Lebenslauf. Jede interessierte Person benötigte ein GitHub-Konto und eine Einladung. Außerdem wären die K2-Werte in der Historie für eingeladene Personen weiterhin sichtbar.

**Das bisherige Repository öffentlich machen (C).** Damit wären alle Issues, Pull Requests und Commits direkt zugänglich. Diese Variante widerspricht jedoch ADR-0010, weil K2-Werte in historischen Commits und GitHub-Diffs verbleiben. Zusätzlich würde die private E-Mail-Adresse aus Commit `e5d4320` veröffentlicht.

## Konsequenzen

Die neue Repository-Version bietet einen öffentlichen Link für Bewerbungen und Präsentationen. Ihr Name beschreibt den Projektgegenstand genauer. Durch den geprüften Ausgangsstand nach PR #114 und die inhaltlich unveränderte Übernahme der folgenden Commits wird die Vorgabe aus ADR-0010 für die veröffentlichte Historie eingehalten.

Die neue Historie enthält nicht den vollständigen Entwicklungsverlauf. Commits aus M0 und M1 bis zum 03.12.2026 sowie die zugehörigen Issues, Pull Requests, Reviews und CI-Läufe bleiben ausschließlich im privaten Archiv. Wer den vollständigen Entwicklungsverlauf nachvollziehen möchte, kann auf Anfrage eingeladen werden.

Issue- und PR-Nummern aus der Zeit vor dem Umzug können im neuen Repository erneut vergeben werden. GitHub verlinkt Nummern wie `#123` in Commit-Nachrichten automatisch auf gleichnummerierte Issues im jeweiligen Repository. Solche Verweise können deshalb im neuen Repository auf andere Issues zeigen als ursprünglich beabsichtigt. Die README weist auf das private Archiv und die Möglichkeit der Einsicht auf Anfrage hin.

Durch das Umschreiben der Historie ändern sich die Commit-Hashes. Die ursprünglichen GitHub-Signaturen und die Kennzeichnung „Verified“ bleiben nicht erhalten.

Das Release `v0.1.0` wird im neuen Repository auf dem Stand mit ADR-0011 neu angelegt. Der Tag zeigt damit auf einen anderen Commit als im Archiv. Branch-Schutz, Squash-Merge und CI werden dort entsprechend der bisherigen Projektkonfiguration eingerichtet.

## Offene Punkte

- Die neue Historie nach dem Umschreiben auf K2-Werte und die private E-Mail-Adresse prüfen; im Ausgangsbaum und in allen übernommenen Commits dürfen keine entsprechenden Treffer verbleiben (Issue #54).
- Das neue Repository zunächst privat anlegen und erst nach erfolgreicher Prüfung öffentlich schalten (Issue #54).
- Release `v0.1.0`, Branch-Schutz, Squash-Merge und CI im neuen Repository einrichten (Issue #54).
- Den Zwei-Minuten-Test mit einer Person durchführen (Issue #54).