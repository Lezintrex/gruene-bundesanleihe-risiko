"""Model comparison: baseline, EWMA and GARCH on their common forecast days (issue #135).

Every model runs once per series through the walk-forward frame (forecast for t from the
returns up to t-1, ADR-0008). The comparison then uses only the common forecast days, the
days on which every model has a forecast: from day 501 with GARCH, from day 251 without
it. Days without a GARCH forecast (first estimate not converged) drop out for all models.
This holds for the loss functions and for the VaR backtest alike, so all numbers of one
series refer to the same days (ADR-0009, amendment of 15.12.2026). The M2 backtest of the
baseline from day 251 (``var_evaluation``) is not touched.

The long reference series is also evaluated on the period of the bond pair: its own days
between the first and last common day of the pair, with its forecasts from the full run,
so its estimation window lies before that period (G5).

Per model only the normal VaR and ES are evaluated: they need nothing but sigma_t, which
every model gives. Historical simulation has no model and stays in the M2 backtest.

Only presentation-free numbers live here; the report is rendered in #49.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import reduce
from typing import NamedTuple

import pandas as pd

from climate_risk_tracker.analysis.backtest import HistoricalVolatility, VolatilityModel, walk_forward
from climate_risk_tracker.analysis.baseline import PERIOD_FULL
from climate_risk_tracker.analysis.losses import compare, mse, qlike
from climate_risk_tracker.analysis.risk import normal_es, normal_var
from climate_risk_tracker.analysis.var_evaluation import LEVELS, PERIOD_PAIR, evaluate
from climate_risk_tracker.analysis.volatility_models import EWMAVolatility, GARCHVolatility

MODEL_BASELINE = "Baseline"
MODEL_EWMA = "EWMA"
MODEL_GARCH = "GARCH"

ModelFactories = Mapping[str, Callable[[], VolatilityModel]]
"""Model factories by name: each call returns a fresh model."""

MODELS: dict[str, Callable[[], VolatilityModel]] = {
    MODEL_BASELINE: HistoricalVolatility,
    MODEL_EWMA: EWMAVolatility,
    MODEL_GARCH: GARCHVolatility,
}
"""Model factories by name. Every run gets a fresh model, because GARCH keeps state.
Leave out GARCH for a comparison of baseline and EWMA only."""


GARCH_COLUMNS = [
    "series",
    "first_forecast",
    "estimates",
    "not_converged",
    "boundary",
    "boundary_used",
    "persistence_min",
    "persistence_max",
    "days_without_forecast",
]


class ComparisonTables(NamedTuple):
    """Result of ``comparison_tables``; rows follow the order of the series, then the periods.

    Attributes:
        losses: One row per series, period and model: ``series``, ``period``, ``model``,
            ``start``, ``end``, ``days``, ``qlike``, ``mse`` (mean losses) and
            ``qlike_improvement``, ``mse_improvement`` (baseline minus model; positive:
            the model is better, zero for the baseline itself).
        var: One row per series, period, model and level: ``series``, ``period``, ``model``,
            ``level`` and the columns of ``var_evaluation.evaluate``.
        garch: One row per series with a GARCH run: ``series``, ``first_forecast``,
            ``estimates``, ``not_converged``, ``boundary``, ``boundary_used``,
            ``persistence_min``, ``persistence_max`` (over the used estimates) and
            ``days_without_forecast``.
        forecasts: Forecast frames of ``walk_forward`` by series and model, cut to the
            common days of the full period; for plots (#49).
    """

    losses: pd.DataFrame
    var: pd.DataFrame
    garch: pd.DataFrame
    forecasts: dict[str, dict[str, pd.DataFrame]]


def model_forecasts(returns: pd.Series, models: ModelFactories) -> tuple[dict[str, pd.DataFrame], dict[str, VolatilityModel]]:
    """Run every model once over the whole series.

    Returns:
        (forecasts, fitted): the frames of ``walk_forward`` and the model objects after the
        run (GARCH keeps its estimates there), both by model name.
    """
    forecasts, fitted = {}, {}
    for name, make in models.items():
        model = make()
        forecasts[name] = walk_forward(returns, model)
        fitted[name] = model
    return forecasts, fitted


def common_days(forecasts: Mapping[str, pd.DataFrame]) -> pd.DatetimeIndex:
    """Days on which every model has a forecast.

    Raises:
        ValueError: No model, or no day on which all models have a forecast.
    """
    if not forecasts:
        raise ValueError("no model to compare")
    days = reduce(lambda a, b: a.intersection(b), (frame.index for frame in forecasts.values()))
    if days.empty:
        raise ValueError("the models have no common forecast day")
    return days


def comparison_tables(
    returns: Mapping[str, pd.Series],
    *,
    reference: str,
    pair: str,
    models: ModelFactories = MODELS,
) -> ComparisonTables:
    """Loss functions, normal VaR backtest and GARCH figures for all series and models.

    Args:
        returns: Daily log returns by series name; put the reference first (ADR-0010).
        reference: Name of the long reference series.
        pair: Name of the series whose common days restrict the reference (green bond).
        models: Model factories by name; must contain ``MODEL_BASELINE``.

    Returns:
        ``ComparisonTables``; see there.

    Raises:
        KeyError: ``reference`` or ``pair`` not in ``returns``.
        ValueError: No baseline among ``models``; or as in ``walk_forward``,
            ``common_days``, ``losses.compare`` and ``var_evaluation.evaluate``.
    """
    for name in (reference, pair):
        if name not in returns:
            raise KeyError(f"{name!r} is not among the series {list(returns)}")
    if MODEL_BASELINE not in models:
        raise ValueError(f"models must contain the baseline {MODEL_BASELINE!r}, got {list(models)}")

    runs = {name: model_forecasts(series, models) for name, series in returns.items()}
    pair_days = common_days(runs[pair][0])

    loss_rows, var_rows, garch_rows, on_common_days = [], [], [], {}
    for name, (forecasts, fitted) in runs.items():
        days = common_days(forecasts)
        on_common_days[name] = {model: frame[frame.index.isin(days)] for model, frame in forecasts.items()}
        periods = {PERIOD_FULL: days}
        if name == reference:
            periods[PERIOD_PAIR] = days[(days >= pair_days[0]) & (days <= pair_days[-1])]
        for period, period_days in periods.items():
            if period_days.empty:
                raise ValueError(f"{name}: no common forecast day in the period {period}")
            row = {"series": name, "period": period}
            loss_rows += _loss_rows(returns[name], forecasts, period_days, row)
            var_rows += _var_rows(forecasts, period_days, row)
        if isinstance(fitted.get(MODEL_GARCH), GARCHVolatility):
            garch_rows.append({"series": name, **_garch_figures(fitted[MODEL_GARCH], forecasts[MODEL_GARCH])})

    return ComparisonTables(pd.DataFrame(loss_rows), pd.DataFrame(var_rows), pd.DataFrame(garch_rows, columns=GARCH_COLUMNS), on_common_days)


def _loss_rows(returns: pd.Series, forecasts: Mapping[str, pd.DataFrame], days: pd.DatetimeIndex, row: dict) -> list[dict]:
    """Mean QLIKE and MSE of every model against the baseline on ``days``."""
    baseline = forecasts[MODEL_BASELINE].loc[days, "variance"]
    rows = []
    for model, frame in forecasts.items():
        variance = frame.loc[days, "variance"]
        by_qlike = compare(returns, variance, baseline, loss=qlike)
        by_mse = compare(returns, variance, baseline, loss=mse)
        rows.append(
            {
                **row,
                "model": model,
                "start": by_qlike.start,
                "end": by_qlike.end,
                "days": by_qlike.days,
                "qlike": by_qlike.model,
                "mse": by_mse.model,
                "qlike_improvement": by_qlike.improvement,
                "mse_improvement": by_mse.improvement,
            }
        )
    return rows


def _var_rows(forecasts: Mapping[str, pd.DataFrame], days: pd.DatetimeIndex, row: dict) -> list[dict]:
    """Normal VaR and ES backtest of every model and level on ``days``."""
    rows = []
    for model, frame in forecasts.items():
        sigma = frame.loc[days, "sigma"]
        for level in LEVELS:
            forecast = pd.DataFrame(
                {
                    "log_return": frame.loc[days, "log_return"],
                    "var": sigma.map(lambda s, a=level: normal_var(s, a)),
                    "es": sigma.map(lambda s, a=level: normal_es(s, a)),
                }
            )
            rows.append({**row, "model": model, "level": level, **evaluate(forecast, level)})
    return rows


def _garch_figures(model: GARCHVolatility, forecast: pd.DataFrame) -> dict:
    """Counts and persistence span of one GARCH run (G4)."""
    table = model.estimates()
    used = table[table["used"]]
    return {
        "first_forecast": forecast.index[0],
        "estimates": len(table),
        "not_converged": int((~table["converged"]).sum()),
        "boundary": int(table["boundary"].sum()),
        "boundary_used": int((table["boundary"] & table["used"]).sum()),
        "persistence_min": float(used["persistence"].min()),
        "persistence_max": float(used["persistence"].max()),
        "days_without_forecast": model.days_without_forecast,
    }
