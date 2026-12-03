"""Unit tests for climate_risk_tracker.data.validation.

Every check has a case that triggers it and a clean case that does not, plus the
boundary of its threshold. Dates in comments: 2024-01-01 is a Monday.
"""

import math

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.data.validation import CHECKS, FINDING_COLUMNS, Severity, format_report, validate_daily

ERROR, WARNING, INFO = Severity.ERROR, Severity.WARNING, Severity.INFO


def series(*values: float, start: str = "2024-01-01") -> pd.Series:
    """Values on consecutive business days from Monday 2024-01-01."""
    return pd.Series(values, index=pd.bdate_range(start, periods=len(values)), dtype="float64")


def on(dates: list[str], values: list[float]) -> pd.Series:
    return pd.Series(values, index=pd.to_datetime(dates), dtype="float64")


def only(findings: pd.DataFrame, check: str) -> pd.DataFrame:
    return findings[findings["check"] == check].reset_index(drop=True)


def dated(findings: pd.DataFrame) -> pd.DataFrame:
    return findings[findings["date"].notna()].reset_index(drop=True)


def ts(day: str) -> pd.Timestamp:
    return pd.Timestamp(day)


# Alternating changes of +/- 0.01: sample standard deviation of 4 of them (2 x +0.01, 2 x -0.01,
# mean 0) is sqrt(4 * 0.0001 / 3) = 0.011547; 6 x that = 0.069282.
ALTERNATING_RATES = [1.00, 1.01, 1.00, 1.01, 1.00]


# --- result format -----------------------------------------------------------------


def test_clean_series_has_no_findings():
    # Rising values without gaps, too short for a jump window of 250: only the note that
    # jumps could not be checked
    findings = validate_daily(series(100, 101, 102, 103), kind="value")
    assert list(findings["check"]) == ["jump"]
    assert findings["date"].isna().all()


def test_columns_and_types():
    findings = validate_daily(on(["2024-01-01", "2024-01-03"], [100, 101]), kind="value")
    assert tuple(findings.columns) == FINDING_COLUMNS
    assert pd.api.types.is_datetime64_any_dtype(findings["date"])
    assert set(findings["check"]) <= set(CHECKS)
    assert all(isinstance(s, Severity) for s in findings["severity"])


def test_sorted_by_date_with_undated_first_then_severity():
    # gap of 3 weekdays (WARNING on 02.01.) and of 1 weekday (INFO on 09.01.), plus undated notes
    findings = validate_daily(on(["2024-01-01", "2024-01-05", "2024-01-08", "2024-01-10"], [100, 101, 102, 103]), kind="value")
    assert findings["date"].isna().iloc[0]
    assert list(dated(findings)["date"]) == [ts("2024-01-02"), ts("2024-01-09")]


def test_severity_order_is_error_warning_info():
    assert list(Severity) == [ERROR, WARNING, INFO]


def test_input_is_not_changed():
    values = on(["2024-01-03", "2024-01-01", "2024-01-01"], [100.0, np.nan, -1.0])
    copy = values.copy()
    validate_daily(values, kind="value")
    pd.testing.assert_series_equal(values, copy)


# --- structural checks: errors ------------------------------------------------------


@pytest.mark.parametrize("values", [[], [100.0]], ids=["empty", "one-value"])
def test_too_short(values):
    findings = validate_daily(series(*values), kind="value")
    assert list(findings["check"]) == ["too_short"]
    assert list(findings["severity"]) == [ERROR]


def test_duplicate_date():
    findings = validate_daily(on(["2024-01-01", "2024-01-02", "2024-01-02"], [100, 101, 102]), kind="value")
    result = only(findings, "duplicate_date")
    assert list(result["date"]) == [ts("2024-01-02")]
    assert list(result["severity"]) == [ERROR]


def test_unsorted_dates_reported_where_order_breaks():
    # 03.01. is followed by the earlier 02.01.
    findings = validate_daily(on(["2024-01-01", "2024-01-03", "2024-01-02"], [100, 101, 102]), kind="value")
    result = only(findings, "unsorted")
    assert list(result["date"]) == [ts("2024-01-02")]
    assert list(result["severity"]) == [ERROR]


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_not_finite(bad):
    findings = validate_daily(series(100, bad, 102), kind="value")
    result = only(findings, "not_finite")
    assert list(result["date"]) == [ts("2024-01-02")]
    assert list(result["severity"]) == [ERROR]
    assert only(findings, "not_positive").empty  # -inf is reported once, not also as <= 0


@pytest.mark.parametrize("bad", [0.0, -5.0])
def test_not_positive_for_values(bad):
    findings = validate_daily(series(100, bad, 102), kind="value")
    result = only(findings, "not_positive")
    assert list(result["date"]) == [ts("2024-01-02")]
    assert list(result["severity"]) == [ERROR]


@pytest.mark.parametrize("rate", [0.0, -0.5])
def test_zero_and_negative_rates_are_fine(rate):
    """YC was negative from 2015 to 2022."""
    findings = validate_daily(series(0.2, rate, 0.1), kind="rate")
    assert only(findings, "not_positive").empty
    assert (findings["severity"] != ERROR).all()


def test_structural_errors_suppress_content_checks():
    # duplicate date and a 3-day gap: only the duplicate is reported
    findings = validate_daily(on(["2024-01-01", "2024-01-05", "2024-01-05"], [100, 101, 102]), kind="value")
    assert set(findings["check"]) == {"duplicate_date"}


def test_all_structural_errors_are_reported_together():
    findings = validate_daily(on(["2024-01-02", "2024-01-01", "2024-01-01", "2024-01-03"], [100, np.nan, 100, -1]), kind="value")
    assert set(findings["check"]) == {"unsorted", "duplicate_date", "not_finite", "not_positive"}


# --- gaps ----------------------------------------------------------------------------


def test_weekend_is_not_a_gap():
    # Fri 05.01. -> Mon 08.01.
    findings = validate_daily(on(["2024-01-04", "2024-01-05", "2024-01-08", "2024-01-09"], [100, 101, 102, 103]), kind="value")
    assert only(findings, "gap").empty


def test_one_missing_weekday_is_info():
    # Wed 03.01. missing
    findings = validate_daily(on(["2024-01-01", "2024-01-02", "2024-01-04"], [100, 101, 102]), kind="value")
    result = only(findings, "gap")
    assert list(result["date"]) == [ts("2024-01-03")]
    assert list(result["severity"]) == [INFO]
    assert "1 missing weekday" in result["detail"].iloc[0]


def test_gap_across_weekend_counts_only_weekdays():
    # Thu 04.01. -> Tue 09.01.: Fri 05.01. and Mon 08.01. missing = 2 weekdays, first is 05.01.
    findings = validate_daily(on(["2024-01-04", "2024-01-09"], [100, 101]), kind="value")
    result = only(findings, "gap")
    assert list(result["date"]) == [ts("2024-01-05")]
    assert "2 missing weekdays" in result["detail"].iloc[0]
    assert list(result["severity"]) == [INFO]


def test_gap_of_long_gap_days_is_warning():
    # Mon 01.01. -> Mon 08.01.: 02., 03., 04., 05. missing = 4 = long_gap
    findings = validate_daily(on(["2024-01-01", "2024-01-08"], [100, 101]), kind="value")
    result = only(findings, "gap")
    assert list(result["severity"]) == [WARNING]
    assert list(result["date"]) == [ts("2024-01-02")]


def test_gap_just_below_long_gap_is_info():
    # Mon 01.01. -> Fri 05.01.: 3 missing weekdays < 4
    findings = validate_daily(on(["2024-01-01", "2024-01-05"], [100, 101]), kind="value")
    assert list(only(findings, "gap")["severity"]) == [INFO]


def test_christmas_closure_of_three_weekdays_is_info():
    # Mon 23.12.2024 -> Fri 27.12.2024: 24., 25., 26. missing, the Bundesbank holidays (issue #101)
    findings = validate_daily(on(["2024-12-23", "2024-12-27"], [100, 101]), kind="value")
    result = only(findings, "gap")
    assert "3 missing weekdays" in result["detail"].iloc[0]
    assert list(result["severity"]) == [INFO]


def test_long_gap_threshold_is_a_parameter():
    findings = validate_daily(on(["2024-01-01", "2024-01-04"], [100, 101]), kind="value", long_gap=2)
    assert list(only(findings, "gap")["severity"]) == [WARNING]


# --- jumps ---------------------------------------------------------------------------


def test_jump_above_threshold_is_info():
    # 4 alternating changes (std 0.011547, threshold 0.069282), then +0.0694
    findings = validate_daily(series(*ALTERNATING_RATES, 1.0694), kind="rate", jump_window=4)
    result = dated(only(findings, "jump"))
    assert list(result["date"]) == [series(*ALTERNATING_RATES, 1.0694).index[-1]]
    assert list(result["severity"]) == [INFO]


def test_jump_just_below_threshold_is_not_reported():
    findings = validate_daily(series(*ALTERNATING_RATES, 1.0692), kind="rate", jump_window=4)
    assert dated(only(findings, "jump")).empty


def test_negative_jump_counts_too():
    findings = validate_daily(series(*ALTERNATING_RATES, 0.93), kind="rate", jump_window=4)
    assert len(dated(only(findings, "jump"))) == 1


def test_jump_uses_log_returns_for_values():
    # Values with log returns +/- 0.01, then a log return of 0.0694 (> 0.069282).
    # A simple return of exp(0.0694) - 1 = 0.0719 would also exceed it; the boundary case below
    # tells them apart: log return 0.0690 (< threshold) is a simple return of 0.0714 (> threshold).
    log_values = [100 * math.exp(x) for x in np.cumsum([0, 0.01, -0.01, 0.01, -0.01])]
    hit = validate_daily(series(*log_values, log_values[-1] * math.exp(0.0694)), kind="value", jump_window=4)
    miss = validate_daily(series(*log_values, log_values[-1] * math.exp(0.0690)), kind="value", jump_window=4)
    assert len(dated(only(hit, "jump"))) == 1
    assert dated(only(miss, "jump")).empty


def test_jump_window_ends_the_day_before():
    """If the jump itself were in the window, the threshold would rise above it."""
    # with the jump of 0.07 inside the window of the last 4 changes the threshold would be
    # 6 x std(-0.01, 0.01, -0.01, 0.07) = 6 x 0.0379 = 0.227 and nothing would be reported
    findings = validate_daily(series(*ALTERNATING_RATES, 1.07), kind="rate", jump_window=4)
    assert len(dated(only(findings, "jump"))) == 1


def test_first_window_is_not_checked_and_says_so():
    # jump of 0.5 within the first 4 changes cannot be checked
    findings = validate_daily(series(1.00, 1.50, 1.51, 1.50, 1.51, 1.50), kind="rate", jump_window=4)
    result = only(findings, "jump")
    assert dated(result).empty
    assert len(result) == 1 and result["date"].isna().all()
    assert "4" in result["detail"].iloc[0]


def test_window_without_movement_is_not_checked_for_jumps():
    # four equal rates (std 0), then a change: no jump with "infinite" multiple, but a stale run
    findings = validate_daily(series(1.0, 1.0, 1.0, 1.0, 1.0, 1.01), kind="rate", jump_window=4)
    assert dated(only(findings, "jump")).empty
    assert len(dated(only(findings, "stale"))) == 1


def test_jump_factor_is_a_parameter():
    # +0.05 is below 6 x 0.011547 but above 4 x 0.011547 = 0.046
    findings = validate_daily(series(*ALTERNATING_RATES, 1.05), kind="rate", jump_window=4, jump_factor=4)
    assert len(dated(only(findings, "jump"))) == 1


# --- stale values -----------------------------------------------------------------------


def test_three_equal_values_are_stale():
    # 101 on Tue, Wed, Thu: two zero changes in a row; dated at the first equal value
    findings = validate_daily(series(100, 101, 101, 101, 102), kind="value")
    result = dated(only(findings, "stale"))
    assert list(result["date"]) == [ts("2024-01-02")]
    assert list(result["severity"]) == [INFO]
    assert "3 equal values" in result["detail"].iloc[0]


def test_longer_run_is_one_finding():
    findings = validate_daily(series(100, 101, 101, 101, 101, 101, 102), kind="value")
    result = dated(only(findings, "stale"))
    assert len(result) == 1
    assert "5 equal values" in result["detail"].iloc[0]


def test_single_zero_change_is_only_counted():
    # 101 twice: one zero change, not a run, and one more single zero change later
    findings = validate_daily(series(100, 101, 101, 102, 102, 103), kind="value")
    result = only(findings, "stale")
    assert dated(result).empty
    assert len(result) == 1
    assert "2 single" in result["detail"].iloc[0]


def test_no_zero_change_no_stale_finding():
    assert only(validate_daily(series(100, 101, 102), kind="value"), "stale").empty


def test_stale_run_is_a_parameter():
    findings = validate_daily(series(100, 101, 101, 102), kind="value", stale_run=1)
    assert len(dated(only(findings, "stale"))) == 1


def test_stale_works_for_rates_at_zero():
    """Zero rates (YC around 2020) repeat legitimately, but still count as unchanged."""
    findings = validate_daily(series(0.1, 0.0, 0.0, 0.0, 0.1), kind="rate")
    assert len(dated(only(findings, "stale"))) == 1


# --- invalid calls -----------------------------------------------------------------------


def test_rejects_non_series():
    with pytest.raises(TypeError, match="pd.Series"):
        validate_daily([100.0, 101.0], kind="value")


def test_rejects_index_without_dates():
    with pytest.raises(TypeError, match="DatetimeIndex"):
        validate_daily(pd.Series([100.0, 101.0]), kind="value")


@pytest.mark.parametrize("values", [["a", "b"], [True, False]], ids=["text", "bool"])
def test_rejects_non_numeric(values):
    with pytest.raises(TypeError, match="numeric"):
        validate_daily(pd.Series(values, index=pd.bdate_range("2024-01-01", periods=2)), kind="value")


def test_rejects_unknown_kind():
    with pytest.raises(ValueError, match="kind"):
        validate_daily(series(100, 101), kind="price")


@pytest.mark.parametrize(
    "threshold",
    [{"long_gap": 0}, {"jump_factor": 0}, {"jump_factor": -1}, {"jump_window": 1}, {"stale_run": 0}],
    ids=lambda d: next(iter(d)),
)
def test_rejects_thresholds_out_of_range(threshold):
    with pytest.raises(ValueError, match=next(iter(threshold))):
        validate_daily(series(100, 101), kind="value", **threshold)


# --- format_report -----------------------------------------------------------------------


def test_report_without_findings_says_so():
    empty = validate_daily(series(100, 101), kind="value").iloc[0:0]
    text = format_report(empty, "Grüne Bundesanleihe 2030")
    assert "Grüne Bundesanleihe 2030" in text
    assert "no findings" in text.lower()


def test_report_counts_by_severity():
    # long_gap=3 set explicitly: the 3-weekday gap 02.-04.01. is then the one warning.
    findings = validate_daily(on(["2024-01-01", "2024-01-05", "2024-01-08", "2024-01-10"], [100, 101, 102, 103]), kind="value", long_gap=3)
    text = format_report(findings, "Anleihe")
    assert "0 errors" in text and "1 warning" in text and "2 info" in text


def test_report_lists_errors_in_full():
    # 12 missing values, max 3 lines per check: all 12 errors still listed
    values = series(*([100.0] + [np.nan] * 12 + [101.0]))
    text = format_report(validate_daily(values, kind="value"), "X", max_lines_per_check=3)
    assert text.count("not_finite") >= 1
    assert all(str(d.date()) in text for d in values.index[1:13])
    assert "more" not in text


def test_report_shortens_info():
    # 12 single missing weekdays (every second weekday), max 10 lines: "2 more"
    dates = pd.bdate_range("2024-01-01", periods=25)[::2]
    findings = validate_daily(pd.Series(100.0 + np.arange(len(dates)), index=dates), kind="value")
    gaps = only(findings, "gap")
    assert len(gaps) == 12
    text = format_report(findings, "X")
    assert "2 more" in text
    assert all(str(d.date()) in text for d in gaps["date"][:10])  # listed by date, first 10
    assert not any(str(d.date()) in text for d in gaps["date"][10:])


def test_report_always_shows_undated_info_and_does_not_count_it():
    # jump note without date plus 1 dated jump; with max 1 line the dated jump is still shown
    findings = validate_daily(series(*ALTERNATING_RATES, 1.07), kind="rate", jump_window=4)
    text = format_report(findings, "X", max_lines_per_check=1)
    assert "not checked" in text
    assert "+0.0700" in text
    assert "more" not in text


def test_single_missing_weekday_has_no_redundant_range():
    findings = validate_daily(on(["2024-01-01", "2024-01-03"], [100, 101]), kind="value")
    assert only(findings, "gap")["detail"].iloc[0] == "1 missing weekday"


def test_report_shows_undated_findings():
    findings = validate_daily(series(100, 101, 101, 102), kind="value")
    text = format_report(findings, "X")
    assert "single" in text
