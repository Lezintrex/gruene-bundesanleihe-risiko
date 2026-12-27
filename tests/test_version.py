import tomllib
from pathlib import Path

import climate_risk_tracker

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_version():
    assert isinstance(climate_risk_tracker.__version__, str)


def test_version_matches_pyproject():
    # Read pyproject.toml directly: the installed metadata of an editable install keeps the
    # version from the last `pip install` and would hide a mismatch after a version bump.
    with PYPROJECT.open("rb") as f:
        version = tomllib.load(f)["project"]["version"]
    assert climate_risk_tracker.__version__ == version
