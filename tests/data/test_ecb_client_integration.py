"""Integration test against the real ECB API.

Skipped by default (see pyproject.toml). Run explicitly with:
    pytest -m integration
"""

import pandas as pd
import pytest

from climate_risk_tracker.data.ecb_client import fetch


@pytest.mark.integration
def test_fetch_real_main_refinancing_rate():
    df = fetch("FM", "D.U2.EUR.4F.KR.MRR_FR.LEV", "2024-01-01")

    assert list(df.columns) == ["date", "value"]
    assert len(df) > 0
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert df["date"].is_monotonic_increasing
    assert df["value"].between(-1, 20).all()  # plausible range for a policy rate in %


@pytest.mark.integration
def test_load_real_yield_5y_aaa():
    from climate_risk_tracker.data.series import YIELD_5Y_AAA, load_yield_5y_aaa

    df = load_yield_5y_aaa()

    assert list(df.columns) == ["date", "value"]
    assert df["date"].iloc[0] >= pd.Timestamp(YIELD_5Y_AAA.start)
    assert df["date"].is_unique and df["date"].is_monotonic_increasing
    assert (df["date"].dt.day_of_week < 5).all()  # business days only
    assert df["value"].between(-2, 10).all()  # plausible range for a 5-year AAA yield in %
