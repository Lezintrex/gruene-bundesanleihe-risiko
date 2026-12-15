"""Regression test for the published VaR and ES backtest (issue #135, first commit).

``backtest_tables`` runs on fixed synthetic returns and is compared with reference values
in ``referenz/backtest_tables.json``. The reference was written on main 87fd712, before the
model comparison (#135) was added. The test protects the published M2 results
(``docs/ergebnisse/backtest/``): if it fails, a change would alter them.

The returns come from ``np.random.RandomState``, whose random stream NumPy keeps fixed
across versions; ``default_rng`` makes no such promise. Floats are compared with a relative
tolerance of 1e-9, so that differences in the last digits between NumPy or pandas versions
do not count.

Regenerate the reference only on purpose, after a decision in an ADR:

    REGENERATE_REFERENCE=1 pytest tests/analysis/test_var_evaluation_regression.py
"""

import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from climate_risk_tracker.analysis.var_evaluation import backtest_tables

REFERENCE = Path(__file__).parent / "referenz" / "backtest_tables.json"
REFERENCE_SERIES = "Referenz"
PAIR_SERIES = "Paar"


def synthetic_returns() -> dict[str, pd.Series]:
    """Two series ending on the same day; volatility rises in the second half (clusters).

    Reference: 900 business days, pair: the last 600 of them, so the reference also has a
    pair period with its estimation window before it.
    """
    days = pd.bdate_range(end="2024-11-29", periods=900)
    rng = np.random.RandomState(20261215)
    reference = np.concatenate([rng.normal(0.0, 0.003, 450), rng.normal(0.0, 0.006, 450)])
    pair = np.concatenate([rng.normal(0.0, 0.002, 300), rng.normal(0.0, 0.005, 300)])
    return {
        REFERENCE_SERIES: pd.Series(reference, index=days),
        PAIR_SERIES: pd.Series(pair, index=days[-600:]),
    }


def to_records(frame: pd.DataFrame) -> list[dict]:
    """Rows as JSON-ready dicts: dates as ISO strings, missing values as None."""
    records = []
    for row in frame.to_dict(orient="records"):
        record = {}
        for key, value in row.items():
            if isinstance(value, pd.Timestamp):
                value = value.date().isoformat()
            elif isinstance(value, (np.integer, np.floating, np.bool_)):
                value = value.item()
            if isinstance(value, float) and math.isnan(value):
                value = None
            record[key] = value
        records.append(record)
    return records


def current() -> dict[str, list[dict]]:
    table, lights = backtest_tables(synthetic_returns(), reference=REFERENCE_SERIES, pair=PAIR_SERIES)
    return {"table": to_records(table), "traffic_lights": to_records(lights)}


def assert_same(actual, expected, where: str) -> None:
    if isinstance(expected, float) and isinstance(actual, (int, float)) and not isinstance(actual, bool):
        assert math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-15), f"{where}: {actual!r} != {expected!r}"
    else:
        assert actual == expected, f"{where}: {actual!r} != {expected!r}"


@pytest.mark.skipif(os.environ.get("REGENERATE_REFERENCE") != "1", reason="only when regenerating on purpose")
def test_write_reference():
    REFERENCE.parent.mkdir(exist_ok=True)
    REFERENCE.write_text(json.dumps(current(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


@pytest.mark.skipif(os.environ.get("REGENERATE_REFERENCE") == "1", reason="reference is being regenerated")
def test_backtest_tables_match_the_reference():
    expected = json.loads(REFERENCE.read_text(encoding="utf-8"))
    actual = current()
    for part in ("table", "traffic_lights"):
        assert len(actual[part]) == len(expected[part]), f"{part}: number of rows changed"
        for i, (row, ref) in enumerate(zip(actual[part], expected[part], strict=True)):
            assert row.keys() == ref.keys(), f"{part}, row {i}: columns changed"
            for key in ref:
                assert_same(row[key], ref[key], f"{part}, row {i} ({ref.get('series')}), {key}")


def test_reference_covers_every_part_of_the_report():
    # Guard against a reference that would pass trivially: both series, both periods of the
    # reference, both methods, both levels, exceedances in every row and both traffic lights.
    expected = json.loads(REFERENCE.read_text(encoding="utf-8"))
    table = pd.DataFrame(expected["table"])
    assert set(table["series"]) == {REFERENCE_SERIES, PAIR_SERIES}
    assert len(table) == 12  # reference: 2 periods x 2 methods x 2 levels; pair: 1 x 2 x 2
    assert (table["observed"] > 0).all()
    assert len(expected["traffic_lights"]) == 4
