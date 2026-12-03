"""Integration tests against the real Bundesbank SDMX Web Service.

Skipped by default (see pyproject.toml). Run explicitly with:
    pytest -m integration
"""

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.metrics import zero_coupon_returns
from climate_risk_tracker.data.series import BUND_SPOT_5Y, load_bund_spot_5y


@pytest.mark.integration
def test_load_real_bund_spot_5y():
    df = load_bund_spot_5y()

    assert list(df.columns) == ["date", "value"]
    assert df["date"].iloc[0] == pd.Timestamp(BUND_SPOT_5Y.start)  # first value of the series
    assert df["date"].is_unique and df["date"].is_monotonic_increasing
    assert (df["date"].dt.day_of_week < 5).all()  # trading days only, "." days are dropped
    assert len(df[df["date"] <= "2026-11-30"]) == 7442  # count from spike #92 and issue #99
    assert df["value"].between(-1.5, 7).all()  # 5-year Bund spot rate since 1997: about -0.9 % to 5.5 %


@pytest.mark.integration
def test_real_bund_spot_5y_gives_plausible_daily_returns():
    yields = load_bund_spot_5y().set_index("date")["value"]

    returns = zero_coupon_returns(yields, maturity_years=5)

    assert len(returns) == len(yields) - 1
    assert np.isfinite(returns).all()
    assert returns.abs().max() < 0.03  # a 5-year bond does not move 3 % in one day
