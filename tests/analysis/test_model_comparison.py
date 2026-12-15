"""Unit tests for climate_risk_tracker.analysis.model_comparison.

Short synthetic series and small windows keep the tests fast: baseline and EWMA use 5
returns, GARCH starts after 10 returns with a fixed estimator instead of ``arch``. The
expected values are computed with the building blocks the module must use (``walk_forward``,
``losses``, ``risk``, ``evaluate``), on the days the module must choose.
"""

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.backtest import HistoricalVolatility, walk_forward
from climate_risk_tracker.analysis.baseline import PERIOD_FULL
from climate_risk_tracker.analysis.losses import mse, qlike
from climate_risk_tracker.analysis.model_comparison import (
    MODEL_BASELINE,
    MODEL_EWMA,
    MODEL_GARCH,
    MODELS,
    common_days,
    comparison_tables,
    model_forecasts,
)
from climate_risk_tracker.analysis.risk import normal_es, normal_var
from climate_risk_tracker.analysis.var_evaluation import LEVELS, PERIOD_PAIR, evaluate
from climate_risk_tracker.analysis.volatility_models import EWMAVolatility, GarchEstimate, GARCHVolatility

REFERENCE, PAIR, TWIN = "Referenz", "Paar", "Zwilling"


def fixed(converged: bool = True, alpha: float = 0.1, beta: float = 0.8) -> GarchEstimate:
    return GarchEstimate(omega=1e-6, alpha=alpha, beta=beta, last_variance=4e-6, converged=converged)


class Scripted:
    """Gives the estimates in order; the last one repeats."""

    def __init__(self, *estimates: GarchEstimate) -> None:
        self.estimates = list(estimates)
        self.calls = 0

    def __call__(self, history: pd.Series) -> GarchEstimate:
        self.calls += 1
        return self.estimates[min(self.calls, len(self.estimates)) - 1]


def small_models(*garch_estimates: GarchEstimate) -> dict:
    estimates = garch_estimates or (fixed(),)
    return {
        MODEL_BASELINE: lambda: HistoricalVolatility(5),
        MODEL_EWMA: lambda: EWMAVolatility(window=5),
        MODEL_GARCH: lambda: GARCHVolatility(min_history=10, estimator=Scripted(*estimates)),
    }


def without_garch() -> dict:
    models = small_models()
    del models[MODEL_GARCH]
    return models


def returns(n: int, *, end: str = "2024-06-28", seed: int = 1) -> pd.Series:
    values = np.random.RandomState(seed).normal(0.0, 0.004, n)
    return pd.Series(values, index=pd.bdate_range(end=end, periods=n))


@pytest.fixture(scope="module")
def series():
    # Reference 120 days, pair and twin the last 60 of them (same calendar)
    return {REFERENCE: returns(120, seed=1), PAIR: returns(60, seed=2), TWIN: returns(60, seed=3)}


@pytest.fixture(scope="module")
def tables(series):
    return comparison_tables(series, reference=REFERENCE, pair=PAIR, models=small_models())


# --- Defaults -----------------------------------------------------------------------


def test_default_models():
    assert list(MODELS) == [MODEL_BASELINE, MODEL_EWMA, MODEL_GARCH]
    assert MODELS[MODEL_GARCH]() is not MODELS[MODEL_GARCH]()  # a fresh model for every run


# --- Common days --------------------------------------------------------------------


def test_common_days_start_with_the_first_garch_forecast(series):
    forecasts, _ = model_forecasts(series[PAIR], small_models())
    days = common_days(forecasts)
    # Baseline and EWMA from position 5, GARCH from position 10: common days 10 to 59
    assert days.equals(series[PAIR].index[10:])


def test_common_days_without_garch_start_after_the_baseline_window(series):
    forecasts, _ = model_forecasts(series[PAIR], without_garch())
    assert common_days(forecasts).equals(series[PAIR].index[5:])


def test_days_without_garch_forecast_drop_out_for_all_models(series):
    # First estimate fails: GARCH has no forecast until the next estimate on the first trading day of a month
    forecasts, fitted = model_forecasts(series[PAIR], small_models(fixed(converged=False), fixed()))
    days = common_days(forecasts)
    assert days[0] == forecasts[MODEL_GARCH].index[0] > series[PAIR].index[10]
    assert fitted[MODEL_GARCH].days_without_forecast == series[PAIR].index.get_loc(days[0]) - 10


def test_common_days_errors():
    with pytest.raises(ValueError, match="no model"):
        common_days({})
    a = pd.DataFrame({"variance": [1.0]}, index=pd.DatetimeIndex(["2024-01-02"]))
    b = pd.DataFrame({"variance": [1.0]}, index=pd.DatetimeIndex(["2024-01-03"]))
    with pytest.raises(ValueError, match="no common forecast day"):
        common_days({"a": a, "b": b})


# --- Loss functions -------------------------------------------------------------------


def test_loss_rows_per_series_period_and_model(tables):
    rows = tables.losses[["series", "period", "model"]].apply(tuple, axis=1).tolist()
    models = [MODEL_BASELINE, MODEL_EWMA, MODEL_GARCH]
    expected = (
        [(REFERENCE, PERIOD_FULL, m) for m in models]
        + [(REFERENCE, PERIOD_PAIR, m) for m in models]
        + [(PAIR, PERIOD_FULL, m) for m in models]
        + [(TWIN, PERIOD_FULL, m) for m in models]
    )
    assert rows == expected


def test_losses_match_the_loss_functions_on_the_common_days(series, tables):
    r = series[PAIR]
    days = r.index[10:]
    baseline = walk_forward(r, HistoricalVolatility(5)).loc[days, "variance"]
    ewma = walk_forward(r, EWMAVolatility(window=5)).loc[days, "variance"]
    row = tables.losses.set_index(["series", "period", "model"]).loc[(PAIR, PERIOD_FULL, MODEL_EWMA)]
    assert (row["start"], row["end"], row["days"]) == (days[0], days[-1], 50)
    assert row["qlike"] == pytest.approx(qlike(r, ewma).mean())
    assert row["mse"] == pytest.approx(mse(r, ewma).mean())
    # Improvement = baseline loss - model loss (positive: model better)
    assert row["qlike_improvement"] == pytest.approx(qlike(r, baseline).mean() - qlike(r, ewma).mean())
    assert row["mse_improvement"] == pytest.approx(mse(r, baseline).mean() - mse(r, ewma).mean())


def test_baseline_improvement_is_zero(tables):
    baseline = tables.losses[tables.losses["model"] == MODEL_BASELINE]
    assert (baseline["qlike_improvement"] == 0).all() and (baseline["mse_improvement"] == 0).all()


def test_forecasts_on_the_common_days_for_plots(series, tables):
    assert list(tables.forecasts) == [REFERENCE, PAIR, TWIN]
    pair = tables.forecasts[PAIR]
    assert list(pair) == [MODEL_BASELINE, MODEL_EWMA, MODEL_GARCH]
    assert all(frame.index.equals(series[PAIR].index[10:]) for frame in pair.values())
    expected = walk_forward(series[PAIR], EWMAVolatility(window=5)).iloc[5:]  # positions 10 to 59
    pd.testing.assert_frame_equal(pair[MODEL_EWMA], expected)


def test_all_models_of_a_period_share_the_days(tables):
    grouped = tables.losses.groupby(["series", "period"])
    assert (grouped["days"].nunique() == 1).all()
    assert (grouped["start"].nunique() == 1).all() and (grouped["end"].nunique() == 1).all()


# --- Reference on the period of the pair --------------------------------------------


def test_reference_pair_period_uses_the_common_days_of_the_pair(series, tables):
    losses = tables.losses.set_index(["series", "period", "model"])
    reference = losses.loc[(REFERENCE, PERIOD_PAIR, MODEL_GARCH)]
    pair = losses.loc[(PAIR, PERIOD_FULL, MODEL_GARCH)]
    assert (reference["start"], reference["end"], reference["days"]) == (pair["start"], pair["end"], pair["days"])
    # The reference's estimation window lies before that period: its full period starts earlier
    assert losses.loc[(REFERENCE, PERIOD_FULL, MODEL_GARCH), "start"] == series[REFERENCE].index[10]


def test_reference_pair_period_takes_forecasts_from_the_full_run(series, tables):
    # The EWMA loss on the pair period equals the loss of the full reference run cut to those days
    r = series[REFERENCE]
    days = series[PAIR].index[10:]
    ewma = walk_forward(r, EWMAVolatility(window=5)).loc[days, "variance"]
    row = tables.losses.set_index(["series", "period", "model"]).loc[(REFERENCE, PERIOD_PAIR, MODEL_EWMA)]
    assert row["qlike"] == pytest.approx(qlike(r, ewma).mean())


# --- VaR backtest per model -----------------------------------------------------------


def test_var_rows_per_series_period_model_and_level(tables):
    assert len(tables.var) == 4 * 3 * len(LEVELS)  # (reference full, reference pair, pair, twin) x models x levels
    assert set(tables.var["level"]) == set(LEVELS)


def test_var_row_matches_evaluate_on_the_common_days(series, tables):
    r = series[TWIN]
    days = r.index[10:]
    sigma = walk_forward(r, HistoricalVolatility(5)).loc[days, "sigma"]
    level = 0.99
    forecast = pd.DataFrame(
        {
            "log_return": r.loc[days],
            "var": sigma.map(lambda s: normal_var(s, level)),
            "es": sigma.map(lambda s: normal_es(s, level)),
        }
    )
    expected = evaluate(forecast, level)
    row = tables.var.set_index(["series", "period", "model", "level"]).loc[(TWIN, PERIOD_FULL, MODEL_BASELINE, level)]
    for key, value in expected.items():
        if value is None or (isinstance(value, float) and np.isnan(value)):
            assert row[key] is None or pd.isna(row[key]), key
        elif isinstance(value, pd.Timestamp):
            assert row[key] == value, key
        else:
            assert row[key] == pytest.approx(value), key


def test_var_backtest_of_the_baseline_starts_with_garch(tables):
    # Not from day 5 as in the M2 backtest, but on the common days (ADR-0009, amendment of 15.12.2026)
    rows = tables.var[(tables.var["series"] == PAIR) & (tables.var["model"] == MODEL_BASELINE)]
    assert (rows["days"] == 50).all()


# --- GARCH figures ------------------------------------------------------------------


def test_garch_figures(series):
    # Estimates in order: not converged, boundary (alpha + beta = 0.9995), normal (0.9), normal ...
    models = small_models(fixed(converged=False), fixed(alpha=0.05, beta=0.9495), fixed())
    result = comparison_tables({PAIR: series[PAIR]}, reference=PAIR, pair=PAIR, models=models)
    row = result.garch.iloc[0]
    _, fitted = model_forecasts(series[PAIR], small_models(fixed(converged=False), fixed(alpha=0.05, beta=0.9495), fixed()))
    table = fitted[MODEL_GARCH].estimates()
    assert row["series"] == PAIR
    assert row["estimates"] == len(table) >= 3
    assert (row["not_converged"], row["boundary"], row["boundary_used"]) == (1, 1, 1)
    # Span over the used estimates only: 0.9 and 0.9995
    assert (row["persistence_min"], row["persistence_max"]) == pytest.approx((0.9, 0.9995))
    assert row["days_without_forecast"] == fitted[MODEL_GARCH].days_without_forecast > 0
    assert row["first_forecast"] == table.loc[table["used"], "date"].iloc[0]


def test_no_garch_figures_without_garch(series):
    result = comparison_tables(series, reference=REFERENCE, pair=PAIR, models=without_garch())
    assert result.garch.empty
    assert set(result.losses["model"]) == {MODEL_BASELINE, MODEL_EWMA}
    # Common days of baseline and EWMA: from position 5
    pair = result.losses[(result.losses["series"] == PAIR) & (result.losses["model"] == MODEL_EWMA)].iloc[0]
    assert (pair["start"], pair["days"]) == (series[PAIR].index[5], 55)


# --- Errors -------------------------------------------------------------------------


def test_unknown_reference_or_pair(series):
    with pytest.raises(KeyError, match="'Fehlt'"):
        comparison_tables(series, reference="Fehlt", pair=PAIR, models=small_models())
    with pytest.raises(KeyError, match="'Fehlt'"):
        comparison_tables(series, reference=REFERENCE, pair="Fehlt", models=small_models())


def test_models_without_baseline(series):
    models = small_models()
    del models[MODEL_BASELINE]
    with pytest.raises(ValueError, match="baseline"):
        comparison_tables(series, reference=REFERENCE, pair=PAIR, models=models)


def test_reference_ending_before_the_pair():
    # Reference ends before the pair's common days start: no day in the pair period
    early = returns(40, end="2023-06-30", seed=4)
    late = returns(40, end="2024-06-28", seed=5)
    with pytest.raises(ValueError, match="no common forecast day in the period pair"):
        comparison_tables({REFERENCE: early, PAIR: late}, reference=REFERENCE, pair=PAIR, models=small_models())
