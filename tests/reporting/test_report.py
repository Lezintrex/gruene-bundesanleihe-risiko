"""Unit tests for climate_risk_tracker.reporting.report.

The input table is built by baseline_table from two small invented series, so the
tests also check that report and table fit together. Expected numbers are taken from
the table and only their formatting is checked here; the measures are tested in
test_metrics.py and test_baseline.py.
"""

from datetime import date

import matplotlib
import pandas as pd
import pytest

from climate_risk_tracker.analysis.baseline import SeriesInput, baseline_table
from climate_risk_tracker.data.validation import validate_daily
from climate_risk_tracker.reporting.report import (
    SERIES_COLORS,
    baseline_figure,
    format_percent,
    markdown_table,
    render_report,
    write_report,
)


def series(*values: float, start: str = "2024-01-01") -> pd.Series:
    return pd.Series(values, index=pd.bdate_range(start, periods=len(values)), dtype="float64")


GREEN = SeriesInput("Green", series(100, 110, 121, 110, 121, 133.1, start="2024-01-03"))
SECOND = SeriesInput("Second", series(50, 50, 50, 40, 60, 60, 60, 60))
THIRD = SeriesInput("Third", series(1, 2, 3, 4, 5, start="2024-01-03"))


NOTE = "Daten: erfunden."


@pytest.fixture
def table() -> pd.DataFrame:
    return baseline_table([GREEN, SECOND])


# --- small helpers -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("fraction", "text"),
    [(0.0612, "6,12 %"), (-0.2, "-20,00 %"), (0.0, "0,00 %"), (1.23456, "123,46 %")],
)
def test_format_percent_is_german(fraction, text):
    assert format_percent(fraction) == text


# --- markdown_table ----------------------------------------------------------------


def test_markdown_table_has_header_separator_and_one_line_per_row(table):
    lines = markdown_table(table).splitlines()
    assert lines[0].startswith("| Reihe | Zeitraum | Von |")
    assert lines[1].count("|") == lines[0].count("|")
    assert len(lines) == 2 + len(table)


def test_markdown_table_marks_series_and_period_in_every_line(table):
    rows = markdown_table(table).splitlines()[2:]
    assert [r.split(" | ")[0:2] for r in rows] == [
        ["| Green", "volle Historie"],
        ["| Second", "volle Historie"],
        ["| Green", "gemeinsamer Zeitraum"],
        ["| Second", "gemeinsamer Zeitraum"],
    ]


def test_markdown_table_formats_numbers_and_dates(table):
    second_full = markdown_table(table).splitlines()[3]
    row = table.iloc[1]
    assert f"| {format_percent(row.volatility)} | -20,00 % |" in second_full
    assert "| 2024-01-01 | 2024-01-10 | 7 |" in second_full


def test_markdown_table_says_when_a_drawdown_has_not_recovered():
    # 100, 90, 80 ends in its drawdown: no recovery date, the text instead.
    falling = SeriesInput("Falling", series(100, 90, 80))
    line = markdown_table(baseline_table([falling])).splitlines()[2]
    assert line.endswith("| nicht erholt |")


# --- baseline_figure ---------------------------------------------------------------


def test_figure_has_one_panel_per_measure_and_no_second_axis(table):
    fig = baseline_figure(table)
    assert [ax.get_title(loc="left") for ax in fig.axes] == ["Volatilität p. a.", "Maximaler Drawdown"]


def test_figure_legend_names_the_series(table):
    fig = baseline_figure(table)
    assert [t.get_text() for t in fig.legends[0].get_texts()] == ["Green", "Second"]


def test_figure_bar_heights_match_the_table(table):
    fig = baseline_figure(table)
    for ax, column in zip(fig.axes, ("volatility", "max_drawdown"), strict=True):
        for container, name in zip(ax.containers, ("Green", "Second"), strict=True):
            expected = table[table["series"] == name][column].tolist()  # full, then common
            assert [bar.get_height() for bar in container] == pytest.approx(expected)


def test_figure_colours_follow_series_order(table):
    fig = baseline_figure(table)
    for container, color in zip(fig.axes[0].containers, SERIES_COLORS[:2], strict=True):
        assert matplotlib.colors.to_hex(container[0].get_facecolor()) == color


def test_figure_gives_a_third_series_the_third_colour():
    fig = baseline_figure(baseline_table([GREEN, SECOND, THIRD]))
    colours = [matplotlib.colors.to_hex(c[0].get_facecolor()) for c in fig.axes[0].containers]
    assert colours == list(SERIES_COLORS) == ["#257de0", "#f47230", "#00b894"]


def test_figure_names_the_common_period(table):
    labels = [t.get_text() for t in baseline_figure(table).axes[0].get_xticklabels()]
    assert labels[1] == "gemeinsamer Zeitraum\n03.01.2024 bis 10.01.2024"


def test_figure_title_can_be_set(table):
    assert baseline_figure(table, title="Beispiel").get_suptitle() == "Beispiel"


def test_figure_rejects_more_series_than_colours():
    fourth = SeriesInput("Fourth", series(5, 4, 3, 4, 5, start="2024-01-03"))
    with pytest.raises(ValueError, match="at most 3 series"):
        baseline_figure(baseline_table([GREEN, SECOND, THIRD, fourth]))


def test_figure_shows_the_source_below_the_legend(table):
    fig = baseline_figure(table, source="Quelle: Testbank")
    (source,) = [t for t in fig.texts if t.get_text() != fig.get_suptitle()]
    assert source.get_text() == "Quelle: Testbank"
    source_y = source.get_position()[1]
    legend_y = fig.legends[0].get_bbox_to_anchor().transformed(fig.transFigure.inverted()).y0
    assert source_y < legend_y


def test_figure_without_source_has_no_source_line(table):
    fig = baseline_figure(table)
    assert [t.get_text() for t in fig.texts] == [fig.get_suptitle()]


# --- render_report -----------------------------------------------------------------


def test_report_contains_table_image_and_common_period(table):
    report = render_report(table, created=date(2026, 11, 26), data_note=NOTE, image="plot.png")
    assert report.startswith("# Baseline-Report\n")
    assert "Erstellt am 26.11.2026. Daten: erfunden.\n" in report
    assert markdown_table(table) in report
    assert "![Baseline-Kennzahlen](plot.png)" in report
    assert "03.01.2024 bis 10.01.2024" in report


def test_report_has_no_currency_column_or_note(table):
    # All series are in EUR since ADR-0010 (issue #102).
    report = render_report(table, created=date(2026, 11, 26), data_note=NOTE)
    assert "Währung" not in report


def test_report_leaves_out_image_and_checks_when_not_given(table):
    report = render_report(table, created=date(2026, 11, 26), data_note=NOTE)
    assert "![" not in report
    assert "## Datenprüfung" not in report


def test_report_counts_validation_findings(table):
    findings = {s.name: validate_daily(s.values, kind="value") for s in (GREEN, SECOND)}
    report = render_report(table, created=date(2026, 11, 26), data_note=NOTE, findings=findings, validation_file="v.txt")
    assert "## Datenprüfung" in report
    assert "- Green: 0 Fehler, 0 Warnungen," in report
    assert "Einzelheiten in `v.txt`." in report


# --- write_report ------------------------------------------------------------------


def test_write_report_creates_folder_report_and_png(table, tmp_path):
    target = tmp_path / "ergebnis" / "baseline"
    written = write_report("# R\n", baseline_figure(table), target, report_name="r.md", image_name="p.png")
    assert written == [target / "r.md", target / "p.png"]
    assert (target / "r.md").read_text(encoding="utf-8") == "# R\n"
    assert (target / "p.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_write_report_without_figure_writes_only_the_report(tmp_path):
    written = write_report("# R\n", None, tmp_path, report_name="r.md", image_name="p.png")
    assert written == [tmp_path / "r.md"]
    assert not (tmp_path / "p.png").exists()


def test_report_lists_notes_under_data_checks(table):
    findings = {s.name: validate_daily(s.values, kind="value") for s in (GREEN, SECOND)}
    report = render_report(table, created=date(2026, 11, 26), data_note=NOTE, findings=findings, notes=["Infra: 2 Tage entfallen"])
    checks = report.split("## Datenprüfung")[1]
    assert "- Infra: 2 Tage entfallen" in checks


def test_notes_alone_create_the_data_check_section(table):
    report = render_report(table, created=date(2026, 11, 26), data_note=NOTE, notes=["Hinweis"])
    assert "## Datenprüfung" in report
    assert "- Hinweis" in report


# --- issue #101: source line, reading notes, data checks ------------------------------


def test_report_shows_the_source_directly_below_the_table(table):
    report = render_report(table, created=date(2026, 11, 26), data_note=NOTE, source="Quelle: Testbank")
    assert f"{markdown_table(table)}\n\nQuelle: Testbank\n" in report


def test_report_without_source_has_no_source_line(table):
    assert "Quelle:" not in render_report(table, created=date(2026, 11, 26), data_note=NOTE)


def test_report_lists_reading_notes_under_reading_notes(table):
    report = render_report(table, created=date(2026, 11, 26), data_note=NOTE, reading_notes=["**Third:** konstruiert"])
    reading = report.split("## Lesehinweise")[1]
    assert "- **Third:** konstruiert" in reading


def test_data_checks_appear_when_findings_are_given():
    # Regression test (issue #101): the section used to sit inside the loop over series in a
    # foreign currency and was missing when every series was in EUR.
    eur_only = baseline_table([GREEN, THIRD])
    findings = {s.name: validate_daily(s.values, kind="value") for s in (GREEN, THIRD)}
    report = render_report(eur_only, created=date(2026, 11, 26), data_note=NOTE, findings=findings)
    assert "## Datenprüfung" in report
    assert "- Third: 0 Fehler" in report


def test_data_checks_appear_once_with_three_series():
    other = SeriesInput("Other", series(5, 6, 7, 8, 9, 10, start="2024-01-02"))
    findings = {s.name: validate_daily(s.values, kind="value") for s in (GREEN, SECOND, other)}
    report = render_report(baseline_table([GREEN, SECOND, other]), created=date(2026, 11, 26), data_note=NOTE, findings=findings)
    assert report.count("## Datenprüfung") == 1
