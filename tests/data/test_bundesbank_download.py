"""Unit tests for climate_risk_tracker.data.bundesbank_download.

No network: HTTP requests are answered by `responses`. Address lists are written to
pytest's tmp_path; file contents are short invented byte strings.
"""

import hashlib
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
import requests
import responses
from responses import matchers

from climate_risk_tracker.data.bundesbank_download import (
    LIST_PAGE_URL,
    LIST_START_URL,
    USER_AGENT,
    DownloadError,
    ManifestError,
    MonthFile,
    build_manifest,
    collect_month_urls,
    download_month_files,
    last_closed_month,
    load_manifest,
    month_range,
    write_manifest,
)

FOLDER = "472B63F073F071307366337C94F8C870"


def url(month: str, blob: int = 972722) -> str:
    return f"https://www.bundesbank.de/resource/blob/{blob}/45176f742f0193a7b4074c9455244ee3/{FOLDER}/{month}-excel-data.xlsx"


def sha(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def write_toml(path: Path, entries: list[dict]) -> Path:
    lines = ["# Quelle: Deutsche Bundesbank", ""]
    for entry in entries:
        lines.append("[[monat]]")
        lines.extend(f'{key} = "{value}"' for key, value in entry.items())
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def entry(month: str, content: bytes = b"xlsx") -> dict:
    return {"monat": month, "url": url(month), "sha256": sha(content)}


# --- load_manifest ---------------------------------------------------------


def test_load_manifest_returns_entries_in_order(tmp_path):
    path = write_toml(tmp_path / "liste.toml", [entry("2020-09", b"a"), entry("2020-10", b"b")])

    result = load_manifest(path)

    assert result == [MonthFile("2020-09", url("2020-09"), sha(b"a")), MonthFile("2020-10", url("2020-10"), sha(b"b"))]
    assert result[0].filename == "2020-09-excel-data.xlsx"


def test_load_manifest_rejects_invalid_toml(tmp_path):
    path = tmp_path / "liste.toml"
    path.write_text("[[monat]\nmonat = ", encoding="utf-8")

    with pytest.raises(ManifestError, match="not valid TOML"):
        load_manifest(path)


def test_load_manifest_rejects_list_without_entries(tmp_path):
    path = write_toml(tmp_path / "liste.toml", [])

    with pytest.raises(ManifestError, match=r"no entries \[\[monat\]\]"):
        load_manifest(path)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"extra": "x"}, "exactly the keys"),
        ({"monat": "2020-13"}, "is not YYYY-MM"),
        ({"monat": "09/2020"}, "is not YYYY-MM"),
        ({"url": "https://example.org/2020-09-excel-data.xlsx"}, "not a Bundesbank XLSX file"),
        ({"url": url("2020-10")}, "not a Bundesbank XLSX file"),
        ({"sha256": "ABC"}, "not sha256"),
        ({"sha256": sha(b"a").upper()}, "not sha256"),
    ],
)
def test_load_manifest_rejects_malformed_entry(tmp_path, change, message):
    path = write_toml(tmp_path / "liste.toml", [entry("2020-09") | change])

    with pytest.raises(ManifestError, match=message):
        load_manifest(path)


def test_load_manifest_rejects_missing_key(tmp_path):
    item = entry("2020-09")
    del item["sha256"]
    path = write_toml(tmp_path / "liste.toml", [item])

    with pytest.raises(ManifestError, match="exactly the keys"):
        load_manifest(path)


@pytest.mark.parametrize("months", [["2020-10", "2020-09"], ["2020-09", "2020-09"]])
def test_load_manifest_rejects_unsorted_or_duplicate_months(tmp_path, months):
    path = write_toml(tmp_path / "liste.toml", [entry(m) for m in months])

    with pytest.raises(ManifestError, match="unique and in ascending order"):
        load_manifest(path)


# --- download_month_files --------------------------------------------------


@responses.activate
def test_download_writes_files_and_returns_paths_in_order(tmp_path):
    manifest = [MonthFile("2020-09", url("2020-09"), sha(b"sep")), MonthFile("2020-10", url("2020-10"), sha(b"oct"))]
    responses.add(responses.GET, url("2020-09"), body=b"sep", status=200)
    responses.add(responses.GET, url("2020-10"), body=b"oct", status=200)

    paths = download_month_files(manifest, tmp_path / "bundesbank")

    assert responses.calls[0].request.headers["User-Agent"] == USER_AGENT
    assert [p.name for p in paths] == ["2020-09-excel-data.xlsx", "2020-10-excel-data.xlsx"]
    assert [p.read_bytes() for p in paths] == [b"sep", b"oct"]
    assert not list((tmp_path / "bundesbank").glob("*.part"))


@responses.activate
def test_download_skips_existing_file_with_matching_checksum(tmp_path):
    (tmp_path / "2020-09-excel-data.xlsx").write_bytes(b"sep")

    paths = download_month_files([MonthFile("2020-09", url("2020-09"), sha(b"sep"))], tmp_path)

    assert paths == [tmp_path / "2020-09-excel-data.xlsx"]
    assert len(responses.calls) == 0


def test_download_rejects_existing_file_with_other_checksum(tmp_path):
    (tmp_path / "2020-09-excel-data.xlsx").write_bytes(b"corrupt")

    with pytest.raises(DownloadError, match="Delete the file to download it again"):
        download_month_files([MonthFile("2020-09", url("2020-09"), sha(b"sep"))], tmp_path)


@responses.activate
def test_download_rejects_changed_file_and_writes_nothing(tmp_path):
    responses.add(responses.GET, url("2020-09"), body=b"new content", status=200)

    with pytest.raises(DownloadError, match="has changed the file"):
        download_month_files([MonthFile("2020-09", url("2020-09"), sha(b"sep"))], tmp_path)

    assert list(tmp_path.iterdir()) == []


@responses.activate
def test_download_reports_http_error(tmp_path):
    responses.add(responses.GET, url("2020-09"), status=404)

    with pytest.raises(DownloadError, match="2020-09: HTTP 404"):
        download_month_files([MonthFile("2020-09", url("2020-09"), sha(b"sep"))], tmp_path)


@responses.activate
def test_download_reports_network_error(tmp_path):
    responses.add(responses.GET, url("2020-09"), body=requests.ConnectionError("DNS failure"))

    with pytest.raises(DownloadError, match="could not reach the Bundesbank: DNS failure"):
        download_month_files([MonthFile("2020-09", url("2020-09"), sha(b"sep"))], tmp_path)


@responses.activate
def test_download_uses_given_session(tmp_path):
    responses.add(responses.GET, url("2020-09"), body=b"sep", status=200)
    session = requests.Session()
    session.headers["User-Agent"] = "test-agent"

    download_month_files([MonthFile("2020-09", url("2020-09"), sha(b"sep"))], tmp_path, session=session)

    assert responses.calls[0].request.headers["User-Agent"] == "test-agent"


# --- month_range -------------------------------------------------------------


def test_month_range_includes_both_ends_and_crosses_years():
    assert month_range("2020-11", "2021-02") == ["2020-11", "2020-12", "2021-01", "2021-02"]


@pytest.mark.parametrize(("first", "last", "message"), [("2020-9", "2020-10", "not YYYY-MM"), ("2020-10", "2020-09", "after last month")])
def test_month_range_rejects_invalid_input(first, last, message):
    with pytest.raises(ValueError, match=message):
        month_range(first, last)


# --- last_closed_month -------------------------------------------------------


@pytest.mark.filterwarnings("error")  # the old conversion warned when dropping the time zone
@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (pd.Timestamp("2026-12-15 12:00", tz="Europe/Berlin"), "2026-11"),  # middle of the month
        (pd.Timestamp("2026-11-30 23:30", tz="UTC"), "2026-11"),  # 00:30 on 1 December in Berlin
        (pd.Timestamp("2026-11-30 22:59", tz="UTC"), "2026-10"),  # 23:59 on 30 November in Berlin
        (pd.Timestamp("2027-01-15 12:00", tz="Europe/Berlin"), "2026-12"),  # turn of the year
    ],
)
def test_last_closed_month_uses_berlin_local_time(now, expected):
    assert last_closed_month(now) == expected


def test_last_closed_month_rejects_timestamp_without_time_zone():
    with pytest.raises(ValueError, match="no time zone"):
        last_closed_month(pd.Timestamp("2026-12-15 12:00"))


# --- collect_month_urls ------------------------------------------------------


def listing(*months: str) -> str:
    """HTML of a listing page with a PDF and an XLSX link per month (relative and absolute links, as on the real page)."""
    parts = []
    for i, month in enumerate(months):
        parts.append(f'<a href="/resource/blob/{972600 + i}/a1b2c3/{FOLDER}/{month}-data.pdf">PDF</a>')
        parts.append(f'<a href="https://www.bundesbank.de/resource/blob/{972700 + i}/d4e5f6/{FOLDER}/{month}-excel-data.xlsx">XLSX</a>')
    return "<html><body>" + "".join(parts) + "</body></html>"


def add_pages(pages: list[str]) -> None:
    responses.add(responses.GET, LIST_START_URL, body="<html>Start</html>", status=200)
    for number, html in enumerate(pages):
        responses.add(responses.GET, LIST_PAGE_URL, body=html, status=200, match=[matchers.query_param_matcher({"pageNumString": str(number)})])


@responses.activate
def test_collect_month_urls_pages_until_no_new_links():
    add_pages([listing("2026-11", "2026-10"), listing("2026-09"), listing("2026-09")])

    result = collect_month_urls()

    assert sorted(result) == ["2026-09", "2026-10", "2026-11"]
    assert result["2026-11"] == f"https://www.bundesbank.de/resource/blob/972700/d4e5f6/{FOLDER}/2026-11-excel-data.xlsx"
    assert result["2026-09"].endswith("/2026-09-excel-data.xlsx")
    assert responses.calls[0].request.url == LIST_START_URL


@responses.activate
def test_collect_month_urls_stops_on_page_without_links():
    add_pages([listing("2026-11"), "<html>keine Treffer</html>"])

    assert list(collect_month_urls()) == ["2026-11"]


@responses.activate
def test_collect_month_urls_rejects_first_page_without_links():
    add_pages(["<html>neues Layout</html>"])

    with pytest.raises(DownloadError, match="no XLSX links"):
        collect_month_urls()


@responses.activate
def test_collect_month_urls_detects_lost_session():
    add_pages([listing("2026-11", "2026-10"), listing("2026-11", "2026-10")])

    with pytest.raises(DownloadError, match="repeats the first page"):
        collect_month_urls()


@responses.activate
def test_collect_month_urls_stops_at_max_pages():
    add_pages([listing("2026-11"), listing("2026-10")])

    with pytest.raises(DownloadError, match="more than 2 pages"):
        collect_month_urls(max_pages=2)


@responses.activate
def test_collect_month_urls_reports_http_error():
    responses.add(responses.GET, LIST_START_URL, status=503)

    with pytest.raises(DownloadError, match="listing page: HTTP 503"):
        collect_month_urls()


# --- build_manifest and write_manifest ---------------------------------------


@responses.activate
def test_build_manifest_records_checksum_of_each_month():
    responses.add(responses.GET, url("2020-09"), body=b"sep", status=200)
    responses.add(responses.GET, url("2020-10"), body=b"oct", status=200)
    urls = {"2020-09": url("2020-09"), "2020-10": url("2020-10"), "2020-11": url("2020-11")}

    result = build_manifest(urls, ["2020-09", "2020-10"])

    assert result == [MonthFile("2020-09", url("2020-09"), sha(b"sep")), MonthFile("2020-10", url("2020-10"), sha(b"oct"))]


def test_build_manifest_rejects_month_missing_on_listing_page():
    with pytest.raises(DownloadError, match=r"No XLSX file on the listing page for \['2020-10'\]"):
        build_manifest({"2020-09": url("2020-09")}, ["2020-09", "2020-10"])


def test_write_manifest_can_be_read_back(tmp_path):
    entries = [MonthFile("2020-09", url("2020-09"), sha(b"sep")), MonthFile("2020-10", url("2020-10"), sha(b"oct"))]

    path = write_manifest(entries, tmp_path / "quellen" / "bundesbank_kurse.toml", created=date(2026, 12, 1))

    assert load_manifest(path) == entries
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# Quelle: Deutsche Bundesbank")
    assert "am 2026-12-01" in text
