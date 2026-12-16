"""Tests for climate_risk_tracker.reporting.green_premium and scripts/reporting/green_premium_report.py.

The tables are checked against small invented pairs with hand-computed values. The end-to-end
test writes two monthly files in the layout since July 2026, an address list and a pair list
into a temporary folder and runs the script on them, without network.
"""

import hashlib
import importlib.util
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from openpyxl import Workbook

from climate_risk_tracker.analysis.green_premium import green_premium
from climate_risk_tracker.data.bundesbank_kurse import BundesbankPrices
from climate_risk_tracker.data.green_twins import GreenPair
from climate_risk_tracker.reporting.green_premium import (
    INTERPRETATION_FILE,
    MISSING_INTERPRETATION,
    PLOT_MATURITY,
    PLOT_TIME,
    REPORT_FILE,
    ROUNDING_NOTE,
    _tick,
    coverage_table,
    limits,
    maturity_figure,
    render_green_premium_report,
    statistics_table,
    time_figure,
)
from climate_risk_tracker.reporting.model_comparison import interpretation_note

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "reporting" / "green_premium_report.py"

BOBL = GreenPair("Bobl/g 2025", "DE0001030716", "DE0001141828", 0.0, date(2025, 10, 10))
BUND = GreenPair("Bund/g 2030", "DE0001030708", "DE0001102507", 0.0, date(2030, 8, 15))
SOURCE = "Quelle: Deutsche Bundesbank, eigene Berechnungen. Stichtag 30.11.2026."


def rows(pair: GreenPair, yields: dict[str, tuple[float, float]]) -> list[dict]:
    """Rows of green security and twin; yields per day as (green, twin)."""
    result = []
    for day, (green, twin) in yields.items():
        for isin, value in ((pair.green, green), (pair.twin, twin)):
            maturity = pd.Timestamp(pair.maturity)
            result.append({"date": pd.Timestamp(day), "isin": isin, "yield_pct": value, "coupon": pair.coupon, "maturity": maturity})
    return result


@pytest.fixture
def result():
    # Bobl/g 2025: premiums -2 and -4 bp included; +30 bp on 10.10.2024 still included (exactly one year);
    #   +80 bp on 11.10.2024 excluded. Included: -2, -4, +30 -> mean 8, median -2, min -4, max 30.
    # Bund/g 2030: premiums -1, -3 bp; twin listed one day earlier (only twin: 1).
    bobl = rows(BOBL, {"2024-03-01": (2.00, 2.02), "2024-03-04": (2.00, 2.04), "2024-10-10": (2.30, 2.00), "2024-10-11": (2.80, 2.00)})
    bund = rows(BUND, {"2024-03-01": (2.50, 2.51), "2024-03-04": (2.50, 2.53)})
    only_twin = [{"date": pd.Timestamp("2024-02-29"), "isin": BUND.twin, "yield_pct": 2.5, "coupon": 0.0, "maturity": pd.Timestamp(BUND.maturity)}]
    prices = pd.DataFrame(bobl + bund + only_twin).sort_values(["date", "isin"], ignore_index=True)
    gaps = pd.DataFrame(columns=["isin", "date"]).astype({"date": "datetime64[ns]"})
    loaded = BundesbankPrices(prices=prices, trading_days=pd.DatetimeIndex(sorted(prices["date"].unique())), gaps=gaps)
    return green_premium(loaded, [BOBL, BUND])


# --- tables ------------------------------------------------------------------------------


def test_statistics_table_in_basis_points_with_sign(result):
    table = statistics_table(result.statistics)

    lines = table.splitlines()
    assert lines[0].startswith("| Paar | Kupon | Fälligkeit | Von | Bis | Tage | Mittelwert (bp)")
    # Bobl: mean (−2 − 4 + 30)/3 = 8; median −2; share negative 2/3 = 66,7 %
    assert lines[2].startswith("| Bobl/g 2025 | 0,00 % | 10.10.2025 | 01.03.2024 | 10.10.2024 | 3 | +8,00 | -2,00 | -4,00 | +30,00 |")
    assert "| 66,7 % |" in lines[2]
    # Bund: mean −2, std of −1 and −3 with n − 1: sqrt(2) = 1,41; both negative: 100,0 %
    assert lines[3].startswith("| Bund/g 2030 | 0,00 % | 15.08.2030 | 01.03.2024 | 04.03.2024 | 2 | -2,00 | -2,00 | -3,00 | -1,00 | 1,41 | 100,0 % |")


def test_statistics_table_shows_dashes_without_included_days(result):
    statistics = result.statistics.copy()
    statistics.loc[0, ["days", "first", "last"]] = [0, pd.NaT, pd.NaT]

    line = statistics_table(statistics).splitlines()[2]

    assert line == "| Bobl/g 2025 | 0,00 % | 10.10.2025 | – | – | 0 | – | – | – | – | – | – | – |"


def test_coverage_table_counts_the_days_outside_the_statistics(result):
    lines = coverage_table(result.statistics).splitlines()

    assert lines[2] == "| Bobl/g 2025 | DE0001030716 | DE0001141828 | 1 | 0 | 0 | 0 | 0 |"
    assert lines[3] == "| Bund/g 2030 | DE0001030708 | DE0001102507 | 0 | 1 | 0 | 0 | 0 |"


def test_limits_name_the_shortest_pair(result):
    text = " ".join(limits(result.statistics))

    assert "Das kürzeste Paar (Bund/g 2030) hat 2 Tage" in text
    for topic in ("Liquidität", "Sicherer Hafen", "Rundung", "Keine Aussage über Ursachen"):
        assert topic in text


# --- figures -----------------------------------------------------------------------------


def test_time_figure_has_one_panel_per_pair_and_hides_the_rest(result):
    daily = {**result.daily, "Drittes Paar": result.daily["Bund/g 2030"]}

    figure = time_figure(daily, title="Titel", source=SOURCE)

    visible = [ax for ax in figure.axes if ax.get_visible()]
    assert [ax.get_title(loc="left") for ax in visible] == ["Bobl/g 2025", "Bund/g 2030", "Drittes Paar"]
    assert len(figure.axes) == 4
    assert SOURCE in [text.get_text() for text in figure.texts]


def test_time_figure_draws_excluded_days_separately(result):
    figure = time_figure(result.daily, title="Titel")

    bobl, bund = figure.axes[:2]
    # zero line, included line, excluded line; Bund has no excluded day
    assert len(bobl.get_lines()) >= 3
    excluded = bobl.get_lines()[2]
    assert list(excluded.get_ydata()) == pytest.approx([80.0])


def test_time_figure_axis_covers_included_days_only(result):
    # Included premiums span -4 to +30 bp; the excluded +80 bp would flatten every panel.
    figure = time_figure(result.daily, title="Titel")

    low, high = figure.axes[0].get_ylim()
    assert low < -4
    assert 30 < high < 80
    assert figure.axes[1].get_ylim() == (low, high)


def test_time_figure_requires_a_pair():
    with pytest.raises(ValueError, match="no pair"):
        time_figure({}, title="Titel")


def test_maturity_figure_places_one_point_per_pair(result):
    figure = maturity_figure(result.statistics, title="Titel", source=SOURCE)

    points = figure.axes[0].collections[0].get_offsets()
    expected = result.statistics[["mean_remaining_years", "mean_bp"]].to_numpy()
    np.testing.assert_allclose(points, expected)
    assert [text.get_text() for text in figure.axes[0].texts] == ["2025", "2030"]


def test_maturity_figure_moves_labels_of_neighbouring_points_apart(result):
    # Same position as in the real data: 2033 and 2035 lie about one year and 0.02 bp apart.
    statistics = pd.DataFrame(
        {
            "pair": ["Bund/g 2033", "Bund/g 2035", "Bund/g 2031"],
            "maturity": pd.to_datetime(["2033-02-15", "2035-02-15", "2031-08-15"]),
            "mean_remaining_years": [8.0, 9.0, 7.3],
            "mean_bp": [-0.64, -0.62, -1.17],
            "days": [914, 419, 1334],
        }
    )

    figure = maturity_figure(statistics, title="Titel")

    renderer = figure.canvas.get_renderer()
    boxes = [text.get_window_extent(renderer) for text in figure.axes[0].texts]
    assert not any(a.overlaps(b) for i, a in enumerate(boxes) for b in boxes[i + 1 :])


def test_maturity_figure_leaves_out_pairs_without_included_days(result):
    statistics = result.statistics.copy()
    statistics.loc[0, "days"] = 0

    figure = maturity_figure(statistics, title="Titel")

    assert [text.get_text() for text in figure.axes[0].texts] == ["2030"]


def test_maturity_figure_requires_a_pair_with_days(result):
    statistics = result.statistics.assign(days=0)

    with pytest.raises(ValueError, match="no pair with included days"):
        maturity_figure(statistics, title="Titel")


# --- report ------------------------------------------------------------------------------


def test_report_contains_sections_sign_images_and_interpretation(result):
    report = render_green_premium_report(
        result,
        created=date(2026, 12, 15),
        cutoff=pd.Timestamp("2026-11-30"),
        source=SOURCE,
        images=[("Zeitverlauf", PLOT_TIME), ("Restlaufzeit", PLOT_MATURITY)],
        interpretation="Deutung zum Stichtag 30.11.2026: [x](x)",
    )

    assert report.startswith("# Grüne Prämie")
    assert "Erstellt am 15.12.2026." in report
    assert "Stichtag 30.11.2026 (ADR-0010)" in report
    assert "**Negativ: grüne Prämie**" in report
    headings = [line for line in report.splitlines() if line.startswith("## ")]
    assert headings == [
        "## Kennzahlen je Paar",
        "## Nicht enthaltene Tage",
        "## Zeitverlauf",
        "## Prämie über der Restlaufzeit",
        "## Rundung",
        "## Grenzen",
        "## Deutung",
    ]
    assert f"![Zeitverlauf]({PLOT_TIME})" in report
    assert f"![Restlaufzeit]({PLOT_MATURITY})" in report
    assert ROUNDING_NOTE in report
    assert report.count(SOURCE) == 2
    assert report.endswith("Deutung zum Stichtag 30.11.2026: [x](x)\n")


def test_interpretation_note_uses_own_text_when_missing(tmp_path):
    note = interpretation_note(tmp_path / INTERPRETATION_FILE, pd.Timestamp("2026-11-30"), missing=MISSING_INTERPRETATION)

    assert note == "Zur grünen Prämie gibt es noch keine Deutung."


# --- script, end to end ------------------------------------------------------------------

HEADER = (
    "ISIN",
    "Kupon",
    "Bezeichnung\n1)",
    "Fälligkeit",
    "Rest-\nlaufzeit\nJ/M",
    "Emissions-\nvolumen\n(Mrd. EUR)",
    "Kurs 2)",
    "Rendite\nin %",
    "Kurs plus\nStückzinsen",
)


def write_month(path: Path, days: dict[str, list[tuple[str, float, datetime, float]]]) -> Path:
    """Monthly file in the layout since July 2026; rows (isin, coupon, maturity, yield)."""
    workbook = Workbook()
    workbook.remove(workbook.active)
    for day, bonds in days.items():
        sheet = workbook.create_sheet(day)
        sheet.append((f"Kurse/Renditen börsennotierter Bundeswertpapiere vom {day}",))
        sheet.append(HEADER)
        for isin, coupon, maturity, value in bonds:
            sheet.append((isin, coupon, "TEST", maturity, "3/9", 10, 95.0, value, 95.0))
    workbook.save(path)
    return path


def run_script(tmp_path: Path, pair_lines: str) -> tuple[int, Path]:
    daten = tmp_path / "daten"
    daten.mkdir()
    bund = datetime(2030, 8, 15)
    files = [
        write_month(daten / "2026-10-excel-data.xlsx", {"30.10.2026": [(BUND.green, 0, bund, 2.50), (BUND.twin, 0, bund, 2.52)]}),
        write_month(daten / "2026-11-excel-data.xlsx", {"02.11.2026": [(BUND.green, 0, bund, 2.51), (BUND.twin, 0, bund, 2.52)]}),
    ]
    entries = [
        f'[[monat]]\nmonat = "{f.name[:7]}"\nurl = "https://www.bundesbank.de/resource/blob/1/ab/CD/{f.name}"\n'
        f'sha256 = "{hashlib.sha256(f.read_bytes()).hexdigest()}"\n'
        for f in files
    ]
    manifest = tmp_path / "kurse.toml"
    manifest.write_text("\n".join(entries), encoding="utf-8")
    pairs = tmp_path / "paare.toml"
    pairs.write_text(pair_lines, encoding="utf-8")
    output = tmp_path / "ausgabe"

    spec = importlib.util.spec_from_file_location("green_premium_report_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    code = module.main(["--quellen", str(manifest), "--paare", str(pairs), "--daten", str(daten), "--ausgabe", str(output)])
    return code, output


PAIR_2030 = '[[paar]]\nname = "Bund/g 2030"\ngruen = "DE0001030708"\nzwilling = "DE0001102507"\nkupon = 0.0\nfaelligkeit = 2030-08-15\n'


def test_script_writes_report_and_plots(tmp_path):
    code, output = run_script(tmp_path, PAIR_2030)

    assert code == 0
    report = (output / REPORT_FILE).read_text(encoding="utf-8")
    # premiums: (2.50 − 2.52) * 100 = −2, (2.51 − 2.52) * 100 = −1 -> mean −1,50
    assert "| Bund/g 2030 | 0,00 % | 15.08.2030 | 30.10.2026 | 02.11.2026 | 2 | -1,50 |" in report
    assert "Stichtag 30.11.2026" in report
    assert MISSING_INTERPRETATION in report
    assert (output / PLOT_TIME).stat().st_size > 0
    assert (output / PLOT_MATURITY).stat().st_size > 0


def test_script_links_dated_interpretation_and_keeps_it(tmp_path):
    output = tmp_path / "ausgabe"
    output.mkdir()
    text = "# Deutung\n\nStichtag: 30.11.2026\n\nEin Satz.\n"
    (output / INTERPRETATION_FILE).write_text(text, encoding="utf-8")

    code, output = run_script(tmp_path, PAIR_2030)

    assert code == 0
    report = (output / REPORT_FILE).read_text(encoding="utf-8")
    assert f"Deutung zum Stichtag 30.11.2026: [{INTERPRETATION_FILE}]({INTERPRETATION_FILE})" in report
    assert (output / INTERPRETATION_FILE).read_text(encoding="utf-8") == text


def test_script_stops_on_wrong_assignment(tmp_path, capsys):
    wrong = PAIR_2030.replace("2030-08-15", "2031-08-15")

    code, output = run_script(tmp_path, wrong)

    assert code == 1
    assert "PairMismatchError" in capsys.readouterr().err
    assert not (output / REPORT_FILE).exists()


@pytest.mark.parametrize(("value", "label"), [(-2.0, "-2"), (-0.5, "-0,5"), (-1e-12, "0"), (2.5, "2,5"), (0.0, "0")])
def test_axis_labels_drop_needless_decimals_and_minus_zero(value, label):
    assert _tick(value) == label
