"""Volatility models beyond the baseline for the walk-forward frame (issues #47, #48).

Every model follows the interface of ``backtest.VolatilityModel``: ``min_history`` and
``forecast_variance(history, date)``, where ``history`` holds the returns up to t-1. The
baseline ``HistoricalVolatility`` stays in ``backtest.py`` next to the frame.

Mean assumption: the models here use a mean of zero, as the normal VaR (ADR-0009,
amendment of 03.12.2026, G3) and the variance proxy r_t^2 (E4). The baseline subtracts the
window mean (ddof=1, E6). In a model comparison the two therefore differ in the weighting
and in the mean assumption; #49 names this.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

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
