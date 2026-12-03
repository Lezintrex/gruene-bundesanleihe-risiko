# Spike: Auswahl der Zeitreihen

Werkzeuge und Quellenstand für den Spike "Auswahl der Zeitreihen". Das Ergebnis steht in
[ADR-0003]
`/climate-risk-tracker/docs/adr/0003-auswahl-der-zeitreihen.md` in diesem Ordner. Der Code hier ist Wegwerfcode für den Spike, kein Produktcode.

## Inhalt
| Datei | Zweck |
|---|---|
| [ADR-0003](../adr/0003-auswahl-der-zeitreihen.md) | Entscheidungsdokument: Regeln, Sichtungsergebnisse, Matrix, Entscheidung |
| `QUELLEN.md` | Stand der Quellenklärung: was belegt und was offen ist |
| `kandidaten.csv` | Longlist der Kandidaten, vom Skript eingelesen |
| `sichtung.py` | Misst Kennzahlen je Kandidat und den gemeinsamen Zeitraum |
| `extrahiere_ishares.py` | Wandelt den iShares-Excel-Export in CSV-Dateien um |

## Einrichtung (einmal pro Klon)
```bash
git config core.hooksPath .githooks        # Schutz gegen versehentliche Daten-Commits
cd docs/spike-zeitreihenauswahl
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Ablauf
1. Daten beschaffen: zwei iShares-Excel-Exporte, GRON und Global Infrastructure, mit `extrahiere_ishares.py` umwandeln.
2. Prüflauf:
   ```bash
   python sichtung.py kandidaten.csv --plots
   ```
   Ausgabe: Kennzahlen je Kandidat, gemeinsamer Zeitraum, Liste der nicht geladenen Reihen.
   Dateien entstehen in `ergebnis/` und `snapshots/` (lokal, nicht im Repo).
3. Am Folgetag wiederholen: `max_abw_vs_vorher` zeigt dann Revisionen der ECB-Reihen.
4. Ergebnisse in `/climate-risk-tracker/docs/adr/0003-auswahl-der-zeitreihen.md` eintragen.

## Kennzahlen im Skript
| Spalte | Bedeutung |
|---|---|
| `jahre` | Länge der Historie |
| `abstand_tage_median` | echte Frequenz (1 = täglich, ca. 30 = monatlich) |
| `luecken_anteil` | fehlende Zeitpunkte gegenüber dem erwarteten Raster |
| `nan_anteil_roh` | fehlende Werte in der Rohreihe |
| `std0_fenster_12m` | Anteil 12-Monats-Fenster ohne Variation (Hinweis auf stufige Reihen) |
| `max_abw_vs_vorher` | größte Abweichung zum letzten Abruf (Revision) |

## Grenzen
- Das Skript wurde mit künstlichen Daten, den iShares-Dateien und am 16.11.2026 mit den ECB-Reihen getestet; 
    alle Abrufe liefen durch. Fehler einzelner Reihen stehen in der Ausgabe unter "Nicht geladen".
- Daten und davon abgeleitete Reihen bleiben lokal (Lizenz, siehe [ADR-0003]).