"""Unit tests for climate_risk_tracker.reporting.formatting (issue #143).

The cases come from the tests of the report modules where these functions lived before
(backtest, baseline, green premium, interest sensitivity) and keep their expected values.
"""

import math
from datetime import date

import pandas as pd
import pytest

from climate_risk_tracker.reporting.formatting import (
    MISSING,
    format_date,
    format_level,
    format_month,
    format_number,
    format_percent,
    format_signed,
    format_tick,
    format_whole,
)


def test_format_number_is_german():
    assert format_number(4.1308, 2) == "4,13"
    assert format_number(-0.07, 4) == "-0,0700"


def test_format_number_never_shows_minus_zero():
    assert format_number(-0.00001, 4) == "0,0000"
    assert format_number(-0.004, 2) == "0,00"
    assert format_number(-0.005001, 2) == "-0,01"


def test_format_number_shows_nan_as_dash():
    assert format_number(float("nan"), 2) == MISSING == "–"
    assert format_number(math.nan, 0) == "–"


def test_format_whole_uses_dots_for_thousands():
    assert format_whole(7191) == "7.191"
    assert format_whole(250) == "250"
    assert format_whole(1234567) == "1.234.567"


@pytest.mark.parametrize(
    ("fraction", "text"),
    [(0.0612, "6,12 %"), (-0.2, "-20,00 %"), (0.0, "0,00 %"), (1.23456, "123,46 %"), (-0.00001, "0,00 %")],
)
def test_format_percent_is_german(fraction, text):
    assert format_percent(fraction) == text


@pytest.mark.parametrize(("value", "text"), [(0.5, "+0,50"), (-2.144, "-2,14"), (0.0, "0,00"), (-0.0, "0,00")])
def test_format_signed_shows_the_sign_and_none_for_zero(value, text):
    assert format_signed(value, 2) == text


def test_format_level_is_whole_percent():
    assert format_level(0.95) == "95 %"
    assert format_level(0.99) == "99 %"


def test_format_date_and_month_are_german():
    assert format_date(pd.Timestamp("2026-11-30")) == "30.11.2026"
    assert format_date(date(2020, 9, 7)) == "07.09.2020"
    assert format_month(pd.Timestamp("2020-10-31")) == "Oktober 2020"
    assert format_month(date(2024, 3, 1)) == "März 2024"


@pytest.mark.parametrize(("value", "label"), [(-2.0, "-2"), (-0.5, "-0,5"), (-1e-12, "0"), (2.5, "2,5"), (0.0, "0")])
def test_format_tick_with_one_decimal_drops_needless_decimals_and_minus_zero(value, label):
    assert format_tick(value, 1) == label


@pytest.mark.parametrize(("value", "label"), [(0.4, "0,4"), (-0.25, "-0,25"), (3.0, "3"), (0.7, "0,7"), (0.004, "0")])
def test_format_tick_with_two_decimals(value, label):
    assert format_tick(value, 2) == label
