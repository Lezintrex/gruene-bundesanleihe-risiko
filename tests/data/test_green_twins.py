"""Unit tests for climate_risk_tracker.data.green_twins.

The committed list ``quellen/gruene_zwillinge.toml`` is checked against the table in ADR-0010
(amendment of 2026-12-03, R2) and the twins found in the monthly files (check of 2026-12-15).
All other lists are written to pytest's tmp_path.
"""

from datetime import date
from pathlib import Path

import pytest

from climate_risk_tracker.data.bundesbank_kurse import TWIN_PAIR
from climate_risk_tracker.data.green_twins import PAIR_LIST, GreenPair, PairListError, load_pairs

REPO = Path(__file__).resolve().parents[2]

# Name -> (green, twin, coupon, maturity): ADR-0010, R2, and the check of 2026-12-15 (issue #104).
EXPECTED = {
    "Bobl/g 2025": ("DE0001030716", "DE0001141828", 0.0, date(2025, 10, 10)),
    "Bobl/g 2027": ("DE0001030740", "DE0001141869", 1.3, date(2027, 10, 15)),
    "Bobl/g 2029": ("DE000BU35025", "DE000BU25026", 2.1, date(2029, 4, 12)),
    "Bund/g 2030": ("DE0001030708", "DE0001102507", 0.0, date(2030, 8, 15)),
    "Bund/g 2031": ("DE0001030732", "DE0001102564", 0.0, date(2031, 8, 15)),
    "Bund/g 2033": ("DE000BU3Z005", "DE000BU2Z007", 2.3, date(2033, 2, 15)),
    "Bund/g 2035": ("DE000BU3Z047", "DE000BU2Z049", 2.5, date(2035, 2, 15)),
    "Bund/g 2041": ("DE000BU3F007", "DE000BU2F009", 2.6, date(2041, 5, 15)),
    "Bund/g 2050": ("DE0001030724", "DE0001102481", 0.0, date(2050, 8, 15)),
    "Bund/g 2053": ("DE0001030757", "DE0001102614", 1.8, date(2053, 8, 15)),
}


def entry(
    name: str = "Bund/g 2030",
    green: str = "DE0001030708",
    twin: str = "DE0001102507",
    coupon: str = "0.00",
    maturity: str = "2030-08-15",
) -> str:
    """One table [[paar]] in the format of the committed list."""
    return f'[[paar]]\nname = "{name}"\ngruen = "{green}"\nzwilling = "{twin}"\nkupon = {coupon}\nfaelligkeit = {maturity}\n'


def write_list(path: Path, *entries: str) -> Path:
    path.write_text("\n".join(entries), encoding="utf-8")
    return path


# --- the committed list ------------------------------------------------------------


def test_committed_list_holds_the_ten_pairs_of_adr_0010():
    pairs = load_pairs(REPO / PAIR_LIST)

    assert {pair.name: (pair.green, pair.twin, pair.coupon, pair.maturity) for pair in pairs} == EXPECTED


def test_committed_list_contains_the_pair_of_the_risk_series():
    pairs = {pair.name: pair for pair in load_pairs(REPO / PAIR_LIST)}

    assert pairs["Bund/g 2030"].isins == TWIN_PAIR


def test_committed_list_includes_the_matured_bobl_2025():
    pairs = load_pairs(REPO / PAIR_LIST)

    assert pairs[0].name == "Bobl/g 2025"
    assert pairs[0].maturity < date(2026, 11, 30)


# --- reading -------------------------------------------------------------------------


def test_returns_pairs_sorted_by_maturity(tmp_path):
    path = write_list(
        tmp_path / "liste.toml",
        entry("Bund/g 2050", "DE0001030724", "DE0001102481", "0.00", "2050-08-15"),
        entry("Bobl/g 2027", "DE0001030740", "DE0001141869", "1.30", "2027-10-15"),
    )

    pairs = load_pairs(path)

    assert [pair.name for pair in pairs] == ["Bobl/g 2027", "Bund/g 2050"]
    assert pairs[0] == GreenPair("Bobl/g 2027", "DE0001030740", "DE0001141869", 1.3, date(2027, 10, 15))


def test_isins_are_green_then_twin(tmp_path):
    pair = load_pairs(write_list(tmp_path / "liste.toml", entry()))[0]

    assert pair.isins == ("DE0001030708", "DE0001102507")


def test_integer_coupon_is_read_as_float(tmp_path):
    pair = load_pairs(write_list(tmp_path / "liste.toml", entry(coupon="0")))[0]

    assert pair.coupon == 0.0
    assert isinstance(pair.coupon, float)


# --- errors -----------------------------------------------------------------------------


def test_rejects_invalid_toml(tmp_path):
    path = tmp_path / "liste.toml"
    path.write_text("[[paar]\nname = ", encoding="utf-8")

    with pytest.raises(PairListError, match="not valid TOML"):
        load_pairs(path)


def test_rejects_list_without_entries(tmp_path):
    path = write_list(tmp_path / "liste.toml", "# leer\n")

    with pytest.raises(PairListError, match=r"no entries \[\[paar\]\]"):
        load_pairs(path)


@pytest.mark.parametrize(
    "text",
    [
        '[[paar]]\nname = "Bund/g 2030"\ngruen = "DE0001030708"\nzwilling = "DE0001102507"\nkupon = 0.0\n',
        entry() + 'quelle = "Finanzagentur"\n',
    ],
    ids=["missing key", "unknown key"],
)
def test_rejects_missing_or_unknown_keys(tmp_path, text):
    with pytest.raises(PairListError, match="exactly the keys"):
        load_pairs(write_list(tmp_path / "liste.toml", text))


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"name": " "}, "not a non-empty text"),
        ({"green": "DE00010307"}, "gruen 'DE00010307' is not a German ISIN"),
        ({"twin": "XS0001102507"}, "zwilling 'XS0001102507' is not a German ISIN"),
        ({"twin": "DE0001030708"}, "same ISIN"),
        ({"coupon": "-0.5"}, "not a number between 0 and 20"),
        ({"coupon": "130"}, "not a number between 0 and 20"),
        ({"coupon": "true"}, "not a number between 0 and 20"),
        ({"coupon": '"1,3"'}, "not a number between 0 and 20"),
        ({"maturity": '"15.08.2030"'}, "not a date"),
        ({"maturity": "2030-08-15T00:00:00"}, "not a date"),
    ],
    ids=[
        "empty name",
        "short ISIN",
        "foreign ISIN",
        "same ISIN",
        "negative coupon",
        "coupon in basis points",
        "bool coupon",
        "text coupon",
        "text maturity",
        "datetime maturity",
    ],
)
def test_rejects_invalid_values(tmp_path, kwargs, message):
    with pytest.raises(PairListError, match=message):
        load_pairs(write_list(tmp_path / "liste.toml", entry(**kwargs)))


def test_rejects_isin_in_two_pairs(tmp_path):
    path = write_list(
        tmp_path / "liste.toml",
        entry(),
        entry("Bund/g 2031", "DE0001030732", "DE0001102507", "0.00", "2031-08-15"),
    )

    with pytest.raises(PairListError, match=r"ISIN occurs more than once: \['DE0001102507'\]"):
        load_pairs(path)


def test_rejects_name_twice(tmp_path):
    path = write_list(
        tmp_path / "liste.toml",
        entry(),
        entry("Bund/g 2030", "DE0001030732", "DE0001102564", "0.00", "2031-08-15"),
    )

    with pytest.raises(PairListError, match=r"name occurs more than once: \['Bund/g 2030'\]"):
        load_pairs(path)
