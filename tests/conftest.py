"""Shared fixtures for all tests."""

import importlib.util
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


@pytest.fixture
def load_script() -> Callable[[str], ModuleType]:
    """Load an entry script under ``scripts/`` as a module, e.g. ``load_script("reporting/backtest_report.py")``.

    The scripts are not part of the package, so the tests import them by path and call ``main``.
    """

    def load(relative: str) -> ModuleType:
        path = SCRIPTS / relative
        spec = importlib.util.spec_from_file_location(f"{path.stem}_script", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    return load
