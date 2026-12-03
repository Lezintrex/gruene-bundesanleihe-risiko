"""Client for the ECB Data Portal API (public, no API key required).

Docs: https://data.ecb.europa.eu/help/api/overview
"""

from __future__ import annotations

import io
from datetime import date, datetime

import pandas as pd
import requests

BASE_URL = "https://data-api.ecb.europa.eu/service/data"
DEFAULT_TIMEOUT = 30.0  # seconds

_FORBIDDEN_CHARS = set("/?&# ")


class EcbError(Exception):
    """Base class for every error raised by this module."""


class EcbNetworkError(EcbError):
    """The API could not be reached, timed out, or answered with a server error (5xx)."""


class EcbQueryError(EcbError):
    """The API rejected the query: malformed key (400) or no matching series (404)."""


class EcbEmptyResponseError(EcbError):
    """The API answered successfully, but the response holds no usable observations."""


def fetch(dataflow, key, start, *, timeout=DEFAULT_TIMEOUT, with_status: bool = False) -> pd.DataFrame:
    """Fetch a single ECB time series.

    Args:
        dataflow: Dataflow ID, e.g. ``"FM"`` or ``"EXR"``.
        key: Series key within the dataflow, e.g. ``"D.U2.EUR.4F.KR.MRR_FR.LEV"``.
        start: First period to include, as ``date`` or SDMX period string
            (``"2024"``, ``"2024-01"``, ``"2024-01-31"``, ``"2024-Q1"``).
        timeout: Seconds to wait for the API before giving up.

    Returns:
        DataFrame with columns ``date`` (datetime64) and ``value`` (float64),
        sorted ascending. Annual, quarterly and monthly periods map to their last day
            (``2024-Q2`` -> 2024-06-30), daily observations keep their date (ADR-0006).

    Raises:
        ValueError: An argument is empty or contains characters that would break the URL.
        EcbNetworkError: Connection failure, timeout or HTTP 5xx.
        EcbQueryError: HTTP 400/404, or the key matches more than one series.
        EcbEmptyResponseError: The response contains no observations with a value.
        EcbError: The response has an unexpected format.
    """
    _validate_part("dataflow", dataflow)
    _validate_part("key", key)
    if isinstance(start, datetime):  # also covers pd.Timestamp; drop the time part
        start = start.date()
    start_period = start.isoformat() if isinstance(start, date) else start
    _validate_part("start", start_period)

    series_id = f"{dataflow}/{key}"
    response = _get(
        f"{BASE_URL}/{series_id}",
        params={"startPeriod": start_period, "format": "csvdata"},
        timeout=timeout,
        series_id=series_id,
        start_period=start_period,
    )
    return _parse_csv(response.text, series_id, with_status=with_status)


def _validate_part(name: str, value: object) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")
    bad = _FORBIDDEN_CHARS.intersection(value)
    if bad:
        raise ValueError(f"{name} contains invalid characters {sorted(bad)}: {value!r}")


def _get(
    url: str,
    params: dict[str, str],
    timeout: float,
    series_id: str,
    start_period: str,
) -> requests.Response:
    try:
        response = requests.get(url, params=params, timeout=timeout)
    except requests.Timeout as exc:
        raise EcbNetworkError(f"ECB API did not answer within {timeout}s ({series_id})") from exc
    except requests.RequestException as exc:
        raise EcbNetworkError(f"Could not reach ECB API ({series_id}): {exc}") from exc

    status = response.status_code
    if status == 200:
        return response
    detail = _short(response.text)
    if status == 400:
        raise EcbQueryError(f"Invalid query for {series_id!r} (HTTP 400): {detail}")
    if status == 404:
        raise EcbQueryError(
            f"No data for {series_id!r} from {start_period} (HTTP 404). Either the key does not exist or the series has no observations after start."
        )
    if status >= 500:
        raise EcbNetworkError(f"ECB API server error (HTTP {status}) for {series_id!r}: {detail}")
    raise EcbError(f"Unexpected HTTP status {status} for {series_id!r}: {detail}")


def _parse_csv(text: str, series_id: str, *, with_status: bool = False) -> pd.DataFrame:
    if not text.strip():
        raise EcbEmptyResponseError(f"Empty response body for {series_id!r}")

    try:
        raw = pd.read_csv(io.StringIO(text), dtype=str)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise EcbError(f"Response for {series_id!r} is not valid CSV") from exc

    missing = {"TIME_PERIOD", "OBS_VALUE"} - set(raw.columns)
    if missing:
        raise EcbError(f"Unexpected response format for {series_id!r}, missing columns {sorted(missing)}")

    if "KEY" in raw.columns and raw["KEY"].nunique() > 1:
        raise EcbQueryError(f"{series_id!r} matches {raw['KEY'].nunique()} series; fetch expects exactly one")

    df = pd.DataFrame(
        {
            "date": _parse_periods(raw["TIME_PERIOD"], series_id),
            "value": pd.to_numeric(raw["OBS_VALUE"], errors="coerce").astype("float64"),
        }
    )
    if with_status:
        status = raw["OBS_STATUS"] if "OBS_STATUS" in raw.columns else pd.Series(pd.NA, index=raw.index)
        df["status"] = status.astype("string")

    df = df.dropna(subset=["date", "value"]).sort_values("date").reset_index(drop=True)
    if df.empty:
        raise EcbEmptyResponseError(f"No observations with a value for {series_id!r}")
    return df


def _parse_periods(periods: pd.Series, series_id: str) -> pd.Series:
    """Convert SDMX TIME_PERIOD strings to timestamps (ADR-0006).

    Daily observations keep their date. Annual, quarterly and monthly periods map to
    their last calendar day (``2024-Q2`` -> 2024-06-30), at midnight.
    """
    try:
        if periods.str.fullmatch(r"\d{4}").all():
            return _period_end(periods, "Y")
        if periods.str.fullmatch(r"\d{4}-Q[1-4]").all():
            return _period_end(periods.str.replace("-Q", "Q"), "Q")
        if periods.str.fullmatch(r"\d{4}-\d{2}").all():
            return _period_end(periods, "M")
        return pd.to_datetime(periods, format="ISO8601")
    except (ValueError, TypeError) as exc:
        raise EcbError(f"Unsupported TIME_PERIOD format in response for {series_id!r}") from exc


def _period_end(periods: pd.Series, freq: str) -> pd.Series:
    ends = pd.PeriodIndex(periods, freq=freq).to_timestamp(how="end").normalize()
    return pd.Series(ends, index=periods.index)


def _short(text: str, limit: int = 200) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + "..."
