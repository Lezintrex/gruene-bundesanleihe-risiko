"""Volatility models beyond the baseline for the walk-forward frame (issues #47, #48).

Every model follows the interface of ``backtest.VolatilityModel``: ``min_history`` and
``forecast_variance(history, date)``, where ``history`` holds the returns up to t-1. The
baseline ``HistoricalVolatility`` stays in ``backtest.py`` next to the frame. EWMA needs
nothing but the history; GARCH keeps its parameters between days and therefore needs a
fresh model for every run of the frame.

Mean assumption: the models here use a mean of zero, as the normal VaR (ADR-0009,
amendment of 03.12.2026, G3) and the variance proxy r_t^2 (E4). The baseline subtracts the
window mean (ddof=1, E6). In a model comparison the two therefore differ in the weighting
and in the mean assumption; #49 names this.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from arch import arch_model

from climate_risk_tracker.analysis.backtest import ESTIMATION_WINDOW

EWMA_DECAY = 0.94
"""Decay factor lambda of the EWMA model (RiskMetrics, 1996, for daily data).

Set here only. The value is a standard calibrated on equity and FX returns, not on German
government bonds; it is not estimated from the data (#47). The weight of a return halves
after about 11 trading days (ln 0.5 / ln 0.94 = 11.2).
"""


@dataclass(frozen=True)
class EWMAVolatility:
    """Exponentially weighted variance of the last ``window`` returns before t.

    The forecast for day t is

        h_t = sum_{i=1..n} w_i * r_{t-i}^2,   w_i = (1 - lambda) * lambda^(i-1) / (1 - lambda^n)

    with n = ``window`` and i = 1 for the return of the day before. The weights fall
    geometrically into the past and are normalised to sum to 1, so a constant variance is
    forecast without bias. The mean is zero (see the module docstring).

    The window follows ADR-0009 (E7): the same 250 returns as the baseline, so the first
    forecast is for the 251st return and both models have the same forecast days. With
    lambda = 0.94 the returns before the window would carry a weight of 0.94^250 = 2e-7;
    the cut changes the forecast only negligibly. Unlike the recursion
    h_t = lambda * h_{t-1} + (1 - lambda) * r_{t-1}^2, the window needs no start value and
    no state between days: each forecast is computed from the history alone.

    Relation to GARCH(1,1) (#48): h_t = omega + alpha * r_{t-1}^2 + beta * h_{t-1}. The EWMA
    recursion is the special case omega = 0, alpha = 1 - lambda, beta = lambda, so
    alpha + beta = 1: shocks never fade towards a long-run variance. GARCH estimates the
    three parameters instead of fixing them.

    Attributes:
        decay: Decay factor lambda, 0 < lambda < 1.
        window: Number of returns in the window, at least 1.
    """

    decay: float = EWMA_DECAY
    window: int = ESTIMATION_WINDOW

    def __post_init__(self) -> None:
        if not 0 < self.decay < 1:
            raise ValueError(f"decay must be between 0 and 1, got {self.decay}")
        if self.window < 1:
            raise ValueError(f"window must be at least 1, got {self.window}")

    @property
    def min_history(self) -> int:
        return self.window

    def weights(self) -> np.ndarray:
        """Weights w_1 (day before) to w_n (oldest return in the window); they sum to 1."""
        powers = self.decay ** np.arange(self.window)
        return (1 - self.decay) * powers / (1 - self.decay**self.window)

    def forecast_variance(self, history: pd.Series, date: pd.Timestamp) -> float:
        """Weighted mean of the squared last ``window`` returns in ``history``; ``date`` is not used."""
        recent = history.to_numpy()[-self.window :][::-1]
        return float(self.weights() @ recent**2)


GARCH_MIN_HISTORY = 500
"""Returns before the first GARCH estimate; the first forecast is for the 501st (G1)."""

GARCH_SCALE = 100.0
"""Returns are passed to ``arch`` in percent (G7); variances scale with its square."""

GARCH_ALPHA_FLOOR = 0.001
"""Boundary solution if alpha is below this value: practically constant variance (G4)."""

GARCH_PERSISTENCE_CAP = 0.999
"""Boundary solution if alpha + beta is above this value: practically no mean reversion (G4)."""


@dataclass(frozen=True)
class GarchEstimate:
    """Result of one GARCH(1,1) estimate on the returns up to t-1.

    Attributes:
        omega: Constant omega on the return scale (squared log return per day).
        alpha: Weight of yesterday's squared return.
        beta: Weight of yesterday's variance.
        last_variance: Conditional variance of the last day in the estimation window,
            on the return scale; start value of the daily update (G2).
        converged: True if the optimiser reports success (``convergence_flag == 0``).
    """

    omega: float
    alpha: float
    beta: float
    last_variance: float
    converged: bool

    @property
    def persistence(self) -> float:
        """alpha + beta: how slowly a shock fades towards the long-run variance."""
        return self.alpha + self.beta

    @property
    def boundary(self) -> bool:
        """True for a boundary solution (G4): alpha < 0.001 or alpha + beta > 0.999."""
        return self.alpha < GARCH_ALPHA_FLOOR or self.persistence > GARCH_PERSISTENCE_CAP


def estimate_garch(returns: pd.Series) -> GarchEstimate:
    """Estimate GARCH(1,1) with mean zero and normal innovations by maximum likelihood.

    Uses ``arch`` (G6) on the returns times 100 with ``rescale=False`` (G7), so the scale is
    fixed and visible here. The results are converted back at once: omega and the last
    conditional variance are divided by 100^2 = 10^4; alpha and beta do not depend on the
    scale. A failed optimisation is returned with ``converged=False`` and not raised; the
    model decides what happens (G4). ``arch``'s own warning about it is switched off,
    because the model counts and reports the case.

    Args:
        returns: Daily log returns up to t-1, the whole estimation window.

    Returns:
        The estimate on the return scale.
    """
    model = arch_model(returns.to_numpy() * GARCH_SCALE, mean="Zero", vol="GARCH", p=1, q=1, dist="normal", rescale=False)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = model.fit(disp="off", show_warning=False)
    scale2 = GARCH_SCALE**2
    return GarchEstimate(
        omega=float(fit.params["omega"]) / scale2,
        alpha=float(fit.params["alpha[1]"]),
        beta=float(fit.params["beta[1]"]),
        last_variance=float(fit.conditional_volatility[-1]) ** 2 / scale2,
        converged=fit.convergence_flag == 0,
    )


@dataclass
class GARCHVolatility:
    """GARCH(1,1) with an expanding window and monthly re-estimation (ADR-0009, amendment of 03.12.2026).

    The forecast for day t is

        h_t = omega + alpha * r_{t-1}^2 + beta * h_{t-1}

    with mean zero (G3). The parameters are estimated on all returns up to t-1 (G1):
    first on the day after the first ``min_history`` returns, then on the first trading day
    of every calendar month, i.e. on every day t whose previous trading day lies in another
    month (G2). Only ``date`` (a calendar date) and the returns up to t-1 decide this.
    Between two estimates the parameters stay fixed and h_t is updated daily from the
    previous forecast. On an estimation day h_{t-1} is the conditional variance of the last
    day in the estimation window.

    Problem estimates (G4):
    - not converged: not used; the last converged parameters go on. Before the first
      converged estimate the model gives no forecast (``None``), the frame leaves these days
      out and ``days_without_forecast`` counts them.
    - boundary solution: used, counted, not replaced.

    The model keeps state between days, so the frame must call it day by day from the
    first forecast on; a second run needs a fresh model. ``estimates()`` lists every
    estimate of the run.

    Attributes:
        min_history: Returns before the first estimate, at least 2 (default 500, G1).
        estimator: Function that estimates the parameters; replaceable in tests.
        days_without_forecast: Days on which no converged estimate existed yet.
    """

    min_history: int = GARCH_MIN_HISTORY
    estimator: Callable[[pd.Series], GarchEstimate] = estimate_garch
    days_without_forecast: int = field(default=0, init=False)
    _log: list[dict] = field(default_factory=list, init=False, repr=False)
    _params: GarchEstimate | None = field(default=None, init=False, repr=False)
    _variance: float | None = field(default=None, init=False, repr=False)
    _last_date: pd.Timestamp | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.min_history < 2:
            raise ValueError(f"min_history must be at least 2, got {self.min_history}")

    def forecast_variance(self, history: pd.Series, date: pd.Timestamp) -> float | None:
        """Variance forecast h_t for ``date`` on the return scale, or None before the first converged estimate."""
        self._check_order(history)
        self._last_date = date
        previous_day = history.index[-1]
        if len(history) == self.min_history or (date.year, date.month) != (previous_day.year, previous_day.month):
            self._estimate(history, date)
        elif self._params is not None:
            r = history.iloc[-1]
            self._variance = self._params.omega + self._params.alpha * r**2 + self._params.beta * self._variance
        if self._params is None:
            self.days_without_forecast += 1
            return None
        return self._variance

    def estimates(self) -> pd.DataFrame:
        """One row per estimate: date, returns used, omega (percent^2), alpha, beta, alpha + beta, flags.

        omega is shown in percent^2 (return scale times 10^4) as in ADR-0009 (G7), so it
        can be read next to ``arch`` output; ``used`` is False for a non-converged estimate.
        """
        columns = ["date", "returns", "omega_pct2", "alpha", "beta", "persistence", "converged", "boundary", "used"]
        return pd.DataFrame(self._log, columns=columns)

    def _estimate(self, history: pd.Series, date: pd.Timestamp) -> None:
        """Estimate on ``history``; on success set the parameters and h_t (G2, G4)."""
        estimate = self.estimator(history)
        self._log.append(
            {
                "date": date,
                "returns": len(history),
                "omega_pct2": estimate.omega * GARCH_SCALE**2,
                "alpha": estimate.alpha,
                "beta": estimate.beta,
                "persistence": estimate.persistence,
                "converged": estimate.converged,
                "boundary": estimate.boundary,
                "used": estimate.converged,
            }
        )
        r = history.iloc[-1]
        if estimate.converged:
            self._params = estimate
            self._variance = estimate.omega + estimate.alpha * r**2 + estimate.beta * estimate.last_variance
        elif self._params is not None:
            self._variance = self._params.omega + self._params.alpha * r**2 + self._params.beta * self._variance

    def _check_order(self, history: pd.Series) -> None:
        """Raise unless the frame calls the model day by day from the first forecast on."""
        if self._last_date is None:
            if len(history) != self.min_history:
                raise ValueError(f"GARCH: first call must have {self.min_history} returns, got {len(history)}")
        elif len(history) == self.min_history:
            raise ValueError("GARCH keeps state between days; use a fresh model for every run")
        elif history.index[-1] != self._last_date:
            raise ValueError(f"GARCH: expected the history to end on {self._last_date.date()}, got {history.index[-1].date()}")
