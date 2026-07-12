"""Tests for scripts/04_labor_estimation.py."""
import json

import pytest


def test_calc_wall_labor_normal(labor_estimation):
    """Normal case: 100 m2 at 0.5 h/m2 = 50 hours."""
    result = labor_estimation.calc_wall_labor(
        {"calculated_area": 100.0}, {"unit_hours_per_m2": 0.5}
    )
    assert result["hours"] == 50.0


def test_calc_wall_labor_normal_different_rate(labor_estimation):
    """Normal case: same area with a different unit rate changes the result."""
    result = labor_estimation.calc_wall_labor(
        {"calculated_area": 100.0}, {"unit_hours_per_m2": 1.2}
    )
    assert result["hours"] == 120.0


def test_calc_wall_labor_boundary_zero_area(labor_estimation):
    """Boundary case: zero area yields zero hours, no error."""
    result = labor_estimation.calc_wall_labor(
        {"calculated_area": 0.0}, {"unit_hours_per_m2": 0.5}
    )
    assert result["hours"] == 0.0


def test_calc_pillar_labor_abnormal_missing_rate_key(labor_estimation):
    """Abnormal case: missing rate field raises KeyError."""
    with pytest.raises(KeyError):
        labor_estimation.calc_pillar_labor({"count": 4}, {})


def test_calc_opening_labor_abnormal_missing_quantity_key(labor_estimation):
    """Abnormal case: missing quantity field raises KeyError."""
    with pytest.raises(KeyError):
        labor_estimation.calc_opening_labor({}, {"unit_hours_per_m": 0.3})


def test_build_labor_estimation_normal(labor_estimation):
    """Normal case: full pipeline totals the three labor categories."""
    quantities = {
        "results": {
            "wall_area": {"calculated_area": 100.0},
            "pillar_quantities": {"count": 2},
            "opening_perimeter": {"total_perimeter": 4.0},
        }
    }
    rates = {
        "wall_area": {"unit_hours_per_m2": 0.5},
        "pillar": {"unit_hours_per_unit": 2.0},
        "opening": {"unit_hours_per_m": 0.3},
    }
    estimation = labor_estimation.build_labor_estimation(quantities, rates)
    assert estimation["results"]["total_hours"] == pytest.approx(50.0 + 4.0 + 1.2)


def test_load_json_abnormal_file_not_found(labor_estimation, tmp_path):
    """Abnormal case: missing file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        labor_estimation.load_json(tmp_path / "missing.json")


def test_load_json_boundary_invalid_content(labor_estimation, tmp_path):
    """Boundary case: malformed JSON content raises JSONDecodeError."""
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        labor_estimation.load_json(bad_file)
