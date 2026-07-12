"""Shared pytest fixtures: dynamic loading of numeric-prefixed script modules."""
import importlib.util
import types
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"


def load_module(filename: str) -> types.ModuleType:
    """Load a script module by file name (scripts/ are not valid import paths)."""
    module_name = filename.replace(".py", "")
    spec = importlib.util.spec_from_file_location(module_name, SCRIPTS_DIR / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def basic_extraction():
    return load_module("01_dxf_basic_extraction.py")


@pytest.fixture(scope="session")
def properties_to_json():
    return load_module("02_dxf_properties_to_json.py")


@pytest.fixture(scope="session")
def quantity_calc():
    return load_module("03_dxf_quantity_calc.py")


@pytest.fixture(scope="session")
def labor_estimation():
    return load_module("04_labor_estimation.py")
