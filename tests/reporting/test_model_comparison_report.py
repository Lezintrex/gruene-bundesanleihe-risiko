"""Tests for climate_risk_tracker.reporting.model_comparison (issue #49).

The tables come from ``comparison_tables`` on short synthetic series with small windows and
a fixed GARCH estimator, as in tests/analysis/test_model_comparison.py.
"""

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from matplotlib.figure import Figure

from climate_risk_tracker.analysis.backtest import HistoricalVolatility
from climate_risk_tracker.analysis.model_comparison import MODEL_BASELINE, MODEL_EWMA, MODEL_GARCH, comparison_tables
from climate_risk_tracker.analysis.var_evaluation import backtest_tables
from climate_risk_tracker.analysis.volatility_models import EWMAVolatility, GarchEstimate, GARCHVolatility
from climate_risk_tracker.reporting.backtest import render_backtest_report
from climate_risk_tracker.reporting.model_comparison import (
    INTERPRETATION_FILE,
    MSE_SCALE,
    comparison_figure,
    es_table,
    garch_table,
    interpretation_note,
    loss_table,
    periods_table,
    render_comparison_section,
    var_table,
)

REFERENCE, PAIR = "Referenz", "Paar"


def returns(n: int, seed: int) -> pd.Series:
    values = np.random.RandomState(seed).normal(0.0, 0.004, n)
    return pd.Series(values, index=pd.bdate_range(end="2024-06-28", periods=n))


def fixed(history: pd.Series) -> GarchEstimate:
    return GarchEstimate(omega=1e-6, alpha=0.1, beta=0.8, last_variance=4e-6, converged=True)


SMALL_MODELS = {
    MODEL_BASELINE: lambda: HistoricalVolatility(5),
    MODEL_EWMA: lambda: EWMAVolatility(window=5),
    MODEL_GARCH: lambda: GARCHVolatility(min_history=10, estimator=fixed),
}


@pytest.fixture(scope="module")
def tables():
    series = {REFERENCE: returns(120, 1), PAIR: returns(60, 2)}
    return comparison_tables(series, reference=REFERENCE, pair=PAIR, models=SMALL_MODELS)


def section(tables, **kwargs) -> str:
    arguments = {"source": "Quelle: Test.", "images": [("Bild Paar", "paar.png")], "interpretation": "Deutung: Test."}
    return render_comparison_section(tables, **{**arguments, **kwargs})


# --- Tables ---------------------------------------------------------------------------


def test_periods_table(tables):
    lines = periods_table(tables.losses).splitlines()
    assert len(lines) == 2 + 3  # header, rule, reference full and pair, pair full
    assert lines[2].startswith("| Referenz | volle Historie |")
    assert lines[3].startswith("| Referenz | Zeitraum Anleihepaar |")
    assert lines[4].endswith("| 50 |")  # pair: positions 10 to 59


def test_loss_table_scales_mse_and_signs_improvements(tables):
    lines = loss_table(tables.losses).splitlines()
    assert len(lines) == 2 + len(tables.losses)
    row = tables.losses[(tables.losses["series"] == PAIR) & (tables.losses["model"] == MODEL_EWMA)].iloc[0]
    line = next(line for line in lines if line.startswith("| Paar | volle Historie | EWMA |"))
    cells = [cell.strip() for cell in line.strip("|").split("|")]
    assert cells[3] == f"{row.qlike:.4f}".replace(".", ",")
    assert cells[5] == f"{row.mse * MSE_SCALE:.4f}".replace(".", ",")  # percent^4
    sign = "+" if row.qlike_improvement > 0 else "-"
    assert cells[4] == sign + f"{abs(row.qlike_improvement):.4f}".replace(".", ",")
    baseline = next(line for line in lines if line.startswith("| Paar | volle Historie | Baseline |"))
    assert "| 0,0000 |" in baseline  # zero without sign


def test_var_and_es_tables_have_one_line_per_row(tables):
    assert len(var_table(tables.var).splitlines()) == 2 + len(tables.var)
    assert len(es_table(tables.var).splitlines()) == 2 + len(tables.var)
    assert "| Paar | volle Historie | GARCH | 99 % |" in var_table(tables.var)


def test_garch_table(tables):
    lines = garch_table(tables.garch).splitlines()
    assert len(lines) == 2 + 2
    # Fixed estimator: alpha + beta = 0.9 in every estimate, no problem estimates
    assert lines[3].startswith("| Paar |")
    assert "| 0 (0) | 0,900 bis 0,900 | 0 |" in lines[3]


# --- Interpretation -------------------------------------------------------------------


def test_interpretation_missing(tmp_path):
    assert interpretation_note(tmp_path / INTERPRETATION_FILE, pd.Timestamp("2026-11-30")) == "Zum Modellvergleich gibt es noch keine Deutung."


def test_interpretation_for_the_same_cutoff(tmp_path):
    path = tmp_path / INTERPRETATION_FILE
    path.write_text("# Deutung\n\nStichtag: 30.11.2026\n\nText.\n", encoding="utf-8")
    note = interpretation_note(path, pd.Timestamp("2026-11-30"))
    assert note == f"Deutung zum Stichtag 30.11.2026: [{INTERPRETATION_FILE}]({INTERPRETATION_FILE})"


def test_interpretation_for_another_cutoff_warns(tmp_path):
    path = tmp_path / INTERPRETATION_FILE
    path.write_text("Stichtag: 31.10.2026\n", encoding="utf-8")
    note = interpretation_note(path, pd.Timestamp("2026-11-30"))
    assert note.startswith("**Achtung:**") and "31.10.2026" in note and "30.11.2026" in note


def test_interpretation_without_cutoff_warns(tmp_path):
    path = tmp_path / INTERPRETATION_FILE
    path.write_text("Nur Text.\n", encoding="utf-8")
    assert "nennt keinen Stichtag" in interpretation_note(path, pd.Timestamp("2026-11-30"))


# --- Section and report ---------------------------------------------------------------


def test_section_headings_images_and_notes(tables):
    text = section(tables)
    headings = (
        "## Modellvergleich (gemeinsame Prognosetage)",
        "### Verlustfunktionen",
        "### VaR-Backtest je Modell (Normalverteilung)",
        "### Expected Shortfall je Modell an Überschreitungstagen",
        "### GARCH-Schätzungen",
        "### Prognosen gegen den Betrag der Tagesrendite",
        "### Hinweise",
        "### Deutung",
    )
    positions = [text.index(heading) for heading in headings]
    assert positions == sorted(positions)
    assert "![Bild Paar](paar.png)" in text
    assert "**positiv: Modell besser**" in text
    assert "Wurzel des Proxys" in text and "**Mittelwertannahme:**" in text
    assert text.endswith("Deutung: Test.")
    assert text.count("Quelle: Test.") == 5


def test_section_without_garch(tables):
    without = tables._replace(garch=tables.garch.iloc[0:0])
    text = section(without, without_garch="zu kurz")
    assert "GARCH fehlt (zu kurz)" in text and "ab dem 251. Tag" in text
    assert "### GARCH-Schätzungen" not in text


def test_report_places_the_section_before_the_reading_notes(tables):
    table, lights = backtest_tables({REFERENCE: returns(700, 1), PAIR: returns(520, 2)}, reference=REFERENCE, pair=PAIR)
    arguments = {"created": date(2026, 12, 15), "data_note": "Daten: Test.", "source": "Quelle: Test."}
    without = render_backtest_report(table, lights, **arguments)
    with_section = render_backtest_report(table, lights, **arguments, comparison=section(tables))
    assert "## Modellvergleich" not in without
    assert with_section.index("## Basel-Ampel") < with_section.index("## Modellvergleich") < with_section.index("## Lesehinweise")
    # Everything outside the new section stays as it was
    start, end = with_section.index("## Modellvergleich"), with_section.index("## Lesehinweise")
    assert with_section[:start] + with_section[end:] == without


# --- Figure ---------------------------------------------------------------------------


def test_comparison_figure(tables, tmp_path):
    figure = comparison_figure(tables.forecasts[PAIR], title="Paar", source="Quelle: Test.")
    assert isinstance(figure, Figure)
    ax = figure.axes[0]
    assert [line.get_label() for line in ax.get_lines()] == [f"{m}: prognostizierte Tagesvolatilität" for m in SMALL_MODELS]
    # Lines in percent: sigma * 100
    np.testing.assert_allclose(ax.get_lines()[0].get_ydata(), tables.forecasts[PAIR][MODEL_BASELINE]["sigma"] * 100)
    figure.savefig(tmp_path / "plot.png")
    assert (tmp_path / "plot.png").stat().st_size > 0


def test_comparison_figure_errors(tables):
    forecasts = tables.forecasts[PAIR]
    with pytest.raises(ValueError, match="no model"):
        comparison_figure({}, title="x")
    with pytest.raises(ValueError, match="same days"):
        comparison_figure({MODEL_BASELINE: forecasts[MODEL_BASELINE], MODEL_EWMA: forecasts[MODEL_EWMA].iloc[1:]}, title="x")
    with pytest.raises(ValueError, match="at most"):
        comparison_figure({str(i): forecasts[MODEL_BASELINE] for i in range(4)}, title="x")


def test_interpretation_file_name():
    assert Path(INTERPRETATION_FILE).suffix == ".md"
