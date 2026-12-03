"""Unit tests for climate_risk_tracker.data.bbk_client.

All HTTP traffic is mocked with `responses`. Any request that is not registered
raises a ConnectionError, so these tests can never reach the real network.
"""

import io
from datetime import date

import pandas as pd
import pytest
import requests
import responses

from climate_risk_tracker.data.bbk_client import (
    ACCEPT_CSV,
    BASE_URL,
    BbkEmptyResponseError,
    BbkError,
    BbkNetworkError,
    BbkQueryError,
    fetch,
)

FLOW = "BBSIS"
KEY = "D.I.ZST.ZI.EUR.S1311.B.A604.R05XX.R.A.A._Z._Z.A"
URL = f"{BASE_URL}/{FLOW}/{KEY}"

# Header and rows copied verbatim from a real response (BBSIS 5-year spot rate, 2026-12-01).
# Only TIME_PERIOD, OBS_VALUE, OBS_STATUS and BBK_DIFF are replaced per test. The title
# contains a comma ("5,0 Jahr(e)"), so the separator must be ";".
HEADER = (
    "DATAFLOW;BBK_STD_FREQ;BBK_SEIS_BEARER_REG;BBK_SEIS_ITEM;BBK_SEIS_VALUATION;BBK_STD_CURRENCY;"
    "BBK_SEIS_ISSUER_CLASS;BBK_SEIS_LISTED_SUB;BBK_SEIS_SECURITY_CLASS;BBK_SEIS_MATURITY;"
    "BBK_SEIS_INTEREST_TYPE;BBK_SEIS_INTEREST_RATE;BBK_SEIS_REDEMPTION;BBK_SEIS_CERTIFICATE;"
    "BBK_SEIS_COVERAGE;BBK_SEIS_RATING;TIME_PERIOD;OBS_VALUE;TIME_FORMAT;BBK_DECIMALS;BBK_ID;"
    "BBK_UNIT;BBK_UNIT_MULT;BBK_TITLE;BBK_COMM_GEN;WEB_CATEGORY;OBS_STATUS;BBK_DIFF"
)
ROW_TEMPLATE = (
    "BBK:BBSIS(1.0);D;I;ZST;ZI;EUR;S1311;B;A604;R05XX;R;A;A;_Z;_Z;A;{period};{value};P1D;2;"
    "{bbk_id};Prozent;0;Zinsstrukturkurve (Svensson-Methode) / Börsennotierte             "
    "Bundeswertpapiere / 5,0 Jahr(e) RLZ / Tageswerte;Monatsendstandsreihe: WZ9816. Bis Juli 1997 "
    "liegen lediglich Ultimowerte vor.;ZRZS;{status};{diff}"
)


def make_csv(rows, bbk_id=f"{FLOW}.{KEY}"):
    """Build a response body from (time_period, obs_value) pairs; "." marks a day without value."""
    lines = [HEADER]
    for period, value in rows:
        status, diff = ("K", "") if value == "." else ("", "0.0")
        lines.append(ROW_TEMPLATE.format(period=period, value=value, bbk_id=bbk_id, status=status, diff=diff))
    return "\n".join(lines) + "\n"


def mock_ok(body):
    responses.add(responses.GET, URL, body=body, status=200, content_type=ACCEPT_CSV)


def test_row_template_matches_header():
    """Guard against typos in the copied fixture (same check as in test_ecb_client.py)."""
    row = pd.read_csv(io.StringIO(make_csv([("2026-12-01", "3.10")])), sep=";", dtype=str)
    assert row.shape == (1, 28)
    assert row.loc[0, "OBS_VALUE"] == "3.10"
    assert row.loc[0, "BBK_UNIT"] == "Prozent"


# --- Happy path -------------------------------------------------------------


@responses.activate
def test_returns_dates_and_values_without_missing_days():
    # Real pattern: weekend days come with "." and status K.
    mock_ok(make_csv([("2026-11-27", "3.10"), ("2026-11-28", "."), ("2026-11-29", "."), ("2026-11-30", "3.05")]))

    df = fetch(FLOW, KEY, "2026-11-27")

    assert list(df.columns) == ["date", "value"]
    assert df["value"].dtype == "float64"
    assert df["date"].tolist() == [pd.Timestamp("2026-11-27"), pd.Timestamp("2026-11-30")]
    assert df["value"].tolist() == [3.10, 3.05]


@pytest.mark.parametrize("start", ["2026-11-27", date(2026, 11, 27), pd.Timestamp("2026-11-27 15:30")])
@responses.activate
def test_sends_start_period_and_csv_accept_header(start):
    mock_ok(make_csv([("2026-11-27", "3.10")]))

    fetch(FLOW, KEY, start)

    request = responses.calls[0].request
    assert request.url == f"{URL}?startPeriod=2026-11-27"
    assert request.headers["Accept"] == ACCEPT_CSV


@responses.activate
def test_result_is_sorted_and_negative_values_are_kept():
    mock_ok(make_csv([("2020-03-10", "-0.71"), ("2020-03-09", "-0.80")]))

    df = fetch(FLOW, KEY, "2020-03-09")

    assert df["value"].tolist() == [-0.80, -0.71]
    assert df.index.tolist() == [0, 1]


# --- Network errors ----------------------------------------------------------


@responses.activate
def test_connection_error_raises_network_error():
    responses.add(responses.GET, URL, body=requests.ConnectionError("DNS failure"))

    with pytest.raises(BbkNetworkError, match="Could not reach"):
        fetch(FLOW, KEY, "2026-11-01")


@responses.activate
def test_timeout_raises_network_error():
    responses.add(responses.GET, URL, body=requests.Timeout())

    with pytest.raises(BbkNetworkError, match="did not answer"):
        fetch(FLOW, KEY, "2026-11-01", timeout=5)


@responses.activate
def test_server_error_raises_network_error():
    responses.add(responses.GET, URL, body="Service Unavailable", status=503)

    with pytest.raises(BbkNetworkError, match="503"):
        fetch(FLOW, KEY, "2026-11-01")


@responses.activate
def test_unexpected_http_status_raises_bbk_error():
    responses.add(responses.GET, URL, body="Too Many Requests", status=429)

    with pytest.raises(BbkError, match="Unexpected HTTP status 429") as info:
        fetch(FLOW, KEY, "2026-11-01")
    assert type(info.value) is BbkError


# --- Wrong query --------------------------------------------------------------


@responses.activate
def test_http_400_raises_query_error():
    responses.add(responses.GET, URL, body="Syntax error", status=400)

    with pytest.raises(BbkQueryError, match="HTTP 400"):
        fetch(FLOW, KEY, "2026-11-01")


@responses.activate
def test_http_404_raises_query_error():
    # Body copied from a real answer to a wrong key (2026-12-01).
    body = '{"status":404,"title":"Der HTTP-Status 404 wird zurückgegeben, wenn es keine auf die Anfrage passenden Ergebnisse gibt."}'
    responses.add(responses.GET, URL, body=body, status=404, content_type="application/json")

    with pytest.raises(BbkQueryError, match="HTTP 404"):
        fetch(FLOW, KEY, "2026-11-01")


@responses.activate
def test_key_matching_several_series_raises_query_error():
    other = make_csv([("2026-11-27", "2.9")], bbk_id="BBSIS.OTHER").split("\n", 1)[1]
    mock_ok(make_csv([("2026-11-27", "3.1")]) + other)

    with pytest.raises(BbkQueryError, match="2 series"):
        fetch(FLOW, KEY, "2026-11-01")


@pytest.mark.parametrize(
    "flow, key, start",
    [(FLOW, "", "2026-11-01"), (FLOW, "D.I/ZST", "2026-11-01"), ("", KEY, "2026-11-01"), (FLOW, KEY, "2026 11 01")],
    ids=["empty_key", "slash_in_key", "empty_flow", "space_in_start"],
)
@responses.activate
def test_invalid_arguments_are_rejected_before_any_request(flow, key, start):
    with pytest.raises(ValueError):
        fetch(flow, key, start)

    assert len(responses.calls) == 0


# --- Empty or unexpected response --------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        "",  # empty body
        HEADER + "\n",  # header but no rows: real answer for a start in the future
        make_csv([("2026-11-28", "."), ("2026-11-29", ".")]),  # rows but no values
    ],
    ids=["empty_body", "header_only", "no_values"],
)
@responses.activate
def test_empty_response_raises_empty_response_error(body):
    mock_ok(body)

    with pytest.raises(BbkEmptyResponseError):
        fetch(FLOW, KEY, "2026-11-01")


@responses.activate
def test_missing_columns_raise_bbk_error():
    # A comma-separated answer is read as one column, so the check catches it as well.
    mock_ok("TIME_PERIOD,OBS_VALUE\n2026-11-27,3.10\n")

    with pytest.raises(BbkError, match="missing columns"):
        fetch(FLOW, KEY, "2026-11-01")


@responses.activate
def test_unreadable_csv_raises_bbk_error():
    mock_ok("TIME_PERIOD;OBS_VALUE\n2026-11-27;3.10\n2026-11-30;3.05;extra;fields\n")

    with pytest.raises(BbkError, match="not valid CSV"):
        fetch(FLOW, KEY, "2026-11-01")


@responses.activate
def test_decimal_comma_raises_instead_of_dropping_the_value():
    mock_ok(make_csv([("2026-11-27", "3,10")]))

    with pytest.raises(BbkError, match="Unexpected values"):
        fetch(FLOW, KEY, "2026-11-01")


@pytest.mark.parametrize("period", ["2026-11", "27.11.2026"], ids=["monthly", "german_date"])
@responses.activate
def test_non_daily_period_raises_bbk_error(period):
    mock_ok(make_csv([(period, "3.10")]))

    with pytest.raises(BbkError, match="daily date"):
        fetch(FLOW, KEY, "2026-11-01")


@responses.activate
def test_duplicate_dates_raise_bbk_error():
    mock_ok(make_csv([("2026-11-27", "3.10"), ("2026-11-27", "3.11")]))

    with pytest.raises(BbkError, match="Duplicate dates"):
        fetch(FLOW, KEY, "2026-11-01")
