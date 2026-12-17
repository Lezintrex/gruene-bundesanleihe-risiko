"""Tests for climate_risk_tracker.reporting.interest_sensitivity and scripts/reporting/interest_sensitivity_report.py.

The tables are checked against the hand example of tests/analysis/test_interest_sensitivity.py
(slope -1.6, intercept 1.3, HC1 variance of the slope 0.0072, classic 0.02). The end-to-end
test writes a small synthetic dataset with ``write_datasets`` and runs the script on it,
without network; the maturity comes from the committed pair list.
"""

import importlib.util
import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from matplotlib.figure import Figure

from climate_risk_tracker.analysis.dataset import GREEN, SOURCE_TEXT, YIELD, daily_returns, regression_dataset, write_datasets
from climate_risk_tracker.analysis.interest_sensitivity import CHANGE, RETURN, compare_with_duration, fit
from climate_risk_tracker.analysis.monthly import CommonMonths
from climate_risk_tracker.reporting.interest_sensitivity import (
    INTERPRETATION_FILE,
    MISSING_INTERPRETATION,
    PLOT_FILE,
    REPORT_FILE,
    _num,
    duration_table,
    limits,
    render_interest_sensitivity_report,
    result_table,
    scatter_figure,
)

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "reporting" / "interest_sensitivity_report.py"
MONTHS = pd.DatetimeIndex(["2024-01-31", "2024-02-29", "2024-03-31", "2024-04-30"])
HAND = pd.DataFrame({RETURN: [3.0, 1.0, 0.0, -2.0], CHANGE: [-1.0, 0.0, 1.0, 2.0]}, index=MONTHS)
REMAINING = pd.Series([100.0, 200.0, 140.0, 200.0], index=MONTHS)  # D = 160, so -D/100 = -1.6 = b


@pytest.fixture
def hand():
    result = fit(HAND)
    return result, compare_with_duration(result, REMAINING)


def load_script():
    spec = importlib.util.spec_from_file_location("interest_sensitivity_report_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- tables ---------------------------------------------------------------------------


def test_result_table_shows_estimates_errors_and_sample(hand):
    table = result_table(hand[0])
    assert table.startswith("| Größe | Wert | Erläuterung |")
    assert "| Steigung b | -1,6000 | Log-Rendite je Prozentpunkt Zinsänderung |" in table
    assert f"| Standardfehler von b, HC1 (Hauptausweis) | {math.sqrt(0.0072):.4f}".replace(".", ",") in table  # 0,0849
    assert f"| Standardfehler von b, klassisch (Vergleich) | {math.sqrt(0.02):.4f}".replace(".", ",") in table  # 0,1414
    assert "| Konstante a | 130,000 % |" in table  # intercept 1.3 as a return in percent
    assert "| R² | 0,98 |" in table  # 1 - 0.2 / 13 = 0.9846
    assert "| Monate | 4 | Januar 2024 bis April 2024 |" in table


def test_duration_table_compares_slope_and_duration(hand):
    table = duration_table(hand[1])
    assert "| Mittlere Restlaufzeit D | 160,00 Jahre |" in table
    assert "| Vergleichswert −D/100 | -1,6000 |" in table
    assert "| Implizite Duration −100·b | 160,00 Jahre |" in table
    assert "| Verhältnis b / (−D/100) | 1,00 |" in table
    assert "| −D/100 im 95-%-Intervall von b | ja |" in table
    low = -1.6 - 1.959963984540054 * math.sqrt(0.0072)  # -1.7663
    assert f"| 95-%-Intervall von b | {low:.4f}".replace(".", ",") in table


def test_duration_table_says_no_when_the_comparison_lies_outside(hand):
    comparison = compare_with_duration(hand[0], pd.Series(100.0, index=MONTHS))
    assert "| −D/100 im 95-%-Intervall von b | nein |" in duration_table(comparison)


def test_numbers_never_show_minus_zero_and_nan_as_dash():
    assert _num(-0.00001, 4) == "0,0000"
    assert _num(-0.07, 4) == "-0,0700"
    assert _num(float("nan"), 2) == "–"


def test_limits_name_the_assumption_and_the_sample(hand):
    text = " ".join(limits(hand[0]))
    assert "Parallelverschiebung" in text
    assert "nicht geprüft" in text
    assert "4 Monate" in text
    assert "keine Renditen voraus" in text


# --- figure ---------------------------------------------------------------------------


def test_scatter_figure_has_points_both_lines_and_a_legend(hand):
    result, comparison = hand
    fig = scatter_figure(HAND, result, comparison, REMAINING, title="Titel", source="Quelle: Test")
    assert isinstance(fig, Figure)
    ax = fig.axes[0]
    assert len(ax.collections) == 1  # one scatter, coloured by remaining maturity
    assert len(ax.collections[0].get_offsets()) == 4
    lines = {line.get_gid(): line for line in ax.get_lines() if line.get_gid()}
    assert set(lines) == {"geschaetzt", "vergleich"}
    # Lines in percent: both slopes are -1.6 * 100 here, and both pass through the intercept 1.3 * 100
    for line in lines.values():
        slope, intercept = np.polyfit(line.get_xdata(), line.get_ydata(), 1)
        assert (slope, intercept) == pytest.approx((-160.0, 130.0))
    labels = [text.get_text() for text in fig.legends[0].get_texts()]
    assert labels == ["Geschätzt: b = -1,6000", "Vergleich −D/100 = -1,6000 (D = 160,00 Jahre)"]
    assert len(fig.axes) == 2  # plot and colour bar


# --- report ---------------------------------------------------------------------------


def test_report_has_sections_in_order_with_sources_and_gaps(hand):
    result, comparison = hand
    common = CommonMonths(
        months=MONTHS,
        start=MONTHS[0],
        end=MONTHS[-1],
        start_limited_by=(GREEN,),
        end_limited_by=(YIELD,),
        gaps=pd.DatetimeIndex(["2024-02-29"]),
    )
    report = render_interest_sensitivity_report(
        result,
        comparison,
        common,
        created=date(2026, 12, 17),
        cutoff=pd.Timestamp("2026-11-30"),
        as_of={GREEN: pd.Timestamp("2026-11-30"), YIELD: pd.Timestamp("2026-12-01T10:00")},
        sources={name: SOURCE_TEXT[name] for name in (GREEN, YIELD)},
        maturity=pd.Timestamp("2030-08-15"),
        source="Quelle: Test.",
        image=("Streuung", PLOT_FILE),
        interpretation=MISSING_INTERPRETATION,
    )
    headings = [line for line in report.splitlines() if line.startswith("#")]
    assert headings == [
        "# Zinssensitivität der grünen Bundesanleihe 2030",
        "## Datengrundlage",
        "## Modell",
        "## Ergebnis",
        "## Vergleich mit der Duration",
        "## Streudiagramm",
        "## Grenzen",
        "## Deutung",
    ]
    assert "Erstellt am 17.12.2026. Stichtag 30.11.2026." in report
    assert f"- {YIELD}: {SOURCE_TEXT[YIELD]}, Datenstand 01.12.2026" in report
    assert f"Beginn begrenzt durch {GREEN}, Ende durch {YIELD}. Lücken: Februar 2024." in report
    assert "Fälligkeit der Anleihe: 15.08.2030" in report
    assert f"]({PLOT_FILE})" in report
    assert report.endswith(MISSING_INTERPRETATION + "\n")


# --- script ---------------------------------------------------------------------------


def write_dataset(directory: Path, months: int = 12) -> None:
    """Synthetic month ends: zero-coupon price of the 2030 bond from a yield path, plus the ECB yield."""
    rng = np.random.default_rng(50)
    month_ends = pd.date_range("2023-12-31", periods=months + 1, freq="ME")
    ecb = 2.0 + np.cumsum(rng.normal(0.0, 0.2, len(month_ends)))
    remaining = (pd.Timestamp("2030-08-15") - month_ends).days.to_numpy() / 365.25
    price = 100 * np.exp(-remaining * ecb / 100)
    regression = regression_dataset(
        pd.Series(price, index=month_ends), pd.Series(ecb, index=month_ends), as_of_green="2024-12-31", as_of_yield="2025-01-02"
    )
    days = pd.DatetimeIndex(["2024-12-30", "2024-12-31"])
    daily = daily_returns(
        pd.Series([100.0, 100.1], index=days),
        pd.Series([100.0, 100.2], index=days),
        pd.Series([2.0, 2.01], index=days),
        as_of_prices="2024-12-31",
        as_of_bund="2025-01-02",
    )
    write_datasets(regression, daily, directory, cutoff=pd.Timestamp("2024-12-31"))


def test_script_writes_report_and_plot(tmp_path, capsys):
    dataset, target = tmp_path / "datensatz", tmp_path / "zinssensitivitaet"
    write_dataset(dataset)
    assert load_script().main(["--datensatz", str(dataset), "--ausgabe", str(target)]) == 0

    report = (target / REPORT_FILE).read_text(encoding="utf-8")
    assert (target / PLOT_FILE).stat().st_size > 0
    assert "Stichtag 31.12.2024" in report
    assert "| Monate | 12 | Januar 2024 bis Dezember 2024 |" in report
    assert "Fälligkeit der Anleihe: 15.08.2030" in report  # from quellen/gruene_zwillinge.toml
    assert MISSING_INTERPRETATION in report
    output = capsys.readouterr().out
    assert "Monate: 12 (01/2024 bis 12/2024)" in output
    assert "Autokorrelation der Residuen" in output


def test_script_slope_is_close_to_minus_duration_for_a_zero_coupon_price(tmp_path, capsys):
    # The price follows ln P = -T * y exactly, so b is close to -D/100 (T falls only slightly within a year).
    dataset, target = tmp_path / "datensatz", tmp_path / "zinssensitivitaet"
    write_dataset(dataset)
    assert load_script().main(["--datensatz", str(dataset), "--ausgabe", str(target)]) == 0
    assert "| −D/100 im 95-%-Intervall von b | ja |" in (target / REPORT_FILE).read_text(encoding="utf-8")


def test_script_links_the_dated_interpretation_and_keeps_it(tmp_path):
    dataset, target = tmp_path / "datensatz", tmp_path / "zinssensitivitaet"
    write_dataset(dataset)
    target.mkdir()
    interpretation = target / INTERPRETATION_FILE
    interpretation.write_text("# Deutung\n\nStichtag: 31.12.2024\n\nEigener Text.\n", encoding="utf-8")
    assert load_script().main(["--datensatz", str(dataset), "--ausgabe", str(target)]) == 0
    report = (target / REPORT_FILE).read_text(encoding="utf-8")
    assert f"Deutung zum Stichtag 31.12.2024: [{INTERPRETATION_FILE}]({INTERPRETATION_FILE})" in report
    assert interpretation.read_text(encoding="utf-8").endswith("Eigener Text.\n")  # never written by the script


def test_script_without_dataset_explains_what_to_run(tmp_path, capsys):
    assert load_script().main(["--datensatz", str(tmp_path / "fehlt"), "--ausgabe", str(tmp_path / "out")]) == 1
    assert "build_dataset.py" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_script_without_the_bond_in_the_pair_list(tmp_path, capsys):
    dataset = tmp_path / "datensatz"
    write_dataset(dataset)
    pairs = tmp_path / "paare.toml"
    pairs.write_text(
        '[[paar]]\nname = "Bobl/g 2025"\ngruen = "DE0001030716"\nzwilling = "DE0001141828"\nkupon = 0.00\nfaelligkeit = 2025-10-10\n',
        encoding="utf-8",
    )
    code = load_script().main(["--datensatz", str(dataset), "--paare", str(pairs), "--ausgabe", str(tmp_path / "out")])
    assert code == 1
    assert "Keine Fälligkeit für DE0001030708" in capsys.readouterr().err
