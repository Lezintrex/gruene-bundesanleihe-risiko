"""Unit tests for climate_risk_tracker.data.snapshot. fetch is replaced, no network."""

import pandas as pd
import pytest

from climate_risk_tracker.data import snapshot
from climate_risk_tracker.data.series import YIELD_5Y_AAA
from climate_risk_tracker.data.snapshot import (
    compare_snapshots,
    format_comparison,
    list_snapshots,
    load_snapshot,
    save_snapshot,
    snapshot_time,
    take_snapshot,
)

T1 = pd.Timestamp("2026-11-15 10:00", tz="Europe/Berlin")
T2 = pd.Timestamp("2026-11-28 10:00", tz="Europe/Berlin")


def snap(*rows: tuple[str, float, object]) -> pd.DataFrame:
    """Snapshot from rows of (date, value, status)."""
    dates, values, status = zip(*rows, strict=True)
    return pd.DataFrame(
        {
            "date": pd.to_datetime(dates),
            "value": pd.array(values, dtype="float64"),
            "status": pd.array(status, dtype="string"),
        }
    )


OLD = snap(("2026-08-31", 100.0, "A"), ("2026-09-30", 110.0, "A"), ("2026-10-31", 120.0, "P"))


# --- take, save, list, load ------------------------------------------------------------


def test_take_snapshot_requests_the_series_with_status(monkeypatch):
    calls = []

    def fake(dataflow, key, start, *, timeout, with_status):
        calls.append((dataflow, key, start, with_status))
        return OLD.assign(extra=1)

    monkeypatch.setattr(snapshot, "fetch", fake)
    result = take_snapshot(YIELD_5Y_AAA)
    assert calls == [("YC", YIELD_5Y_AAA.key, YIELD_5Y_AAA.start, True)]
    assert list(result.columns) == ["date", "value", "status"]


def test_saved_snapshot_is_read_back_unchanged(tmp_path):
    path = save_snapshot(OLD, "csec", T1, tmp_path)
    pd.testing.assert_frame_equal(load_snapshot(path), OLD)


def test_snapshot_is_named_after_the_request_time_in_utc(tmp_path):
    # 10:00 in Berlin in November (CET, UTC+1) is 09:00 UTC.
    path = save_snapshot(OLD, "csec", T1, tmp_path)
    assert path == tmp_path / "csec" / "2026-11-15T090000Z.csv"
    assert snapshot_time(path) == T1.tz_convert("UTC")


def test_missing_status_survives_saving(tmp_path):
    frame = snap(("2026-10-31", 1.0, pd.NA))
    assert load_snapshot(save_snapshot(frame, "x", T1, tmp_path))["status"].isna().all()


def test_snapshots_are_listed_oldest_first(tmp_path):
    save_snapshot(OLD, "csec", T2, tmp_path)
    save_snapshot(OLD, "csec", T1, tmp_path)
    assert [snapshot_time(p) for p in list_snapshots("csec", tmp_path)] == [T1, T2]


def test_no_snapshot_yet_gives_an_empty_list(tmp_path):
    assert list_snapshots("csec", tmp_path) == []


def test_save_needs_a_time_zone(tmp_path):
    with pytest.raises(ValueError, match="time zone"):
        save_snapshot(OLD, "csec", pd.Timestamp("2026-11-15 10:00"), tmp_path)


def test_existing_snapshot_is_not_overwritten(tmp_path):
    save_snapshot(OLD, "csec", T1, tmp_path)
    with pytest.raises(ValueError, match="already exists"):
        save_snapshot(OLD, "csec", T1, tmp_path)


# --- compare_snapshots -------------------------------------------------------------------


def test_identical_snapshots_are_unchanged():
    result = compare_snapshots(OLD, OLD.copy())
    assert result.unchanged
    assert result.max_abs_difference == 0.0


def test_revised_value_is_reported_with_difference():
    new = snap(("2026-08-31", 100.0, "A"), ("2026-09-30", 112.5, "A"), ("2026-10-31", 119.0, "P"))
    result = compare_snapshots(OLD, new)
    assert list(result.changed_values.index) == [pd.Timestamp("2026-09-30"), pd.Timestamp("2026-10-31")]
    assert result.changed_values["difference"].tolist() == pytest.approx([2.5, -1.0])
    assert result.max_abs_difference == pytest.approx(2.5)


def test_status_change_from_provisional_to_normal_is_reported():
    # The case from ADR-0008: CSEC October 2026 was P on 15.11. and A on 28.11.
    new = snap(("2026-08-31", 100.0, "A"), ("2026-09-30", 110.0, "A"), ("2026-10-31", 120.0, "A"))
    result = compare_snapshots(OLD, new)
    assert result.changed_values.empty
    assert result.changed_status.loc[pd.Timestamp("2026-10-31")].tolist() == ["P", "A"]


def test_missing_status_that_appears_is_a_status_change():
    old = snap(("2026-10-31", 1.0, pd.NA))
    new = snap(("2026-10-31", 1.0, "A"))
    assert len(compare_snapshots(old, new).changed_status) == 1


def test_new_period_is_added_not_revised():
    # A new month at the end is ordinary growth of the series, not a revision.
    new = snap(*[tuple(r) for r in OLD.itertuples(index=False)], ("2026-11-30", 130.0, "P"))
    result = compare_snapshots(OLD, new)
    assert list(result.added) == [pd.Timestamp("2026-11-30")]
    assert result.changed_values.empty and result.changed_status.empty and result.removed.empty


def test_removed_period_is_reported():
    result = compare_snapshots(OLD, OLD.iloc[1:])
    assert list(result.removed) == [pd.Timestamp("2026-08-31")]


def test_floating_point_noise_is_not_a_revision():
    new = OLD.assign(value=OLD["value"] * (1 + 1e-15))
    assert compare_snapshots(OLD, new).changed_values.empty


def test_duplicate_dates_are_rejected():
    with pytest.raises(ValueError, match="new snapshot has duplicate dates"):
        compare_snapshots(OLD, pd.concat([OLD, OLD.iloc[:1]]))


# --- format_comparison -------------------------------------------------------------------


def test_format_reports_every_kind_of_change():
    new = snap(("2026-09-30", 112.5, "A"), ("2026-10-31", 120.0, "A"), ("2026-11-30", 130.0, "P"))
    text = format_comparison("csec", compare_snapshots(OLD, new), T1.tz_convert("UTC"), T2.tz_convert("UTC"))
    assert text.splitlines()[0] == "csec: Abruf 2026-11-15 09:00 UTC verglichen mit 2026-11-28 09:00 UTC"
    assert "  geänderte Werte: 1, größte Abweichung 2.5 am 2026-09-30" in text
    assert "    2026-09-30: 110 -> 112.5 (+2.5)" in text
    assert "    2026-10-31: P -> A" in text
    assert "  neue Perioden: 1 (2026-11-30)" in text
    assert "  weggefallene Perioden: 1 (2026-08-31)" in text


def test_format_says_when_nothing_changed():
    text = format_comparison("csec", compare_snapshots(OLD, OLD), T1, T2)
    assert text.endswith("  keine Änderungen")


@pytest.mark.parametrize(
    ("new", "expected", "absent"),
    [
        (OLD.assign(status=pd.array(["A", "A", "A"], dtype="string")), "geänderter Status", "geänderte Werte"),
        (OLD.assign(value=[100.0, 110.0, 121.0]), "geänderte Werte", "geänderter Status"),
    ],
    ids=["only_status", "only_value"],
)
def test_format_lists_only_what_changed(new, expected, absent):
    text = format_comparison("csec", compare_snapshots(OLD, new), T1, T2)
    assert expected in text
    assert absent not in text
    assert "Perioden" not in text
