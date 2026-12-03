"""The ECB and Bundesbank series the project uses, in one place (issues #41, #99)."""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import pandas as pd

from climate_risk_tracker.data.bbk_client import fetch as bbk_fetch
from climate_risk_tracker.data.ecb_client import DEFAULT_TIMEOUT, fetch

NORMAL_STATUS = "A"


@dataclass(frozen=True)
class EcbSeries:
    name: str
    dataflow: str
    key: str
    start: str
    description: str
    unit: str


# The start covers the first month end of the green Federal bond 2030 (September 2020), so
# the regression has a yield change from October 2020 on (issue #101, ADR-0010 E3).
YIELD_5Y_AAA = EcbSeries(
    name="zins_5y_aaa",
    dataflow="YC",
    key="B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y",
    start="2020-09-01",
    description="Zinsstrukturkurve, Spot-Rate 5 Jahre, AAA-Staatsanleihen Euroraum (Svensson); Zinsfaktor der Regression",
    unit="Prozent p. a.",
)

# Context series (ADR-0005, issue #51); only described, not used as regression factors.
CSEC_GREEN_S11 = EcbSeries(
    name="csec_gruen_s11",
    dataflow="CSEC",
    key="M.N.U2.W0.S11.S1.N.L.LE.F3.T._Z.EUR._T.F.V.N.G_XX",
    start="2020-12",
    description="Bestand grüner Schuldverschreibungen nichtfinanzieller Unternehmen (S11), Euroraum; Kontextgröße",
    unit="Millionen EUR",
)
SHSS_GREEN_S124 = EcbSeries(
    name="shss_gruen_s124",
    dataflow="SHSS",
    key="Q.N.U2.W0.S124.S1.N.A.LE.F3.T._Z.XDC._T.F.V.N.G_XX",
    start="2021-Q1",
    description="Von Investmentfonds im Euroraum (S124) gehaltene grüne Schuldtitel, Emittenten weltweit; Kontextgröße",
    unit="Millionen EUR",
)

# Every ECB series of the project, e.g. for snapshots (issue #43). Bundesbank series are not
# part of it: snapshots for them are an open point of ADR-0010.
ALL_SERIES = (YIELD_5Y_AAA, CSEC_GREEN_S11, SHSS_GREEN_S124)


@dataclass(frozen=True)
class BbkSeries:
    name: str
    flow: str
    key: str
    start: str
    description: str
    unit: str
    source: str = "Quelle: Deutsche Bundesbank"


# Interest-rate reference with a long history (ADR-0010, E2): spot rate of the Bundesbank term
# structure for listed Federal securities, 5 years, daily. The first value is on 07.08.1997.
# The rate is annually compounded (ADR-0010, amendment of issue #99).
BUND_SPOT_5Y = BbkSeries(
    name="bund_spot_5y",
    flow="BBSIS",
    key="D.I.ZST.ZI.EUR.S1311.B.A604.R05XX.R.A.A._Z._Z.A",
    start="1997-08-07",
    description="Zinsstruktur börsennotierter Bundeswertpapiere (Svensson), Spot-Rate 5 Jahre; Zinsreferenz",
    unit="Prozent p. a., jährliche Verzinsung",
)


class ProvisionalValueWarning(UserWarning):
    """Some loaded observations are not marked as normal values and may still change."""


def load_series(series: EcbSeries, *, timeout: float = DEFAULT_TIMEOUT) -> pd.DataFrame:
    df = fetch(series.dataflow, series.key, series.start, timeout=timeout, with_status=True)
    status = df["status"]
    if status.isna().all():
        warnings.warn(
            f"{series.name}: response has no observation status, provisional values cannot be detected",
            ProvisionalValueWarning,
            stacklevel=2,
        )
    else:
        flagged = df[status.notna() & (status != NORMAL_STATUS)]
        if not flagged.empty:
            counts = ", ".join(f"{code}: {n}" for code, n in flagged["status"].value_counts().sort_index().items())
            dates = flagged["date"].dt.date
            warnings.warn(
                f"{series.name}: {len(flagged)} observations not final ({counts}), "
                f"from {dates.iloc[0]} to {dates.iloc[-1]}; values are kept (see issue #38)",
                ProvisionalValueWarning,
                stacklevel=2,
            )
    return df[["date", "value"]]


def load_yield_5y_aaa(*, timeout: float = DEFAULT_TIMEOUT) -> pd.DataFrame:
    """Load the 5-year AAA spot rate, the interest-rate factor (issue #41)."""
    return load_series(YIELD_5Y_AAA, timeout=timeout)


def load_bund_spot_5y(*, timeout: float = DEFAULT_TIMEOUT) -> pd.DataFrame:
    """Load the 5-year spot rate of the Bundesbank term structure (issue #99).

    Daily values on trading days from ``BUND_SPOT_5Y.start``, columns ``date`` and ``value``
    (percent). The Bundesbank marks only days without a value (status ``K``, dropped by the
    client); there are no provisional values to report, unlike the ECB series.
    """
    return bbk_fetch(BUND_SPOT_5Y.flow, BUND_SPOT_5Y.key, BUND_SPOT_5Y.start, timeout=timeout)
