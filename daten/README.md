# Lokale Daten

Dieser Ordner enthält Rohdaten, die **nie** ins Repo gehören. Im Repo liegt nur diese Datei.

Erwartete Dateien:

| Datei | Inhalt |
|---|---|
| `bundesbank/JJJJ-MM-excel-data.xlsx` | Bundesbank-Monatsdateien „Kurse und Renditen börsennotierter Bundeswertpapiere“; werden von `load_prices` bzw. `scripts/data/bundesbank_abgleich.py` nach der Adressliste `quellen/bundesbank_kurse.toml` geladen und gegen deren Prüfsumme geprüft (ADR-0010) |

Die Dateien muss niemand von Hand ablegen: `scripts/analysis/build_dataset.py` und `scripts/reporting/baseline_report.py` laden fehlende Monate selbst. Wie das abläuft, wie die Adressliste gepflegt wird und unter welchen Bedingungen die Daten genutzt werden dürfen, steht in [`docs/datenbeschaffung.md`](../docs/datenbeschaffung.md).

Ein Ordner `ishares/` aus der Zeit vor ADR-0010 wird nicht mehr verwendet und kann gelöscht werden.

`.gitignore`, der Pre-commit-Hook (`git config core.hooksPath .githooks`) und die CI verhindern, dass Dateien aus diesem Ordner committet werden.
