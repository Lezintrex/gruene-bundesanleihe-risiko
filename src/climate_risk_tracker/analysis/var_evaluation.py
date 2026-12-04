"""VaR and ES backtest per series, period, method and level (issue #94; ADR-0009, E2, E3, E6).

Forecasts for day t use only the returns up to t-1 (ADR-0008):
- Normal: sigma_t from the baseline ``HistoricalVolatility`` (sample standard deviation of
  the last 250 returns, ``backtest.walk_forward``); VaR and ES with mean zero (``risk.py``).
- Historical simulation: VaR and ES from the losses of the same 250 returns (``risk.py``).

The evaluation runs on the full backtest period of every series. The long reference series
is also evaluated on the backtest period of the bond pair, with its estimation window before
that period (ADR-0009, amendment of 01.12.2026). Only presentation-free numbers live here;
the report is rendered in ``reporting.backtest``.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd

from climate_risk_tracker.analysis.backtest import ESTIMATION_WINDOW, HistoricalVolatility, walk_forward
from climate_risk_tracker.analysis.baseline import PERIOD_FULL
from climate_risk_tracker.analysis.risk import historical_es, historical_var, normal_es, normal_var
from climate_risk_tracker.analysis.var_backtest import BASEL_DAYS, BASEL_LEVEL, exceedances, traffic_light, var_backtest

PERIOD_PAIR = "pair"
METHOD_NORMAL = "normal"
METHOD_HISTORICAL = "historical"
METHODS = (METHOD_NORMAL, METHOD_HISTORICAL)
LEVELS = (0.95, 0.99)


def var_es_forecasts(returns: pd.Series, *, window: int = ESTIMATION_WINDOW) -> dict[tuple[str, float], pd.DataFrame]:
    """VaR and ES forecasts for every backtest day, per method and level.

    Args:
        returns: Daily log returns indexed by date.
        window: Estimation window in returns (ADR-0009, E7).

    Returns:
        Mapping (method, level) -> DataFrame indexed by date t with the columns
        ``log_return`` (r_t), ``var`` and ``es`` (positive loss amounts). All frames have the
        same days: from the return at position ``window`` (the 251st) to the last one.

    Raises:
        TypeError, ValueError: As in ``backtest.walk_forward``.
    """
    baseline = walk_forward(returns, HistoricalVolatility(window))
    # Window of the `window` returns ending at t, moved by one day: the value on t uses t-window .. t-1.
    rolling = returns.rolling(window, min_periods=window)
    forecasts = {}
    for level in LEVELS:
        forecasts[METHOD_NORMAL, level] = pd.DataFrame(
            {
                "log_return": baseline["log_return"],
                "var": baseline["sigma"].map(lambda s, a=level: normal_var(s, a)),
                "es": baseline["sigma"].map(lambda s, a=level: normal_es(s, a)),
            }
        )
        historical = pd.DataFrame(
            {
                "var": rolling.apply(lambda w, a=level: historical_var(w, a), raw=True).shift(1),
                "es": rolling.apply(lambda w, a=level: historical_es(w, a), raw=True).shift(1),
            }
        ).loc[baseline.index]
        forecasts[METHOD_HISTORICAL, level] = pd.concat([baseline[["log_return"]], historical], axis=1)
    return forecasts


def evaluate(forecast: pd.DataFrame, level: float) -> dict:
    """VaR tests (E2) and descriptive ES comparison (E3) for one frame of ``var_es_forecasts``.

    The ES comparison takes the days with an exceedance and compares the mean observed loss
    with the mean ES forecast on exactly those days. Without exceedances both means are NaN.

    Returns:
        Flat dict: start, end, days, expected, observed, rate, LR and p-value of the three
        tests (None if not computable), es_days, mean_loss, mean_es.

    Raises:
        ValueError: ``forecast`` has no day, e.g. a reference that ends before the pair starts.
    """
    if forecast.empty:
        raise ValueError("no backtest day in the period")
    result = var_backtest(forecast["log_return"], forecast["var"], level)
    hits = exceedances(forecast["log_return"], forecast["var"])
    return {
        "start": forecast.index[0],
        "end": forecast.index[-1],
        "days": result.days,
        "expected": result.expected,
        "observed": result.observed,
        "rate": result.rate,
        "kupiec_lr": result.kupiec.lr,
        "kupiec_p": result.kupiec.p_value,
        "independence_lr": result.independence.lr,
        "independence_p": result.independence.p_value,
        "cc_lr": result.conditional_coverage.lr,
        "cc_p": result.conditional_coverage.p_value,
        "es_days": int(hits.sum()),
        "mean_loss": float(-forecast.loc[hits, "log_return"].mean()) if hits.any() else np.nan,
        "mean_es": float(forecast.loc[hits, "es"].mean()) if hits.any() else np.nan,
    }


def backtest_tables(returns: Mapping[str, pd.Series], *, reference: str, pair: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Backtest table and Basel traffic lights for all series.

    Rows follow the order of ``returns``. Every series is evaluated over its full backtest
    period; ``reference`` additionally right after it on the backtest period of ``pair``.

    Args:
        returns: Daily log returns by series name; put the reference first (ADR-0010).
        reference: Name of the long reference series.
        pair: Name of the series whose backtest period restricts the reference.

    Returns:
        (table, traffic_lights). ``table`` has one row per series, period, method and level
        with the columns ``series``, ``period``, ``method``, ``level`` and those of ``evaluate``.
        ``traffic_lights`` has one row per series and method for the 99 % VaR over the last
        250 days of the full backtest period: ``series``, ``method``, ``start``, ``end``,
        ``exceedances``, ``zone``.

    Raises:
        KeyError: ``reference`` or ``pair`` not in ``returns``.
        TypeError, ValueError: As in ``var_es_forecasts``.
    """
    for name in (reference, pair):
        if name not in returns:
            raise KeyError(f"{name!r} is not among the series {list(returns)}")
    forecasts = {name: var_es_forecasts(series) for name, series in returns.items()}
    pair_days = forecasts[pair][METHOD_NORMAL, LEVELS[0]].index
    pair_start, pair_end = pair_days[0], pair_days[-1]

    rows, lights = [], []
    for name, by_key in forecasts.items():
        periods = {PERIOD_FULL: (None, None)}
        if name == reference:
            periods[PERIOD_PAIR] = (pair_start, pair_end)
        for period, (start, end) in periods.items():
            for method in METHODS:
                for level in LEVELS:
                    frame = by_key[method, level].loc[start:end]
                    rows.append({"series": name, "period": period, "method": method, "level": level, **evaluate(frame, level)})
        for method in METHODS:
            frame = by_key[method, BASEL_LEVEL]
            light = traffic_light(exceedances(frame["log_return"], frame["var"]))
            last = frame.index[-BASEL_DAYS:]
            lights.append({"series": name, "method": method, "start": last[0], "end": last[-1], "exceedances": light.exceedances, "zone": light.zone})
    return pd.DataFrame(rows), pd.DataFrame(lights)
