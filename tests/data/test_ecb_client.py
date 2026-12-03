"""Unit tests for climate_risk_tracker.data.ecb_client.

All HTTP traffic is mocked with `responses`. Any request that is not registered
raises a ConnectionError, so these tests can never reach the real network.
"""

import io
from datetime import UTC, date, datetime

import pandas as pd
import pytest
import requests
import responses

from climate_risk_tracker.data.ecb_client import (
    BASE_URL,
    EcbEmptyResponseError,
    EcbError,
    EcbNetworkError,
    EcbQueryError,
    fetch,
)

DATAFLOW = "FM"
KEY = "D.U2.EUR.4F.KR.MRR_FR.LEV"
URL = f"{BASE_URL}/{DATAFLOW}/{KEY}"

# Header and row copied verbatim from a real csvdata response (FM/MRR_FR, 2026-11-17).
# Only KEY, TIME_PERIOD and OBS_VALUE are replaced per test. TITLE_COMPL is quoted
# and contains a comma, so the tests also cover CSV quoting.
HEADER = (
    "KEY,FREQ,REF_AREA,CURRENCY,PROVIDER_FM,INSTRUMENT_FM,PROVIDER_FM_ID,"
    "DATA_TYPE_FM,TIME_PERIOD,OBS_VALUE,OBS_STATUS,OBS_CONF,OBS_PRE_BREAK,OBS_COM,"
    "TIME_FORMAT,BREAKS,COLLECTION,COMPILING_ORG,DISS_ORG,DOM_SER_IDS,"
    "FM_CONTRACT_TIME,FM_COUPON_RATE,FM_IDENTIFIER,FM_LOT_SIZE,FM_MATURITY,"
    "FM_OUTS_AMOUNT,FM_PUT_CALL,FM_STRIKE_PRICE,PUBL_MU,PUBL_PUBLIC,"
    "UNIT_INDEX_BASE,COMPILATION,COVERAGE,DECIMALS,SOURCE_AGENCY,SOURCE_PUB,"
    "TITLE,TITLE_COMPL,UNIT,UNIT_MULT"
)
ROW_TEMPLATE = (
    "{key},D,U2,EUR,4F,KR,MRR_FR,LEV,{period},{value},A,F,,,P1D,,E,4F0,"
    ",,,,,,,,,,,,,,,7,,,"
    "Main refinancing operations - fixed rate tenders (fixed rate) "
    "(date of changes) - Level,"
    '"Euro area (changing composition) - Key interest rate - Main refinancing '
    "operations - fixed rate tenders (fixed rate) (date of changes) - Level - "
    'Euro, provided by ECB",PCPA,0'
)


def make_csv(rows, key=f"{DATAFLOW}.{KEY}"):
    """Build a csvdata body from (time_period, obs_value) pairs."""
    lines = [HEADER]
    for period, value in rows:
        lines.append(ROW_TEMPLATE.format(key=key, period=period, value=value))
    return "\n".join(lines) + "\n"


def test_row_template_matches_header():
    """Guard against typos in the copied fixture: same number of fields.

    This checks test data, not code. It stays because every other test builds its
    responses from this template; a shifted field would make them pass or fail for the
    wrong reason (decision in issue #27).
    """
    row = pd.read_csv(io.StringIO(make_csv([("2026-11-15", "2.65")])))
    assert row.shape == (1, 40)
    assert row.loc[0, "OBS_VALUE"] == 2.65
    assert row.loc[0, "UNIT"] == "PCPA"


def mock_ok(body):
    responses.add(responses.GET, URL, body=body, status=200, content_type="text/csv")


# --- Happy path -------------------------------------------------------------


@responses.activate
def test_returns_dataframe_with_date_and_value():
    mock_ok(make_csv([("2025-01-02", "3.15"), ("2025-01-03", "3.15"), ("2025-01-06", "2.9")]))

    df = fetch(DATAFLOW, KEY, "2025-01-01")

    assert list(df.columns) == ["date", "value"]
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert df["value"].dtype == "float64"
    assert df["date"].tolist() == [
        pd.Timestamp("2025-01-02"),
        pd.Timestamp("2025-01-03"),
        pd.Timestamp("2025-01-06"),
    ]
    assert df["value"].tolist() == [3.15, 3.15, 2.9]


@responses.activate
def test_sends_start_period_and_csv_format():
    mock_ok(make_csv([("2025-01-02", "3.15")]))

    fetch(DATAFLOW, KEY, "2025-01-01")

    request = responses.calls[0].request
    assert request.url.startswith(URL + "?")
    assert "startPeriod=2025-01-01" in request.url
    assert "format=csvdata" in request.url


@pytest.mark.parametrize(
    "start, expected",
    [
        (date(2024, 3, 1), "2024-03-01"),
        (datetime(2024, 3, 1, 15, 30, tzinfo=UTC), "2024-03-01"),
    ],
)
@responses.activate
def test_accepts_date_objects_as_start(start, expected):
    mock_ok(make_csv([("2024-03-01", "4.5")]))

    fetch(DATAFLOW, KEY, start)

    assert f"startPeriod={expected}" in responses.calls[0].request.url


@responses.activate
def test_result_is_sorted_by_date():
    mock_ok(make_csv([("2025-03", "2.0"), ("2025-01", "1.0"), ("2025-02", "1.5")]))

    df = fetch(DATAFLOW, KEY, "2025-01")

    assert df["value"].tolist() == [1.0, 1.5, 2.0]


@pytest.mark.parametrize(
    "periods, expected",
    [
        (["2024-01", "2024-02"], ["2024-01-31", "2024-02-29"]),  # monthly: Periodenende, Schaltjahr
        (["2023-02", "2023-04"], ["2023-02-28", "2023-04-30"]),  # monthly: kein Schaltjahr, 30 Tage
        (["2024-Q1", "2024-Q2"], ["2024-03-31", "2024-06-30"]),  # quarterly
        (["2024-Q3", "2024-Q4"], ["2024-09-30", "2024-12-31"]),  # quarterly
        (["2023", "2024"], ["2023-12-31", "2024-12-31"]),  # annual
        (["2024-01-31", "2024-02-01"], ["2024-01-31", "2024-02-01"]),  # daily: unverändert
    ],
)
@responses.activate
def test_parses_all_common_frequencies(periods, expected):
    mock_ok(make_csv([(p, "1.0") for p in periods]))

    df = fetch(DATAFLOW, KEY, periods[0])

    assert df["date"].tolist() == [pd.Timestamp(e) for e in expected]


@responses.activate
def test_period_end_has_no_time_component():
    mock_ok(make_csv([("2024-Q1", "1.0"), ("2024-02", "2.0")][:1]))

    df = fetch(DATAFLOW, KEY, "2024-Q1")

    assert (df["date"] == df["date"].dt.normalize()).all()


@responses.activate
def test_drops_observations_without_value():
    mock_ok(
        make_csv(
            [
                ("2025-01", "1.0"),
                ("2025-02", ""),
                ("2025-03", "NaN"),
                ("2025-04", "2.0"),
            ]
        )
    )

    df = fetch(DATAFLOW, KEY, "2025-01")

    assert df["value"].tolist() == [1.0, 2.0]
    assert df.index.tolist() == [0, 1]


# --- Network errors ----------------------------------------------------------


@responses.activate
def test_connection_error_raises_network_error():
    responses.add(responses.GET, URL, body=requests.ConnectionError("DNS failure"))

    with pytest.raises(EcbNetworkError, match="Could not reach"):
        fetch(DATAFLOW, KEY, "2025-01")


@responses.activate
def test_timeout_raises_network_error():
    responses.add(responses.GET, URL, body=requests.Timeout())

    with pytest.raises(EcbNetworkError, match="did not answer"):
        fetch(DATAFLOW, KEY, "2025-01", timeout=5)


@responses.activate
def test_server_error_raises_network_error():
    # One 5xx status is enough: the client treats every status >= 500 the same way.
    responses.add(responses.GET, URL, body="Service Unavailable", status=503)

    with pytest.raises(EcbNetworkError, match="503"):
        fetch(DATAFLOW, KEY, "2025-01")


@responses.activate
def test_unexpected_http_status_raises_ecb_error():
    # Neither success, query error nor server error, e.g. rate limiting.
    responses.add(responses.GET, URL, body="Too Many Requests", status=429)

    with pytest.raises(EcbError, match="Unexpected HTTP status 429") as info:
        fetch(DATAFLOW, KEY, "2025-01")
    assert type(info.value) is EcbError  # not one of the more specific subclasses


# --- Wrong key ---------------------------------------------------------------


@responses.activate
def test_http_400_raises_query_error():
    responses.add(responses.GET, URL, body="Syntax error in key", status=400)

    with pytest.raises(EcbQueryError, match="HTTP 400"):
        fetch(DATAFLOW, KEY, "2025-01")


@responses.activate
def test_http_404_raises_query_error():
    responses.add(responses.GET, URL, body="No results found.", status=404)

    with pytest.raises(EcbQueryError, match="HTTP 404"):
        fetch(DATAFLOW, KEY, "2025-01")


@responses.activate
def test_key_matching_several_series_raises_query_error():
    body = make_csv([("2025-01", "1.0")], key="EXR.M.GBP.EUR.SP00.A") + make_csv([("2025-01", "0.9")], key="EXR.M.JPY.EUR.SP00.A").split("\n", 1)[1]
    mock_ok(body)

    with pytest.raises(EcbQueryError, match="2 series"):
        fetch(DATAFLOW, KEY, "2025-01")


@pytest.mark.parametrize("bad_key", ["", "D.U2/EUR"], ids=["empty", "forbidden_char"])
@responses.activate
def test_invalid_key_is_rejected_before_any_request(bad_key):
    with pytest.raises(ValueError):
        fetch(DATAFLOW, bad_key, "2025-01")

    assert len(responses.calls) == 0


# --- Empty or unexpected response --------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        "",  # empty body
        HEADER + "\n",  # header but no rows
        make_csv([("2025-01", ""), ("2025-02", "")]),  # rows but no values
    ],
)
@responses.activate
def test_empty_response_raises_empty_response_error(body):
    mock_ok(body)

    with pytest.raises(EcbEmptyResponseError):
        fetch(DATAFLOW, KEY, "2025-01")


@responses.activate
def test_unexpected_format_raises_ecb_error():
    mock_ok("<html><body>Maintenance</body></html>")

    with pytest.raises(EcbError, match="missing columns"):
        fetch(DATAFLOW, KEY, "2025-01")


@responses.activate
def test_unreadable_csv_raises_ecb_error():
    # The second data row has more fields than the first: pandas cannot tokenize it.
    mock_ok("KEY,TIME_PERIOD,OBS_VALUE\nK,2025-01,1.0\nK,2025-02,1.1,extra,field\n")

    with pytest.raises(EcbError, match="not valid CSV"):
        fetch(DATAFLOW, KEY, "2025-01")


@responses.activate
def test_unparseable_period_raises_ecb_error():
    mock_ok(make_csv([("not-a-date", "1.0")]))

    with pytest.raises(EcbError, match="TIME_PERIOD"):
        fetch(DATAFLOW, KEY, "2025-01")


# --- Observation status (issue #41) ------------------------------------------


@responses.activate
def test_status_is_returned_on_request():
    body = "KEY,TIME_PERIOD,OBS_VALUE,OBS_STATUS\nK,2026-10,1.5,A\nK,2026-11,1.6,P\n"
    mock_ok(body)

    df = fetch(DATAFLOW, KEY, "2026-10", with_status=True)

    assert list(df.columns) == ["date", "value", "status"]
    assert df["status"].tolist() == ["A", "P"]


@responses.activate
def test_status_is_not_returned_by_default():
    mock_ok(make_csv([("2026-11-15", "2.65")]))

    assert list(fetch(DATAFLOW, KEY, "2026-11-01").columns) == ["date", "value"]


@responses.activate
def test_status_is_missing_when_response_has_no_status_column():
    mock_ok("KEY,TIME_PERIOD,OBS_VALUE\nK,2026-11-15,2.65\n")

    df = fetch(DATAFLOW, KEY, "2026-11-01", with_status=True)

    assert df["status"].isna().all()


@responses.activate
def test_status_stays_aligned_after_dropping_and_sorting_rows():
    # Unsorted input with one row without value: the status must follow its own row.
    body = "KEY,TIME_PERIOD,OBS_VALUE,OBS_STATUS\nK,2026-11-17,2.7,P\nK,2026-11-14,,M\nK,2026-11-13,2.6,A\n"
    mock_ok(body)

    df = fetch(DATAFLOW, KEY, "2026-11-01", with_status=True)

    assert df["date"].dt.day.tolist() == [13, 17]
    assert df["status"].tolist() == ["A", "P"]
