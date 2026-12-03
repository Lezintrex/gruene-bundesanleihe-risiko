"""Address list and download of the Bundesbank monthly files (ADR-0010, Lesart B).

The address list ``quellen/bundesbank_kurse.toml`` holds, per closed month, the address of
the XLSX file from the Bundesbank listing page and a sha256 checksum. It is created with
``scripts/data/bundesbank_adressliste.py`` from the listing page (``collect_month_urls``,
``build_manifest``, ``write_manifest``). The Bundesbank serves the current content of a
file under its address, not a fixed version. The checksum makes a
change at the source visible (ADR-0010, amendment of 2026-12-01; ADR-0008). The files are
downloaded to a local folder under ``daten/`` and never committed.
"""

from __future__ import annotations

import hashlib
import re
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
import requests

DEFAULT_TIMEOUT = 60.0  # seconds
# Local time of the Bundesbank; decides when a month is closed.
TIME_ZONE = "Europe/Berlin"
USER_AGENT = "climate-risk-tracker (Python requests)"
_BASE_URL = "https://www.bundesbank.de"
URL_PREFIX = _BASE_URL + "/resource/blob/"
LIST_START_URL = (
    "https://www.bundesbank.de/dynamic/action/de/service/bundeswertpapiere/kurse-und-renditen/810554/"
    "kurse-und-renditen-boersennotierter-bundeswertpapiere"
)
# Paging works only within a session that has first opened LIST_START_URL (cookie).
LIST_PAGE_URL = "https://www.bundesbank.de/action/de/810554/bbksearch"

_MONTH = re.compile(r"\d{4}-(0[1-9]|1[0-2])")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_XLSX_LINK = re.compile(r"(?:https://www\.bundesbank\.de)?(/resource/blob/\d+/[0-9a-f]+/[0-9A-F]+/(\d{4}-\d{2})-excel-data\.xlsx)")


class ManifestError(ValueError):
    """The address list is malformed: missing or unknown keys, a month that is not
    YYYY-MM, a month that occurs twice or out of order, an address that is not a
    Bundesbank file for that month, or a checksum that is not sha256 in hex."""


class DownloadError(Exception):
    """A file could not be downloaded, or its content does not match the checksum."""


@dataclass(frozen=True)
class MonthFile:
    """One entry of the address list."""

    month: str
    url: str
    sha256: str

    @property
    def filename(self) -> str:
        return f"{self.month}-excel-data.xlsx"


def load_manifest(path: str | Path) -> list[MonthFile]:
    """Read and check the address list.

    Args:
        path: Path to the TOML file with a list ``[[monat]]`` of tables with the keys
            ``monat``, ``url`` and ``sha256``.

    Returns:
        Entries in ascending order of month.

    Raises:
        ManifestError: If the list is malformed.
    """
    path = Path(path)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ManifestError(f"{path.name} is not valid TOML: {exc}") from exc

    entries = data.get("monat")
    if not isinstance(entries, list) or not entries:
        raise ManifestError(f"{path.name} has no entries [[monat]]")

    result = [_entry(item, position) for position, item in enumerate(entries, start=1)]
    months = [entry.month for entry in result]
    if months != sorted(set(months)):
        raise ManifestError(f"{path.name}: months must be unique and in ascending order, found {months}")
    return result


def download_month_files(
    manifest: Sequence[MonthFile],
    directory: str | Path,
    *,
    session: requests.Session | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[Path]:
    """Download missing files and check every file against its checksum.

    A file that already exists locally is not downloaded again; its checksum is checked.
    A downloaded file is written only if its checksum matches.

    Args:
        manifest: Entries from ``load_manifest``.
        directory: Local folder, e.g. ``daten/bundesbank``. Created if missing.
        session: Optional ``requests.Session``. Without one, a session with the project's
            user agent is used.
        timeout: Timeout per request in seconds.

    Returns:
        Paths of the local files in the order of the manifest.

    Raises:
        DownloadError: If a request fails, or a local or downloaded file does not match
            its checksum.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    http = session or _session()
    paths = []
    for entry in manifest:
        target = directory / entry.filename
        if target.exists():
            if _sha256(target.read_bytes()) != entry.sha256:
                raise DownloadError(f"{target} does not match the checksum in the address list. Delete the file to download it again.")
        else:
            content = _fetch(http, entry, timeout)
            if _sha256(content) != entry.sha256:
                raise DownloadError(
                    f"{entry.month}: the Bundesbank has changed the file since the address list was created (checksum differs). "
                    "Check the change and update the address list (ADR-0008)."
                )
            partial = target.with_suffix(".part")
            partial.write_bytes(content)
            partial.replace(target)
        paths.append(target)
    return paths


def month_range(first: str, last: str) -> list[str]:
    """Months from ``first`` to ``last`` (both YYYY-MM, inclusive)."""
    for value in (first, last):
        if not _MONTH.fullmatch(value):
            raise ValueError(f"Month {value!r} is not YYYY-MM")
    if first > last:
        raise ValueError(f"First month {first} is after last month {last}")
    return [str(period) for period in pd.period_range(first, last, freq="M")]


def last_closed_month(now: pd.Timestamp) -> str:
    """Month before the month of ``now`` in Berlin local time, as ``YYYY-MM``.

    The file of the running month changes every trading day, so only earlier months are
    closed (ADR-0010). ``now`` is converted to Europe/Berlin first; the time zone is then
    removed explicitly, because ``to_period`` would drop it with a warning.

    Args:
        now: Point in time with a time zone, e.g. ``pd.Timestamp.now(tz=TIME_ZONE)``.

    Raises:
        ValueError: If ``now`` has no time zone; the local month would be unknown.
    """
    now = pd.Timestamp(now)
    if now.tzinfo is None:
        raise ValueError(f"now has no time zone: {now}; the month in {TIME_ZONE} is unknown")
    local = now.tz_convert(TIME_ZONE).tz_localize(None)
    return str(local.to_period("M") - 1)


def collect_month_urls(*, session: requests.Session | None = None, max_pages: int = 100, timeout: float = DEFAULT_TIMEOUT) -> dict[str, str]:
    """Addresses of all XLSX monthly files on the Bundesbank listing page.

    Opens the listing page and pages through it within one session until a page brings no
    new links.

    Returns:
        Month (YYYY-MM) mapped to the address of its XLSX file.

    Raises:
        DownloadError: If a page cannot be loaded, the first page has no links, paging
            returns the first page again (session lost), or ``max_pages`` is reached.
    """
    http = session or _session()
    _get(http, LIST_START_URL, timeout, "listing page")
    result: dict[str, str] = {}
    first_page: dict[str, str] = {}
    for page in range(max_pages):
        html = _get(http, LIST_PAGE_URL, timeout, f"listing page {page}", {"pageNumString": page}).text
        links = {month: _BASE_URL + path for path, month in _XLSX_LINK.findall(html)}
        if page == 0:
            if not links:
                raise DownloadError("The listing page contains no XLSX links; has the page layout changed?")
            first_page = links
        elif links == first_page:
            raise DownloadError(f"Listing page {page} repeats the first page; paging did not work (session cookie missing?)")
        new = {month: url for month, url in links.items() if month not in result}
        if not new:
            return result
        result.update(new)
    raise DownloadError(f"Listing has more than {max_pages} pages; stopped")


def build_manifest(
    urls: Mapping[str, str], months: Sequence[str], *, session: requests.Session | None = None, timeout: float = DEFAULT_TIMEOUT
) -> list[MonthFile]:
    """Download each month once and record its address and checksum.

    Raises:
        DownloadError: If a month is not in ``urls`` or a download fails.
    """
    missing = [month for month in months if month not in urls]
    if missing:
        raise DownloadError(f"No XLSX file on the listing page for {missing}")
    http = session or _session()
    result = []
    for month in months:
        content = _get(http, urls[month], timeout, month).content
        result.append(MonthFile(month=month, url=urls[month], sha256=_sha256(content)))
    return result


def write_manifest(entries: Sequence[MonthFile], path: str | Path, *, created: date) -> Path:
    """Write the address list as TOML, with source and creation date as comments."""
    path = Path(path)
    lines = [
        "# Quelle: Deutsche Bundesbank, „Kurse und Renditen börsennotierter Bundeswertpapiere“",
        f"# Listenseite: {LIST_START_URL}",
        f"# Erzeugt mit scripts/data/bundesbank_adressliste.py am {created.isoformat()}",
        "# Nur abgeschlossene Monate; sha256 macht Änderungen der Quelle sichtbar (ADR-0010, Ergänzung vom 2026-12-01).",
        "",
    ]
    for entry in entries:
        lines += ["[[monat]]", f'monat = "{entry.month}"', f'url = "{entry.url}"', f'sha256 = "{entry.sha256}"', ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _entry(item: object, position: int) -> MonthFile:
    if not isinstance(item, dict) or set(item) != {"monat", "url", "sha256"}:
        raise ManifestError(f"Entry {position} must have exactly the keys monat, url and sha256, found {item!r}")
    month, url, digest = item["monat"], item["url"], item["sha256"]
    if not isinstance(month, str) or not _MONTH.fullmatch(month):
        raise ManifestError(f"Entry {position}: month {month!r} is not YYYY-MM")
    if not isinstance(url, str) or not url.startswith(URL_PREFIX) or not url.endswith(f"/{month}-excel-data.xlsx"):
        raise ManifestError(f"Entry {position} ({month}): {url!r} is not a Bundesbank XLSX file for this month")
    if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
        raise ManifestError(f"Entry {position} ({month}): checksum {digest!r} is not sha256 in lowercase hex")
    return MonthFile(month=month, url=url, sha256=digest)


def _session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    return session


def _fetch(http: requests.Session, entry: MonthFile, timeout: float) -> bytes:
    return _get(http, entry.url, timeout, entry.month).content


def _get(http: requests.Session, url: str, timeout: float, label: str, params: dict | None = None) -> requests.Response:
    try:
        response = http.get(url, params=params, timeout=timeout)
    except requests.RequestException as exc:
        raise DownloadError(f"{label}: could not reach the Bundesbank: {exc}") from exc
    if response.status_code != 200:
        raise DownloadError(f"{label}: HTTP {response.status_code} for {url}")
    return response


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
