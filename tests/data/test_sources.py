"""Unit tests for climate_risk_tracker.data.sources. All loaders are replaced, no network."""

import pandas as pd
import pytest

from climate_risk_tracker.data import sources
from climate_risk_tracker.data.bundesbank_download import MonthFile
from climate_risk_tracker.data.bundesbank_kurse import GREEN_BOND, TWIN_BOND, TWIN_PAIR, BundesbankPrices
from climate_risk_tracker.data.sources import SOURCE_BUND, SOURCE_ECB, SOURCE_PRICES, load_sources

NOW = pd.Timestamp("2026-12-01 18:30:00", tz="Europe/Berlin")
MANIFEST = [MonthFile(month, f"https://example.org/{month}.xlsx", "0" * 64) for month in ("2026-10", "2026-11")]


def rates(*rows: tuple[str, float]) -> pd.DataFrame:
    """Loader result: rows of (date, value)."""
    dates, values = zip(*rows, strict=True)
    return pd.DataFrame({"date": pd.to_datetime(dates), "value": values})


PRICES = pd.DataFrame(
    {
        "date": pd.to_datetime(["2026-10-30", "2026-10-30", "2026-11-30", "2026-11-30"]),
        "isin": [GREEN_BOND, TWIN_BOND, GREEN_BOND, TWIN_BOND],
        "price": [92.0, 91.9, 92.5, 92.4],
        "dirty_price": [92.0, 91.9, 92.5, 92.4],
        "yield_pct": [2.1, 2.11, 2.0, 2.01],
    }
)
GAPS = pd.DataFrame({"isin": [GREEN_BOND], "date": pd.to_datetime(["2026-11-02"])})


@pytest.fixture
def loaded(monkeypatch):
    """Replace every loader; the calls are recorded."""
    calls = {}

    def fake_manifest(path):
        calls["manifest"] = path
        return MANIFEST

    def fake_prices(manifest, directory, isins):
        calls["prices"] = (manifest, directory, isins)
        return BundesbankPrices(prices=PRICES, trading_days=pd.DatetimeIndex(PRICES["date"].unique()), gaps=GAPS)

    monkeypatch.setattr(sources, "load_manifest", fake_manifest)
    monkeypatch.setattr(sources, "load_prices", fake_prices)
    # Both rate series run beyond the cut-off date, as the real ones do.
    monkeypatch.setattr(sources, "load_bund_spot_5y", lambda: rates(("2026-11-27", 3.10), ("2026-11-30", 3.05), ("2026-12-01", 3.10)))
    monkeypatch.setattr(sources, "load_yield_5y_aaa", lambda: rates(("2026-11-30", 2.60), ("2026-12-01", 2.62)))
    return calls


def test_cutoff_is_the_last_day_of_the_last_month_in_the_address_list(loaded):
    assert load_sources(now=NOW).cutoff == pd.Timestamp("2026-11-30")


def test_rate_series_are_cut_at_the_cutoff(loaded):
    result = load_sources(now=NOW)

    assert result.bund_yield.index.max() == pd.Timestamp("2026-11-30")
    assert result.bund_yield.tolist() == [3.10, 3.05]
    assert result.ecb_yield.tolist() == [2.60]


def test_prices_are_split_by_isin(loaded):
    result = load_sources(now=NOW)

    assert result.green.tolist() == [92.0, 92.5]
    assert result.twin.tolist() == [91.9, 92.4]
    assert result.green.index.equals(pd.DatetimeIndex(["2026-10-30", "2026-11-30"]))


def test_data_state_is_cutoff_for_files_and_request_time_for_rates(loaded):
    result = load_sources(now=NOW)

    assert result.as_of == {SOURCE_PRICES: pd.Timestamp("2026-11-30"), SOURCE_BUND: NOW, SOURCE_ECB: NOW}


def test_months_and_gaps_are_passed_on(loaded):
    result = load_sources(now=NOW)

    assert result.months == ("2026-10", "2026-11")
    pd.testing.assert_frame_equal(result.gaps, GAPS)


def test_loaders_get_address_list_folder_and_twin_pair(loaded):
    load_sources("liste.toml", "ordner", now=NOW)

    assert loaded["manifest"] == "liste.toml"
    assert loaded["prices"] == (MANIFEST, "ordner", TWIN_PAIR)


def test_default_paths_are_the_ones_of_the_repo(loaded):
    load_sources(now=NOW)

    assert loaded["manifest"] == sources.MANIFEST
    assert loaded["prices"][1] == sources.DIRECTORY


def test_request_time_defaults_to_now_in_berlin(loaded):
    before = pd.Timestamp.now(tz="Europe/Berlin").floor("s")

    as_of = load_sources().as_of[SOURCE_BUND]

    assert str(as_of.tz) == "Europe/Berlin"
    assert before <= as_of <= pd.Timestamp.now(tz="Europe/Berlin")
