# Mitarbeit und Arbeitsweise

Dieses Projekt wird über Issues, Branches und Pull Requests entwickelt, auch als Einzelprojekt.

## Ablauf
1. Jede Arbeit beginnt mit einem Issue (Vorlage Feature oder Spike).
   Ausnahme: Tippfehler und Formatierung in Doku, ohne inhaltliche Änderung.
2. Pro Issue ein Branch: `<präfix>/<kurzer-name>`. Erlaubte Präfixe:
   `feature/`, `fix/`, `docs/`, `chore/`. Nur Kleinbuchstaben, Ziffern und
   Bindestriche (ASCII).
3. Pro Branch ein Pull Request, in der Beschreibung `Closes #<Nr>`.
4. Der PR-Titel folgt Conventional Commits (siehe unten), weil der
   Squash-Merge ihn als Commit-Nachricht übernimmt.
5. Gemergt wird per Squash, sobald die CI grün ist und ich den Diff selbst
   gelesen habe. Nie direkt auf `main` pushen. Das erzwingt GitHub über den Branch-Schutz (PR-Pflicht, Check "checks" muss grün sein).

## Spikes
- Ein Spike hat eine feste Zeitbox von 4 Stunden. Verlängerung nur mit Begründung im Issue.
- Die Entscheidungsregeln (Kriterien, Rückfallregeln) werden vor der Sichtung der Ergebnisse
  in einem eigenen Commit abgelegt. Danach werden sie nicht mehr angepasst.
- Das Ergebnis steht in einem ADR oder in einer Notiz unter `docs/`.

## Commits und PR-Titel
Conventional Commits: `feat:`, `fix:`, `docs:`, `chore:`, `test:`.
Beispiel: `feat: EZB-SDMX-Client`. Kleine Commits mit klarer Nachricht.
Branch-Präfix (`feature/`) und Commit-Typ (`feat:`) sind zwei getrennte Dinge.

## Qualität
- Jede Berechnung bekommt einen Test, bei Finanzformeln gegen von Hand gerechnete Werte.
- `ruff check .`, `ruff format --check .` und `pytest` müssen lokal und in der CI bestehen.
- Die Abdeckung messe ich lokal mit `pytest --cov=climate_risk_tracker --cov-branch`. Eine Mindest-Coverage in der CI
  ist bewusst nicht Pflicht, solange der Code klein ist. Ich prüfe das neu, sobald mehrere Module existieren.

## Umgang mit KI
- KI darf Code und Tests vorschlagen. Ich prüfe jeden Vorschlag, bevor er in einen Pull Request geht.
- Was ich nicht erklären kann, kommt nicht ins Repo.
- Architekturentscheidungen (ADRs) und die Deutung von Ergebnissen schreibe ich selbst.
- Bei Finanzmethodik achte ich besonders auf Zukunftsinformation in den Daten, Annualisierung und Vorzeichen bei Verlusten.
- Im Pull Request halte ich im Abschnitt "Einsatz von KI" in einem Satz fest, wo KI geholfen hat.