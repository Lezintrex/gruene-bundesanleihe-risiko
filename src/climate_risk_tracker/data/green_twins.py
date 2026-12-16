"""Assignment of the green Federal securities to their conventional twins (issue #104; ADR-0010, R2).

The list ``quellen/gruene_zwillinge.toml`` holds one table ``[[paar]]`` per pair with the
name, the ISIN of the green security and of its twin, the coupon in percent and the maturity.
The green securities come from the list of the Finanzagentur. The Finanzagentur does not
name the twins; they were determined once in the Bundesbank monthly files by equal coupon and
equal maturity (check of 2026-12-15). Coupon and maturity in the list are checked against the
monthly files whenever the prices are read (``analysis.green_premium.check_pairs``).
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

PAIR_LIST = Path("quellen/gruene_zwillinge.toml")

_KEYS = {"name", "gruen", "zwilling", "kupon", "faelligkeit"}
_ISIN = re.compile(r"DE[0-9A-Z]{10}")
_MAX_COUPON = 20.0  # percent; guards against a coupon written as a fraction or in basis points


class PairListError(ValueError):
    """The pair list is malformed: no entries, missing or unknown keys, an ISIN that is not a
    German ISIN, the same ISIN for green security and twin, an ISIN or name that occurs twice,
    a coupon that is not a number between 0 and 20 percent, or a maturity that is not a date."""


@dataclass(frozen=True)
class GreenPair:
    """A green Federal security and its conventional twin.

    Attributes:
        name: Name of the green security, e.g. ``"Bund/g 2030"``.
        green: ISIN of the green security.
        twin: ISIN of the conventional twin.
        coupon: Coupon of both securities in percent, e.g. ``1.3``.
        maturity: Maturity of both securities.
    """

    name: str
    green: str
    twin: str
    coupon: float
    maturity: date

    @property
    def isins(self) -> tuple[str, str]:
        """ISINs of green security and twin, in this order."""
        return (self.green, self.twin)


def load_pairs(path: str | Path = PAIR_LIST) -> list[GreenPair]:
    """Read and check the pair list.

    Args:
        path: Path to the TOML file with a list ``[[paar]]`` of tables with the keys
            ``name``, ``gruen``, ``zwilling``, ``kupon`` and ``faelligkeit``.

    Returns:
        Pairs in ascending order of maturity.

    Raises:
        PairListError: If the list is malformed.
    """
    path = Path(path)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise PairListError(f"{path.name} is not valid TOML: {exc}") from exc

    entries = data.get("paar")
    if not isinstance(entries, list) or not entries:
        raise PairListError(f"{path.name} has no entries [[paar]]")

    pairs = [_pair(item, position) for position, item in enumerate(entries, start=1)]
    _unique([pair.name for pair in pairs], "name", path)
    _unique([isin for pair in pairs for isin in pair.isins], "ISIN", path)
    return sorted(pairs, key=lambda pair: (pair.maturity, pair.name))


def _pair(item: object, position: int) -> GreenPair:
    if not isinstance(item, dict) or set(item) != _KEYS:
        raise PairListError(f"Entry {position} must have exactly the keys {', '.join(sorted(_KEYS))}, found {item!r}")
    name, green, twin, coupon, maturity = (item[key] for key in ("name", "gruen", "zwilling", "kupon", "faelligkeit"))
    if not isinstance(name, str) or not name.strip():
        raise PairListError(f"Entry {position}: name {name!r} is not a non-empty text")
    for label, isin in (("gruen", green), ("zwilling", twin)):
        if not isinstance(isin, str) or not _ISIN.fullmatch(isin):
            raise PairListError(f"Entry {position} ({name}): {label} {isin!r} is not a German ISIN")
    if green == twin:
        raise PairListError(f"Entry {position} ({name}): green security and twin have the same ISIN {green}")
    if isinstance(coupon, bool) or not isinstance(coupon, int | float) or not 0 <= coupon <= _MAX_COUPON:
        raise PairListError(f"Entry {position} ({name}): coupon {coupon!r} is not a number between 0 and {_MAX_COUPON:g} percent")
    if not isinstance(maturity, date) or isinstance(maturity, datetime):
        raise PairListError(f"Entry {position} ({name}): maturity {maturity!r} is not a date YYYY-MM-DD")
    return GreenPair(name=name, green=green, twin=twin, coupon=float(coupon), maturity=maturity)


def _unique(values: list[str], label: str, path: Path) -> None:
    twice = sorted({value for value in values if values.count(value) > 1})
    if twice:
        raise PairListError(f"{path.name}: {label} occurs more than once: {twice}")
