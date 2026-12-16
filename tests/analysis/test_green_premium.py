"""Unit tests for climate_risk_tracker.analysis.green_premium.

All price frames are small and invented; expected values are computed by hand in the comments.
"""

from datetime import date

import pandas as pd
import pytest

from climate_risk_tracker.analysis.green_premium import (
    DAILY_COLUMNS,
    STATISTICS_COLUMNS,
    PairMismatchError,
    check_pairs,
    green_premium,
    premium,
)
from climate_risk_tracker.data.bundesbank_kurse import BundesbankPrices
from climate_risk_tracker.data.green_twins import GreenPair

GREEN, TWIN = "DE0001030740", "DE0001141869"
PAIR = GreenPair("Bobl/g 2027", GREEN, TWIN, 1.3, date(2027, 10, 15))


def rows(isin: str, yields: dict[str, float], *, coupon: float = 1.3, maturity: str = "2027-10-15") -> list[dict]:
    return [
        {"date": pd.Timestamp(day), "isin": isin, "yield_pct": value, "coupon": coupon, "maturity": pd.Timestamp(maturity)}
        for day, value in yields.items()
    ]


def frame(*parts: list[dict]) -> pd.DataFrame:
    return pd.DataFrame([row for part in parts for row in part]).sort_values(["date", "isin"], ignore_index=True)


def bundesbank(prices: pd.DataFrame, gaps: list[tuple[str, str]] = ()) -> BundesbankPrices:
    gap_frame = pd.DataFrame([(isin, pd.Timestamp(day)) for isin, day in gaps], columns=["isin", "date"]).astype({"date": "datetime64[ns]"})
    return BundesbankPrices(prices=prices, trading_days=pd.DatetimeIndex(sorted(prices["date"].unique())), gaps=gap_frame)


# --- check_pairs ------------------------------------------------------------------------


def test_check_pairs_accepts_matching_coupon_and_maturity():
    prices = frame(rows(GREEN, {"2026-11-02": 2.0}), rows(TWIN, {"2026-11-02": 2.03}))

    check_pairs(prices, [PAIR])


@pytest.mark.parametrize(
    ("twin_kwargs", "message"),
    [
        ({"coupon": 1.25}, rf"twin {TWIN} has coupon \[1.25\] in the monthly files, the pair list says 1.3"),
        ({"maturity": "2027-04-15"}, rf"twin {TWIN} has maturity \['2027-04-15'\] in the monthly files, the pair list says 2027-10-15"),
    ],
    ids=["coupon", "maturity"],
)
def test_check_pairs_rejects_twin_with_other_coupon_or_maturity(twin_kwargs, message):
    prices = frame(rows(GREEN, {"2026-11-02": 2.0}), rows(TWIN, {"2026-11-02": 2.03}, **twin_kwargs))

    with pytest.raises(PairMismatchError, match=message):
        check_pairs(prices, [PAIR])


def test_check_pairs_rejects_pair_list_that_fits_neither_security():
    # Both securities agree with each other, but not with the list: a wrong entry in the list.
    wrong = GreenPair("Bobl/g 2027", GREEN, TWIN, 1.3, date(2028, 10, 15))
    prices = frame(rows(GREEN, {"2026-11-02": 2.0}), rows(TWIN, {"2026-11-02": 2.03}))

    with pytest.raises(PairMismatchError, match=rf"green {GREEN} has maturity \['2027-10-15'\]"):
        check_pairs(prices, [wrong])


def test_check_pairs_rejects_maturity_that_changes_between_days():
    prices = frame(
        rows(GREEN, {"2026-11-02": 2.0, "2026-11-03": 2.0}),
        rows(TWIN, {"2026-11-02": 2.03}),
        rows(TWIN, {"2026-11-03": 2.03}, maturity="2027-10-16"),
    )

    with pytest.raises(PairMismatchError, match=r"maturity \['2027-10-15', '2027-10-16'\]"):
        check_pairs(prices, [PAIR])


def test_check_pairs_rejects_missing_security():
    prices = frame(rows(GREEN, {"2026-11-02": 2.0}))

    with pytest.raises(PairMismatchError, match=f"twin {TWIN} does not occur"):
        check_pairs(prices, [PAIR])


# --- premium --------------------------------------------------------------------------------


def test_premium_is_green_minus_twin_in_basis_points():
    # (2.00 - 2.03) * 100 = -3; (2.10 - 2.08) * 100 = +2; (1.95 - 1.95) * 100 = 0
    prices = frame(
        rows(GREEN, {"2026-03-02": 2.00, "2026-03-03": 2.10, "2026-03-04": 1.95}),
        rows(TWIN, {"2026-03-02": 2.03, "2026-03-03": 2.08, "2026-03-04": 1.95}),
    )

    result = premium(prices, PAIR)

    assert list(result.columns) == DAILY_COLUMNS
    assert result.index.name == "date"
    assert result["premium_bp"].tolist() == pytest.approx([-3.0, 2.0, 0.0])
    assert result["green_yield_pct"].tolist() == [2.00, 2.10, 1.95]


def test_premium_uses_only_days_on_which_both_are_quoted():
    # The twin is listed earlier (02.03.), the green security misses 04.03. in this example.
    prices = frame(
        rows(GREEN, {"2026-03-03": 2.10, "2026-03-05": 2.00}),
        rows(TWIN, {"2026-03-02": 2.05, "2026-03-03": 2.08, "2026-03-04": 2.06, "2026-03-05": 2.01}),
    )

    result = premium(prices, PAIR)

    assert list(result.index) == [pd.Timestamp("2026-03-03"), pd.Timestamp("2026-03-05")]
    assert result["premium_bp"].tolist() == pytest.approx([2.0, -1.0])


def test_premium_excludes_days_with_less_than_one_year_to_maturity():
    # Maturity 15.10.2027: 15.10.2026 has exactly one year left and is included, 16.10.2026 is not.
    days = {"2026-10-14": 2.0, "2026-10-15": 2.0, "2026-10-16": 2.0}
    prices = frame(rows(GREEN, days), rows(TWIN, days))

    result = premium(prices, PAIR)

    assert result["included"].tolist() == [True, True, False]


def test_premium_of_matured_pair_ends_with_last_quote():
    # Bobl/g 2025: maturity 10.10.2025, last quote 07.10.2025; no day after it, no error.
    matured = GreenPair("Bobl/g 2025", "DE0001030716", "DE0001141828", 0.0, date(2025, 10, 10))
    days = {"2024-10-09": 2.0, "2024-10-10": 2.0, "2025-10-07": 2.0}
    prices = frame(
        rows("DE0001030716", days, coupon=0.0, maturity="2025-10-10"),
        rows("DE0001141828", days, coupon=0.0, maturity="2025-10-10"),
    )

    result = premium(prices, matured)

    assert result.index[-1] == pd.Timestamp("2025-10-07")
    assert result["included"].tolist() == [True, True, False]


def test_remaining_years_are_days_to_maturity_over_365_25():
    # 15.10.2023 to 15.10.2027: 1461 days = 4 * 365.25
    prices = frame(rows(GREEN, {"2023-10-15": 2.0}), rows(TWIN, {"2023-10-15": 2.0}))

    result = premium(prices, PAIR)

    assert result["remaining_years"].iloc[0] == pytest.approx(4.0)


def test_premium_rejects_pair_without_common_day():
    prices = frame(rows(GREEN, {"2026-03-03": 2.0}), rows(TWIN, {"2026-03-02": 2.0}))

    with pytest.raises(ValueError, match="no day on which"):
        premium(prices, PAIR)


# --- green_premium: statistics ----------------------------------------------------------


def test_statistics_over_included_days_only():
    # Included premiums: -3, 2, 0, -1 bp. Excluded (less than one year): +50 bp on 16.10.2026.
    # mean = -2/4 = -0.5; median = (-1 + 0)/2 = -0.5; min -3; max 2
    # std (ddof 1): deviations -2.5, 2.5, 0.5, -0.5 -> squares 6.25 + 6.25 + 0.25 + 0.25 = 13; 13/3 -> sqrt = 2.0817
    # share negative: 2 of 4 = 0.5
    prices = frame(
        rows(GREEN, {"2026-03-02": 2.00, "2026-03-03": 2.10, "2026-03-04": 1.95, "2026-03-05": 2.00, "2026-10-16": 2.50}),
        rows(TWIN, {"2026-02-27": 2.04, "2026-03-02": 2.03, "2026-03-03": 2.08, "2026-03-04": 1.95, "2026-03-05": 2.01, "2026-10-16": 2.00}),
    )

    result = green_premium(bundesbank(prices, gaps=[(TWIN, "2026-03-06")]), [PAIR])

    assert list(result.statistics.columns) == STATISTICS_COLUMNS
    row = result.statistics.iloc[0]
    assert row["pair"] == "Bobl/g 2027"
    assert row["first"] == pd.Timestamp("2026-03-02")
    assert row["last"] == pd.Timestamp("2026-03-05")
    assert row["days"] == 4
    assert row["excluded_days"] == 1
    assert row["only_green_days"] == 0
    assert row["only_twin_days"] == 1
    assert (row["gaps_green"], row["gaps_twin"]) == (0, 1)
    assert row["mean_bp"] == pytest.approx(-0.5)
    assert row["median_bp"] == pytest.approx(-0.5)
    assert row["min_bp"] == pytest.approx(-3.0)
    assert row["max_bp"] == pytest.approx(2.0)
    assert row["std_bp"] == pytest.approx((13 / 3) ** 0.5)
    assert row["share_negative"] == pytest.approx(0.5)
    assert list(result.daily) == ["Bobl/g 2027"]
    assert len(result.daily["Bobl/g 2027"]) == 5


def test_statistics_keep_the_order_of_the_pairs():
    other = GreenPair("Bund/g 2030", "DE0001030708", "DE0001102507", 0.0, date(2030, 8, 15))
    prices = frame(
        rows(GREEN, {"2026-03-02": 2.0}),
        rows(TWIN, {"2026-03-02": 2.0}),
        rows("DE0001030708", {"2026-03-02": 2.5}, coupon=0.0, maturity="2030-08-15"),
        rows("DE0001102507", {"2026-03-02": 2.51}, coupon=0.0, maturity="2030-08-15"),
    )

    result = green_premium(bundesbank(prices), [PAIR, other])

    assert result.statistics["pair"].tolist() == ["Bobl/g 2027", "Bund/g 2030"]
    assert result.statistics["mean_bp"].tolist() == pytest.approx([0.0, -1.0])


def test_statistics_are_empty_when_no_day_is_included():
    days = {"2026-10-16": 2.0, "2026-10-19": 2.0}
    prices = frame(rows(GREEN, days), rows(TWIN, days))

    row = green_premium(bundesbank(prices), [PAIR]).statistics.iloc[0]

    assert row["days"] == 0
    assert row["excluded_days"] == 2
    assert pd.isna(row["first"])
    assert pd.isna(row["mean_bp"])
    assert pd.isna(row["share_negative"])


def test_green_premium_checks_the_pairs_first():
    prices = frame(rows(GREEN, {"2026-03-02": 2.0}), rows(TWIN, {"2026-03-02": 2.0}, coupon=0.0))

    with pytest.raises(PairMismatchError):
        green_premium(bundesbank(prices), [PAIR])
