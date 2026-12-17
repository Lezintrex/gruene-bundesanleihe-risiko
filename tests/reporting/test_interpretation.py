"""Unit tests for climate_risk_tracker.reporting.interpretation (issue #143).

The cases come from tests/reporting/test_model_comparison_report.py, where the function
lived before, and keep their expected texts.
"""

import pandas as pd

from climate_risk_tracker.reporting.interpretation import interpretation_note

CUTOFF = pd.Timestamp("2026-11-30")
MISSING = "Zu diesem Report gibt es noch keine Deutung."


def test_missing_file_gives_the_missing_text(tmp_path):
    assert interpretation_note(tmp_path / "deutung.md", CUTOFF, missing=MISSING) == MISSING


def test_same_cutoff_gives_a_link(tmp_path):
    path = tmp_path / "deutung.md"
    path.write_text("# Deutung\n\nStichtag: 30.11.2026\n\nText.\n", encoding="utf-8")
    assert interpretation_note(path, CUTOFF, missing=MISSING) == "Deutung zum Stichtag 30.11.2026: [deutung.md](deutung.md)"


def test_cutoff_line_may_have_trailing_spaces(tmp_path):
    path = tmp_path / "deutung.md"
    path.write_text("Stichtag: 30.11.2026  \nGrundlage: Report\n", encoding="utf-8")
    assert interpretation_note(path, CUTOFF, missing=MISSING).startswith("Deutung zum Stichtag 30.11.2026")


def test_another_cutoff_warns_with_both_dates(tmp_path):
    path = tmp_path / "deutung.md"
    path.write_text("Stichtag: 31.10.2026\n", encoding="utf-8")
    note = interpretation_note(path, CUTOFF, missing=MISSING)
    assert note.startswith("**Achtung:**") and "31.10.2026" in note and "30.11.2026" in note


def test_file_without_cutoff_warns(tmp_path):
    path = tmp_path / "deutung.md"
    path.write_text("Nur Text.\n", encoding="utf-8")
    assert "nennt keinen Stichtag" in interpretation_note(path, CUTOFF, missing=MISSING)
