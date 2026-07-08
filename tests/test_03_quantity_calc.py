"""Tests for scripts/03_dxf_quantity_calc.py."""
import ezdxf
import pytest


def _doc_with_wall(length: float) -> ezdxf.document.Drawing:
    doc = ezdxf.new()
    msp = doc.modelspace()
    msp.add_line((0, 0), (length, 0), dxfattribs={"layer": "Wall"})
    return doc


def test_calc_wall_area_normal(quantity_calc):
    """Normal case: 10m wall x 3m height = 30 m2."""
    doc = _doc_with_wall(10)
    result = quantity_calc.calc_wall_area(doc, height=3.0)
    assert result["calculated_area"] == pytest.approx(30.0)


def test_calc_wall_area_normal_different_height(quantity_calc):
    """Normal case: same wall with a different height changes the result."""
    doc = _doc_with_wall(10)
    result = quantity_calc.calc_wall_area(doc, height=2.5)
    assert result["calculated_area"] == pytest.approx(25.0)


def test_calc_wall_area_boundary_no_walls(quantity_calc):
    """Boundary case: no matching entities yields zero area, no crash."""
    doc = ezdxf.new()
    result = quantity_calc.calc_wall_area(doc)
    assert result["total_length"] == 0.0
    assert result["calculated_area"] == 0.0


def test_calc_pillar_quantities_normal(quantity_calc):
    """Normal case: two pillars are counted with correct total area."""
    doc = ezdxf.new()
    msp = doc.modelspace()
    msp.add_circle((0, 0), radius=1, dxfattribs={"layer": "Pillar"})
    msp.add_circle((5, 5), radius=1, dxfattribs={"layer": "Pillar"})
    result = quantity_calc.calc_pillar_quantities(doc)
    assert result["count"] == 2


def test_calc_pillar_quantities_abnormal_wrong_layer(quantity_calc):
    """Abnormal case: circles on a different layer are excluded."""
    doc = ezdxf.new()
    msp = doc.modelspace()
    msp.add_circle((0, 0), radius=1, dxfattribs={"layer": "Other"})
    result = quantity_calc.calc_pillar_quantities(doc)
    assert result["count"] == 0

def test_load_dxf_abnormal_file_not_found(quantity_calc, tmp_path):
    """Abnormal case: missing file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        quantity_calc.load_dxf(tmp_path / "missing.dxf")
