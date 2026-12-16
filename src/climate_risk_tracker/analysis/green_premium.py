"""Green premium: yield difference between green Federal securities and their twins (issue #104).

ADR-0010, E4 and amendment of 2026-12-03 (R2). Per pair and trading day on which both
securities are quoted:

    premium_bp = (yield of the green security - yield of the twin) * 100

in basis points, from the column "Rendite" of the Bundesbank monthly files. A negative value
is a green premium: the green security yields less than its conventional twin. Because the
yield is used directly, the coupon plays no role; zero-coupon and coupon pairs are treated
alike.

Days with a remaining maturity below one year (the day lies after the maturity minus one
calendar year) stay in the daily frame but do not enter the statistics; they are counted.
Close to maturity a small price change moves the yield strongly, rounding of price and yield
weighs accordingly, and money-market effects cover the premium. The limit of one year was
fixed in advance, not chosen from the data.

The evaluation is descriptive. It does not split the premium into causes (green preference,
liquidity, safe haven, use as collateral) and claims no causality.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import pandas as pd

from climate_risk_tracker.data.bundesbank_kurse import BundesbankPrices
from climate_risk_tracker.data.green_twins import GreenPair

BASIS_POINTS = 100.0  # percentage points to basis points
MIN_REMAINING = pd.DateOffset(years=1)
DAYS_PER_YEAR = 365.25  # remaining maturity in years, for the plot over maturity
COUPON_TOLERANCE = 1e-9  # percent

DAILY_COLUMNS = ["green_yield_pct", "twin_yield_pct", "premium_bp", "remaining_years", "included"]
STATISTICS_COLUMNS = [
    "pair",
    "green",
    "twin",
    "coupon",
    "maturity",
    "first",
    "last",
    "days",
    "excluded_days",
    "only_green_days",
    "only_twin_days",
    "gaps_green",
    "gaps_twin",
    "mean_bp",
    "median_bp",
    "min_bp",
    "max_bp",
    "std_bp",
    "share_negative",
    "mean_remaining_years",
]


class PairMismatchError(ValueError):
    """A security of a pair is missing from the monthly files, or its coupon or maturity in the
    files differs from the pair list (ADR-0010, R2: wrong assignment)."""


@dataclass(frozen=True)
class GreenPremium:
    """Result of ``green_premium``.

    Attributes:
        daily: Per pair name a frame indexed by date with the columns ``DAILY_COLUMNS``
            (see ``premium``), in the order of the pairs.
        statistics: One row per pair with the columns ``STATISTICS_COLUMNS``
            (see ``statistics_row``), in the order of the pairs.
    """

    daily: dict[str, pd.DataFrame]
    statistics: pd.DataFrame


def green_premium(prices: BundesbankPrices, pairs: Sequence[GreenPair]) -> GreenPremium:
    """Check the pairs against the monthly files and compute premium and statistics per pair.

    Args:
        prices: Result of ``bundesbank_kurse.load_prices`` for all ISINs of ``pairs``.
        pairs: Pairs from ``green_twins.load_pairs``.

    Raises:
        PairMismatchError: If a security is missing or its coupon or maturity does not match.
        ValueError: If a pair has no day on which both securities are quoted.
    """
    check_pairs(prices.prices, pairs)
    daily = {pair.name: premium(prices.prices, pair) for pair in pairs}
    rows = [statistics_row(pair, daily[pair.name], prices) for pair in pairs]
    return GreenPremium(daily=daily, statistics=pd.DataFrame(rows, columns=STATISTICS_COLUMNS))


def check_pairs(prices: pd.DataFrame, pairs: Sequence[GreenPair]) -> None:
    """Both securities of every pair have, on every day, the coupon and maturity of the pair list.

    Args:
        prices: Frame with the columns ``isin``, ``coupon`` and ``maturity``
            (``bundesbank_kurse.COLUMNS``).
        pairs: Pairs from ``green_twins.load_pairs``.

    Raises:
        PairMismatchError: Naming pair, ISIN and the values found.
    """
    for pair in pairs:
        maturity = pd.Timestamp(pair.maturity)
        for role, isin in (("green", pair.green), ("twin", pair.twin)):
            rows = prices[prices["isin"] == isin]
            if rows.empty:
                raise PairMismatchError(f"{pair.name}: {role} {isin} does not occur in the monthly files")
            where = f"{pair.name}: {role} {isin} has"
            coupons = sorted(set(rows["coupon"]))
            if any(abs(coupon - pair.coupon) > COUPON_TOLERANCE for coupon in coupons):
                raise PairMismatchError(f"{where} coupon {coupons} in the monthly files, the pair list says {pair.coupon}")
            maturities = sorted(set(rows["maturity"]))
            if maturities != [maturity]:
                found = [day.date().isoformat() for day in maturities]
                raise PairMismatchError(f"{where} maturity {found} in the monthly files, the pair list says {pair.maturity.isoformat()}")


def premium(prices: pd.DataFrame, pair: GreenPair) -> pd.DataFrame:
    """Daily premium of one pair on the days on which both securities are quoted.

    Args:
        prices: Frame with the columns ``date``, ``isin`` and ``yield_pct``.
        pair: The pair.

    Returns:
        Frame indexed by ``date`` (ascending) with ``green_yield_pct`` and ``twin_yield_pct``
        (yield in percent), ``premium_bp`` (green minus twin in basis points; negative = green
        premium), ``remaining_years`` (days to maturity / 365.25) and ``included`` (False if
        the remaining maturity is below one year).

    Raises:
        ValueError: If there is no day on which both securities are quoted.
    """
    green = _yields(prices, pair.green).rename("green_yield_pct")
    twin = _yields(prices, pair.twin).rename("twin_yield_pct")
    frame = pd.concat([green, twin], axis=1, join="inner").sort_index()
    if frame.empty:
        raise ValueError(f"{pair.name}: no day on which {pair.green} and {pair.twin} are both quoted")

    maturity = pd.Timestamp(pair.maturity)
    frame["premium_bp"] = (frame["green_yield_pct"] - frame["twin_yield_pct"]) * BASIS_POINTS
    frame["remaining_years"] = (maturity - frame.index).days / DAYS_PER_YEAR
    frame["included"] = frame.index <= maturity - MIN_REMAINING
    frame.index.name = "date"
    return frame[DAILY_COLUMNS]


def statistics_row(pair: GreenPair, daily: pd.DataFrame, prices: BundesbankPrices) -> dict:
    """Statistics of one pair over the included days, and the counts of the other days.

    Returns:
        Dict with the keys ``STATISTICS_COLUMNS``: pair name, ISINs, coupon, maturity;
        ``first`` and ``last`` included day; ``days`` included and ``excluded_days`` (remaining
        maturity below one year); ``only_green_days`` and ``only_twin_days`` (quoted without
        the other security, e.g. the twin before the first listing of the green security);
        ``gaps_green`` and ``gaps_twin`` (missing between first and last listing,
        ``load_prices.gaps``); mean, median, minimum, maximum and standard deviation
        (ddof = 1) of the premium in basis points; ``share_negative`` (share of included days
        with a premium below zero, between 0 and 1); ``mean_remaining_years`` over the
        included days. Statistics are NaN and first and last NaT if no day is included.
    """
    included = daily[daily["included"]]
    values = included["premium_bp"]
    green_days = set(prices.prices.loc[prices.prices["isin"] == pair.green, "date"])
    twin_days = set(prices.prices.loc[prices.prices["isin"] == pair.twin, "date"])
    gaps = prices.gaps.groupby("isin").size()
    empty = values.empty
    return {
        "pair": pair.name,
        "green": pair.green,
        "twin": pair.twin,
        "coupon": pair.coupon,
        "maturity": pd.Timestamp(pair.maturity),
        "first": pd.NaT if empty else included.index[0],
        "last": pd.NaT if empty else included.index[-1],
        "days": len(values),
        "excluded_days": int((~daily["included"]).sum()),
        "only_green_days": len(green_days - twin_days),
        "only_twin_days": len(twin_days - green_days),
        "gaps_green": int(gaps.get(pair.green, 0)),
        "gaps_twin": int(gaps.get(pair.twin, 0)),
        "mean_bp": values.mean(),
        "median_bp": values.median(),
        "min_bp": values.min(),
        "max_bp": values.max(),
        "std_bp": values.std(ddof=1),
        "share_negative": float("nan") if empty else float((values < 0).mean()),
        "mean_remaining_years": included["remaining_years"].mean(),
    }


def _yields(prices: pd.DataFrame, isin: str) -> pd.Series:
    return prices.loc[prices["isin"] == isin].set_index("date")["yield_pct"]
