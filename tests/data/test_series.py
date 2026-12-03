"""Unit tests for climate_risk_tracker.data.series. fetch is replaced, no network."""

import warnings

import pandas as pd
import pytest

from climate_risk_tracker.data import series
from climate_risk_tracker.data.series import (
    ALL_SERIES,
    BUND_SPOT_5Y,
    CSEC_GREEN_S11,
    SHSS_GREEN_S124,
    YIELD_5Y_AAA,
    EcbSeries,
    ProvisionalValueWarning,
    load_bund_spot_5y,
    load_series,
    load_yield_5y_aaa,
)

TEST_SERIES = EcbSeries("test", "FM", "D.U2.EUR.TEST", "2024-01-01", "Testreihe", "Prozent")


def frame(*rows: tuple[str, float, object]) -> pd.DataFrame:
    """fetch result with status: rows of (date, value, status)."""
    dates, values, status = zip(*rows, strict=True)
    return pd.DataFrame({"date": pd.to_datetime(dates), "value": values, "status": pd.array(status, dtype="string")})


@pytest.fixture
def fake_fetch(monkeypatch):
    """Replace fetch; the test sets the result, calls are recorded."""
    calls = []
    state = {"result": frame(("2024-01-02", 2.5, "A"))}

    def fake(dataflow, key, start, *, timeout, with_status):
        calls.append({"dataflow": dataflow, "key": key, "start": start, "timeout": timeout, "with_status": with_status})
        return state["result"]

    monkeypatch.setattr(series, "fetch", fake)
    return calls, state


# --- configuration -----------------------------------------------------------------


def test_yield_series_is_configured_as_in_issue_41():
    assert (YIELD_5Y_AAA.dataflow, YIELD_5Y_AAA.key) == ("YC", "B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y")
    assert YIELD_5Y_AAA.name == "zins_5y_aaa"


def test_yield_series_starts_before_the_first_month_end_of_the_analysis():
    # The green bond has its first month end in September 2020 (issue #101), so the September
    # month end of the yield must be covered as well.
    assert pd.Timestamp(YIELD_5Y_AAA.start) <= pd.Timestamp("2020-09-01")


@pytest.mark.parametrize("config", ALL_SERIES, ids=lambda c: c.name)
def test_key_has_no_dataflow_prefix(config):
    # The Data Portal shows "YC.B.U2..."; the API answers HTTP 400 for that (docs/datenbeschaffung.md).
    assert not config.key.startswith(f"{config.dataflow}.")


def test_exchange_rate_is_no_longer_loaded():
    # The EUR conversion is obsolete since ADR-0010 (issue #102).
    assert "EXR" not in {config.dataflow for config in ALL_SERIES}


def test_series_config_cannot_be_changed():
    with pytest.raises(AttributeError):
        YIELD_5Y_AAA.start = "2000-01-01"


# --- load_series -------------------------------------------------------------------


def test_load_series_calls_fetch_with_the_configuration(fake_fetch):
    calls, _ = fake_fetch
    load_series(TEST_SERIES, timeout=5)
    assert calls == [{"dataflow": "FM", "key": "D.U2.EUR.TEST", "start": "2024-01-01", "timeout": 5, "with_status": True}]


def test_load_series_returns_only_date_and_value(fake_fetch):
    _, state = fake_fetch
    state["result"] = frame(("2024-01-02", 2.5, "A"), ("2024-01-03", 2.6, "A"))
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # no warning for normal values
        df = load_series(TEST_SERIES)
    assert list(df.columns) == ["date", "value"]
    assert df["value"].tolist() == [2.5, 2.6]


def test_provisional_values_are_kept_and_reported(fake_fetch):
    _, state = fake_fetch
    state["result"] = frame(("2024-01-02", 2.5, "A"), ("2024-01-03", 2.6, "P"), ("2024-01-04", 2.7, "E"))
    with pytest.warns(ProvisionalValueWarning, match=r"test: 2 observations not final \(E: 1, P: 1\), from 2024-01-03 to 2024-01-04"):
        df = load_series(TEST_SERIES)
    assert df["value"].tolist() == [2.5, 2.6, 2.7]


def test_missing_status_is_reported(fake_fetch):
    _, state = fake_fetch
    state["result"] = frame(("2024-01-02", 2.5, pd.NA))
    with pytest.warns(ProvisionalValueWarning, match="no observation status"):
        load_series(TEST_SERIES)


def test_single_missing_status_among_normal_values_is_not_reported(fake_fetch):
    # Only "not A" counts as not final; a missing code on one row is no statement about the value.
    _, state = fake_fetch
    state["result"] = frame(("2024-01-02", 2.5, "A"), ("2024-01-03", 2.6, pd.NA))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        load_series(TEST_SERIES)


def test_load_yield_5y_aaa_loads_the_configured_series(fake_fetch):
    calls, _ = fake_fetch
    load_yield_5y_aaa()
    assert (calls[0]["dataflow"], calls[0]["key"], calls[0]["start"]) == ("YC", YIELD_5Y_AAA.key, "2020-09-01")


def test_context_series_are_configured_as_in_adr_0003():
    assert (CSEC_GREEN_S11.dataflow, CSEC_GREEN_S11.key) == ("CSEC", "M.N.U2.W0.S11.S1.N.L.LE.F3.T._Z.EUR._T.F.V.N.G_XX")
    assert (SHSS_GREEN_S124.dataflow, SHSS_GREEN_S124.key) == ("SHSS", "Q.N.U2.W0.S124.S1.N.A.LE.F3.T._Z.XDC._T.F.V.N.G_XX")


def test_all_series_have_unique_names():
    # Snapshots are stored in one folder per name.
    names = [s.name for s in ALL_SERIES]
    assert len(set(names)) == len(names)


# --- Bundesbank (issue #99) --------------------------------------------------------


def test_bund_spot_series_is_configured_as_in_adr_0010():
    assert (BUND_SPOT_5Y.flow, BUND_SPOT_5Y.key) == ("BBSIS", "D.I.ZST.ZI.EUR.S1311.B.A604.R05XX.R.A.A._Z._Z.A")
    assert BUND_SPOT_5Y.start == "1997-08-07"
    assert BUND_SPOT_5Y.source == "Quelle: Deutsche Bundesbank"


def test_bund_spot_series_is_not_part_of_the_ecb_snapshots():
    assert BUND_SPOT_5Y not in ALL_SERIES
    assert BUND_SPOT_5Y.name not in {config.name for config in ALL_SERIES}


def test_load_bund_spot_5y_calls_the_bundesbank_client(monkeypatch):
    calls = []
    result = pd.DataFrame({"date": pd.to_datetime(["1997-08-07"]), "value": [4.95]})

    def fake(flow, key, start, *, timeout):
        calls.append((flow, key, start, timeout))
        return result

    monkeypatch.setattr(series, "bbk_fetch", fake)

    assert load_bund_spot_5y(timeout=7) is result
    assert calls == [(BUND_SPOT_5Y.flow, BUND_SPOT_5Y.key, BUND_SPOT_5Y.start, 7)]
