"""Datasets for the regression and the backtests (issues #10, #101; ADR-0008, ADR-0010).

Two datasets, each with the data state (``as_of``) of its sources:

- ``regression_dataset``: monthly log returns of the green Federal bond 2030 and changes of
  the ECB 5-year AAA yield, matched by month of observation (ADR-0010, E3). The regression
  is explanatory, so no publication lag is added (ADR-0008, E1).
- ``daily_returns``: daily log returns of the green Federal bond 2030, its conventional
  twin and the Bundesbank 5-year reference, by date of observation and each on its own
  calendar. The rule "forecast for t uses observations up to t-1" belongs to the backtest
  (issue #13), not to this module.

``as_of`` is the data state of a series: the cut-off date for the bond prices from the
monthly files, the time of the request for the rate series (``sources``, ADR-0008, E4).
It is not the publication time of an observation.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import NamedTuple

import pandas as pd

from climate_risk_tracker.analysis.metrics import log_returns, zero_coupon_returns
from climate_risk_tracker.analysis.monthly import (
    CommonMonths,
    common_months,
    month_end_values,
    monthly_changes,
    monthly_log_returns,
)
from climate_risk_tracker.data.bundesbank_kurse import GREEN_BOND, TWIN_BOND
from climate_risk_tracker.data.sources import SOURCE_BUND, SOURCE_ECB, SOURCE_PRICES, Sources

GREEN = "Grüne Bundesanleihe 2030"
TWIN = "Zwilling 2030"
BUND = "Bund 5 Jahre"
YIELD = "Zins"
BUND_MATURITY_YEARS = 5
RETURN_COLUMN = "green_log_return"  # regression dataset: monthly log return of the green bond
CHANGE_COLUMN = "yield_change_pp"  # regression dataset: monthly yield change in percentage points

ISIN_NAMES = {GREEN_BOND: GREEN, TWIN_BOND: TWIN}
SOURCE_TEXT = {
    GREEN: "Deutsche Bundesbank, Kurse und Renditen börsennotierter Bundeswertpapiere, DE0001030708",
    TWIN: "Deutsche Bundesbank, Kurse und Renditen börsennotierter Bundeswertpapiere, DE0001102507",
    BUND: "Deutsche Bundesbank, Zinsstruktur börsennotierter Bundeswertpapiere, Spot-Rate 5 Jahre (BBSIS)",
    YIELD: "EZB-Statistiken, Zinsstrukturkurve AAA-Staatsanleihen Euroraum, Spot-Rate 5 Jahre (YC)",
}


class RegressionDataset(NamedTuple):
    """Result of ``regression_dataset``.

    Attributes:
        data: One row per common month end, columns ``green_log_return`` and
            ``yield_change_pp`` (change in percentage points).
        common: Common months, limiting series and gaps (``monthly.common_months``).
        as_of: Data state per series.
    """

    data: pd.DataFrame
    common: CommonMonths
    as_of: Mapping[str, pd.Timestamp]


class DailyReturns(NamedTuple):
    """Result of ``daily_returns``.

    Attributes:
        returns: Daily log returns by series name (``GREEN``, ``TWIN``, ``BUND``), each
            indexed by date of observation.
        as_of: Data state per series.
    """

    returns: Mapping[str, pd.Series]
    as_of: Mapping[str, pd.Timestamp]


def regression_dataset(
    green: pd.Series,
    ecb_yield: pd.Series,
    *,
    as_of_green: str | pd.Timestamp,
    as_of_yield: str | pd.Timestamp,
) -> RegressionDataset:
    """Monthly log returns of the green bond and yield changes in the months both exist.

    Each series is aggregated with its own data state, so a month that is not complete
    for a source counts as missing for that source (ADR-0006).

    Args:
        green: Daily prices of the green Federal bond 2030, positive, indexed by date.
        ecb_yield: Daily ECB 5-year AAA yield in percent, indexed by date.
        as_of_green: Data state of the prices (cut-off date).
        as_of_yield: Time of the ECB request.

    Returns:
        ``RegressionDataset``.

    Raises:
        TypeError, ValueError: As in ``monthly`` for invalid series or no common month.
    """
    as_of = {GREEN: pd.Timestamp(as_of_green), YIELD: pd.Timestamp(as_of_yield)}
    green_returns = monthly_log_returns(month_end_values(green, as_of=_local_date(as_of[GREEN])))
    yield_changes = monthly_changes(month_end_values(ecb_yield, as_of=_local_date(as_of[YIELD])))
    common = common_months({GREEN: green_returns, YIELD: yield_changes})
    data = pd.DataFrame({RETURN_COLUMN: green_returns.loc[common.months], CHANGE_COLUMN: yield_changes.loc[common.months]})
    data.index.name = "month_end"
    return RegressionDataset(data, common, as_of)


def daily_returns(
    green: pd.Series,
    twin: pd.Series,
    bund_yield: pd.Series,
    *,
    as_of_prices: str | pd.Timestamp,
    as_of_bund: str | pd.Timestamp,
) -> DailyReturns:
    """Daily log returns of the bond pair and of the Bundesbank 5-year reference.

    The bonds have a coupon of 0 %, so the log return of the price is the whole return
    (ADR-0010, E1). The reference is a constructed zero-coupon bond with constant maturity
    (``metrics.zero_coupon_returns``, T = 5, ADR-0010, E2).

    Args:
        green, twin: Daily prices, positive, indexed by date.
        bund_yield: Daily Bundesbank 5-year spot rate in percent, indexed by date.
        as_of_prices: Data state of the prices (cut-off date).
        as_of_bund: Time of the Bundesbank request.

    Returns:
        ``DailyReturns``.

    Raises:
        TypeError, ValueError: As in ``metrics`` for invalid series.
    """
    returns = {
        GREEN: log_returns(green.sort_index()).rename(GREEN),
        TWIN: log_returns(twin.sort_index()).rename(TWIN),
        BUND: zero_coupon_returns(bund_yield.sort_index(), maturity_years=BUND_MATURITY_YEARS).rename(BUND),
    }
    as_of = {GREEN: pd.Timestamp(as_of_prices), TWIN: pd.Timestamp(as_of_prices), BUND: pd.Timestamp(as_of_bund)}
    return DailyReturns(returns, as_of)


def build_datasets(sources: Sources) -> tuple[RegressionDataset, DailyReturns]:
    """Both datasets from the loaded sources (``sources.load_sources``)."""
    regression = regression_dataset(
        sources.green,
        sources.ecb_yield,
        as_of_green=sources.as_of[SOURCE_PRICES],
        as_of_yield=sources.as_of[SOURCE_ECB],
    )
    daily = daily_returns(
        sources.green,
        sources.twin,
        sources.bund_yield,
        as_of_prices=sources.as_of[SOURCE_PRICES],
        as_of_bund=sources.as_of[SOURCE_BUND],
    )
    return regression, daily


REGRESSION_FILE = "regression_monatlich.csv"
DAILY_FILES = {GREEN: "tagesrenditen_gruen_2030.csv", TWIN: "tagesrenditen_zwilling_2030.csv", BUND: "tagesrenditen_bund_5j.csv"}
STATE_FILE = "datenstand.json"


def summary(
    regression: RegressionDataset,
    daily: DailyReturns,
    *,
    cutoff: pd.Timestamp | None = None,
    gaps: pd.DataFrame | None = None,
) -> dict:
    """Data state, sources, periods and counts of both datasets, as plain values for JSON.

    Args:
        regression, daily: The datasets.
        cutoff: Cut-off date of all series (``Sources.cutoff``), or None to leave it out.
        gaps: Missing trading days of the bonds (``Sources.gaps``), or None to leave them out.
    """
    common = regression.common
    info: dict = {}
    if cutoff is not None:
        info["cutoff"] = pd.Timestamp(cutoff).date().isoformat()
    info["as_of"] = {name: ts.isoformat() for name, ts in {**regression.as_of, **daily.as_of}.items()}
    info["sources"] = {name: SOURCE_TEXT[name] for name in info["as_of"]}
    info["regression"] = {
        "start": common.start.date().isoformat(),
        "end": common.end.date().isoformat(),
        "months": len(common.months),
        "start_limited_by": list(common.start_limited_by),
        "end_limited_by": list(common.end_limited_by),
        "gaps": [d.date().isoformat() for d in common.gaps],
    }
    info["daily"] = {
        name: {"start": r.index[0].date().isoformat(), "end": r.index[-1].date().isoformat(), "returns": len(r)} for name, r in daily.returns.items()
    }
    if gaps is not None:
        info["missing_days"] = {ISIN_NAMES.get(isin, isin): [d.date().isoformat() for d in group["date"]] for isin, group in gaps.groupby("isin")}
    return info


def write_datasets(
    regression: RegressionDataset,
    daily: DailyReturns,
    directory: Path,
    *,
    cutoff: pd.Timestamp | None = None,
    gaps: pd.DataFrame | None = None,
) -> list[Path]:
    """Write both datasets and their data state into ``directory`` (created if missing).

    The files are derived intermediate files that ``scripts/analysis/build_dataset.py`` rebuilds
    from the public sources at any time; they belong in an ignored folder such as
    ``ergebnis/datensatz/``. ``cutoff`` and ``gaps`` go into the data state (see ``summary``).

    Returns:
        Paths of the written files.
    """
    directory.mkdir(parents=True, exist_ok=True)
    written = [directory / REGRESSION_FILE]
    regression.data.to_csv(written[0], date_format="%Y-%m-%d")
    for name, file_name in DAILY_FILES.items():
        path = directory / file_name
        daily.returns[name].rename("log_return").to_csv(path, index_label="date", date_format="%Y-%m-%d")
        written.append(path)
    state = directory / STATE_FILE
    content = summary(regression, daily, cutoff=cutoff, gaps=gaps)
    state.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    written.append(state)
    return written


def read_daily_returns(directory: Path) -> tuple[DailyReturns, pd.Timestamp]:
    """Read the daily return series and their data state written by ``write_datasets``.

    Args:
        directory: Folder with the files, e.g. ``ergebnis/datensatz/``.

    Returns:
        ``DailyReturns`` (series named and indexed by date as written) and the cut-off date.

    Raises:
        FileNotFoundError: A file is missing; run ``scripts/analysis/build_dataset.py`` first.
        ValueError: The data state has no cut-off date or no data state for a series.
    """
    state = _read_state(directory, DAILY_FILES)
    returns = {}
    for name, file_name in DAILY_FILES.items():
        frame = pd.read_csv(directory / file_name, index_col="date", parse_dates=True)
        returns[name] = frame["log_return"].rename(name)
    as_of = {name: pd.Timestamp(state["as_of"][name]) for name in DAILY_FILES}
    return DailyReturns(returns, as_of), pd.Timestamp(state["cutoff"])


def read_regression_dataset(directory: Path) -> tuple[RegressionDataset, pd.Timestamp]:
    """Read the regression dataset and its data state written by ``write_datasets``.

    The months come from the CSV file. Limiting series and gaps come from the data state,
    because the file holds only the common months.

    Args:
        directory: Folder with the files, e.g. ``ergebnis/datensatz/``.

    Returns:
        ``RegressionDataset`` and the cut-off date.

    Raises:
        FileNotFoundError: A file is missing; run ``scripts/analysis/build_dataset.py`` first.
        ValueError: The data state has no cut-off date, no data state for the bond or the
            yield, or its months do not fit the file.
    """
    state = _read_state(directory, (GREEN, YIELD))
    data = pd.read_csv(directory / REGRESSION_FILE, index_col="month_end", parse_dates=True)
    months = pd.DatetimeIndex(data.index)
    info = state.get("regression", {})
    fits = (
        not months.empty
        and len(months) == info.get("months")
        and months[0] == pd.Timestamp(info.get("start"))
        and months[-1] == pd.Timestamp(info.get("end"))
    )
    if not fits:
        raise ValueError(f"{directory / REGRESSION_FILE}: months do not fit the data state in {STATE_FILE}")
    common = CommonMonths(
        months=months,
        start=months[0],
        end=months[-1],
        start_limited_by=tuple(info["start_limited_by"]),
        end_limited_by=tuple(info["end_limited_by"]),
        gaps=pd.DatetimeIndex(pd.to_datetime(info["gaps"])),
    )
    as_of = {name: pd.Timestamp(state["as_of"][name]) for name in (GREEN, YIELD)}
    return RegressionDataset(data, common, as_of), pd.Timestamp(state["cutoff"])


def _read_state(directory: Path, names: Iterable[str]) -> dict:
    """Data state written by ``write_datasets``, checked for the cut-off date and the series ``names``."""
    state = json.loads((directory / STATE_FILE).read_text(encoding="utf-8"))
    if "cutoff" not in state:
        raise ValueError(f"{directory / STATE_FILE}: no cut-off date")
    missing = [name for name in names if name not in state.get("as_of", {})]
    if missing:
        raise ValueError(f"{directory / STATE_FILE}: no data state for {', '.join(missing)}")
    return state


def _local_date(timestamp: pd.Timestamp) -> pd.Timestamp:
    """Calendar date of a data state, in its own time zone if it has one."""
    if timestamp.tzinfo is not None:
        timestamp = timestamp.tz_localize(None)
    return timestamp.normalize()
