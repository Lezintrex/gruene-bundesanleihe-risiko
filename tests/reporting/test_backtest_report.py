"""Tests for climate_risk_tracker.reporting.backtest and the script scripts/reporting/backtest_report.py.

The end-to-end test writes short artificial return series in the format of build_dataset.py
into a temporary folder and runs the script on it, without network.
"""

import importlib.util
import json
import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.dataset import BUND, DAILY_FILES, GREEN, STATE_FILE, TWIN
from climate_risk_tracker.analysis.var_evaluation import backtest_tables
from climate_risk_tracker.reporting.backtest import (
    NOT_COMPUTABLE,
    es_table,
    format_number,
    format_test,
    periods_table,
    render_backtest_report,
    traffic_light_table,
    var_table,
)

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "reporting" / "backtest_report.py"


def random_returns(n: int, seed: int) -> pd.Series:
    values = np.random.default_rng(seed).normal(0.0, 0.004, size=n)
    return pd.Series(values, index=pd.bdate_range(end="2024-11-29", periods=n))


@pytest.fixture(scope="module")
def tables():
    series = {"Referenz": random_returns(700, 1), "Paar": random_returns(520, 2)}
    return backtest_tables(series, reference="Referenz", pair="Paar")


# --- formatting --------------------------------------------------------------------------


def test_format_number_is_german():
    assert format_number(4.1308, 2) == "4,13"


@pytest.mark.parametrize(
    ("lr", "p", "text"),
    [
        (4.1308, 0.0421, "**4,13 (p = 0,042)**"),
        (1.0, 0.3173, "1,00 (p = 0,317)"),
        (25.0, 1e-6, "**25,00 (p < 0,001)**"),
        (3.84, 0.05, "3,84 (p = 0,050)"),
        (None, None, NOT_COMPUTABLE),
        (math.nan, math.nan, NOT_COMPUTABLE),
    ],
)
def test_format_test(lr, p, text):
    assert format_test(lr, p) == text


# --- tables -------------------------------------------------------------------------------


def test_tables_have_one_line_per_row(tables):
    table, lights = tables
    # header + separator + rows
    assert len(var_table(table).splitlines()) == 2 + len(table)
    assert len(es_table(table).splitlines()) == 2 + len(table)
    assert len(periods_table(table).splitlines()) == 2 + 3  # reference full, reference on pair period, pair
    assert len(traffic_light_table(lights).splitlines()) == 2 + len(lights)


def test_tables_use_german_labels(tables):
    table, lights = tables
    text = var_table(table)
    assert "| Referenz | Zeitraum Anleihepaar | Normalverteilung | 99 % |" in text
    assert "historische Simulation" in text
    assert "volle Historie" in periods_table(table)
    assert "Normalverteilung" in traffic_light_table(lights)


def test_es_table_shows_dash_without_exceedances():
    row = {"series": "A", "period": "full", "method": "normal", "level": 0.99, "es_days": 0, "mean_loss": math.nan, "mean_es": math.nan}
    assert "| 0 | – | – |" in es_table(pd.DataFrame([row]))


def test_report_sections_and_notes(tables):
    table, lights = tables
    report = render_backtest_report(
        table, lights, created=date(2026, 12, 4), data_note="Daten: Test.", source="Quelle: Test.", reading_notes=["**Extra:** Hinweis."]
    )
    assert report.startswith("# Backtest-Report")
    assert "Erstellt am 04.12.2026. Daten: Test." in report
    headings = ("## Zeiträume", "## VaR-Backtest", "## Expected Shortfall an Überschreitungstagen", "## Basel-Ampel (nur Kontext)", "## Lesehinweise")
    assert all(heading in report for heading in headings)
    assert report.count("Quelle: Test.") == 4
    assert "- **Extra:** Hinweis." in report
    assert report.endswith("\n")


# --- end to end ---------------------------------------------------------------------------


def load_script():
    spec = importlib.util.spec_from_file_location("backtest_report_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_dataset(directory: Path, *, green: int = 520) -> None:
    """Short artificial series in the format of build_dataset.py, all ending on the same day."""
    for (name, n), seed in zip({BUND: 700, GREEN: green, TWIN: 524}.items(), (1, 2, 3), strict=True):
        random_returns(n, seed).rename("log_return").to_csv(directory / DAILY_FILES[name], index_label="date", date_format="%Y-%m-%d")
    state = {"cutoff": "2024-11-30", "as_of": {GREEN: "2024-11-30T00:00:00", TWIN: "2024-11-30T00:00:00", BUND: "2024-12-02T10:15:00+01:00"}}
    (directory / STATE_FILE).write_text(json.dumps(state), encoding="utf-8")


def test_script_writes_report_from_dataset(tmp_path, capsys):
    dataset, target = tmp_path / "datensatz", tmp_path / "backtest"
    dataset.mkdir()
    write_dataset(dataset)
    assert load_script().main(["--datensatz", str(dataset), "--ausgabe", str(target)]) == 0

    report = (target / "backtest_report.md").read_text(encoding="utf-8")
    lines = report.splitlines()
    first_rows = [line for line in lines if line.startswith("| Bund") or line.startswith("| Grüne") or line.startswith("| Zwilling")]
    assert first_rows[0].startswith("| Bund 5 Jahre (konstruiert) | volle Historie |")  # reference first
    assert "| Bund 5 Jahre (konstruiert) | Zeitraum Anleihepaar |" in report
    assert "Stichtag 30.11.2024" in report
    assert "abgerufen am 02.12.2024" in report
    assert "**Teststärke beim Anleihepaar:**" in report
    output = capsys.readouterr().out
    assert "Backtest-Tage Bund 5 Jahre (konstruiert) (full): 450" in output
    assert "Backtest-Tage Grüne Bundesanleihe 2030 (full): 270" in output

    # Model comparison (#49): section after the traffic light, one plot per series, no interpretation yet
    assert report.index("## Basel-Ampel") < report.index("## Modellvergleich (gemeinsame Prognosetage)") < report.index("## Lesehinweise")
    for name in ("modellvergleich_bund_5j.png", "modellvergleich_gruen_2030.png", "modellvergleich_zwilling_2030.png"):
        assert (target / name).stat().st_size > 0
        assert f"]({name})" in report
    assert "Zum Modellvergleich gibt es noch keine Deutung." in report
    assert "Gemeinsame Tage Grüne Bundesanleihe 2030 (full):" in output


def test_script_links_the_dated_interpretation_and_keeps_it(tmp_path):
    dataset, target = tmp_path / "datensatz", tmp_path / "backtest"
    dataset.mkdir()
    target.mkdir()
    write_dataset(dataset)
    interpretation = target / "deutung_modellvergleich.md"
    interpretation.write_text("# Deutung\n\nStichtag: 30.11.2024\n\nEigener Text.\n", encoding="utf-8")
    assert load_script().main(["--datensatz", str(dataset), "--ausgabe", str(target)]) == 0
    report = (target / "backtest_report.md").read_text(encoding="utf-8")
    assert "Deutung zum Stichtag 30.11.2024: [deutung_modellvergleich.md](deutung_modellvergleich.md)" in report
    assert interpretation.read_text(encoding="utf-8").endswith("Eigener Text.\n")  # never written by the script


def test_script_compares_without_garch_for_short_series(tmp_path, capsys):
    dataset, target = tmp_path / "datensatz", tmp_path / "backtest"
    dataset.mkdir()
    write_dataset(dataset, green=500)
    assert load_script().main(["--datensatz", str(dataset), "--ausgabe", str(target)]) == 0
    report = (target / "backtest_report.md").read_text(encoding="utf-8")
    assert "GARCH fehlt (die kürzeste Reihe hat 500 Renditen, GARCH braucht mehr als 500)" in report
    assert "### GARCH-Schätzungen" not in report
    assert "Modellvergleich ohne GARCH:" in capsys.readouterr().out


def test_script_without_dataset_explains_what_to_run(tmp_path, capsys):
    assert load_script().main(["--datensatz", str(tmp_path / "fehlt"), "--ausgabe", str(tmp_path / "out")]) == 1
    assert "build_dataset.py" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()
