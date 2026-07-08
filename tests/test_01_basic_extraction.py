"""Tests for scripts/01_dxf_basic_extraction.py."""
import math

import ezdxf
import pytest


def test_extract_line_normal(basic_extraction):
    """Normal case: a diagonal line returns correct start/end/length."""
    doc = ezdxf.new()
    msp = doc.modelspace()
    line = msp.add_line((0, 0), (3, 4), dxfattribs={"layer": "Wall"})
    result = basic_extraction.extract_line(line)
    assert result == {"type": "LINE", "layer": "Wall", "start": [0.0, 0.0], "end": [3.0, 4.0], "length": 5.0}


def test_extract_line_boundary_zero_length(basic_extraction):
    """Boundary case: start == end yields zero length, no error."""
    doc = ezdxf.new()
    msp = doc.modelspace()
    line = msp.add_line((2, 2), (2, 2), dxfattribs={"layer": "Wall"})
    result = basic_extraction.extract_line(line)
    assert result["length"] == 0.0


def test_extract_circle_normal(basic_extraction):
    """Normal case: circle area matches pi * r^2."""
    doc = ezdxf.new()
    msp = doc.modelspace()
    circle = msp.add_circle((1, 1), radius=2, dxfattribs={"layer": "Pillar"})
    result = basic_extraction.extract_circle(circle)
    assert result["radius"] == 2.0
    assert result["area"] == pytest.approx(math.pi * 4, rel=1e-4)


def test_extract_circle_boundary_zero_radius(basic_extraction):
    """Boundary case: zero radius yields zero area, no crash."""
    doc = ezdxf.new()
    msp = doc.modelspace()
    circle = msp.add_circle((0, 0), radius=0, dxfattribs={"layer": "Pillar"})
    result = basic_extraction.extract_circle(circle)
    assert result["area"] == 0.0


def test_extract_lwpolyline_closed(basic_extraction):
    """Normal case: closed 4-point square polyline has perimeter 4."""
    doc = ezdxf.new()
    msp = doc.modelspace()
    poly = msp.add_lwpolyline([(0, 0), (1, 0), (1, 1), (0, 1)], close=True, dxfattribs={"layer": "Opening"})
    result = basic_extraction.extract_lwpolyline(poly)
    assert result["closed"] is True
    assert result["length"] == pytest.approx(4.0)


def test_load_dxf_file_not_found(basic_extraction, tmp_path):
    """Abnormal case: missing file raises FileNotFoundError."""
    missing_path = tmp_path / "does_not_exist.dxf"
    with pytest.raises(FileNotFoundError):
        basic_extraction.load_dxf(missing_path)


def test_load_dxf_invalid_structure(basic_extraction, tmp_path):
    """Abnormal case: non-DXF content raises ezdxf.DXFStructureError."""
    bad_file = tmp_path / "not_a_dxf.dxf"
    bad_file.write_text("this is not a valid dxf file", encoding="utf-8")
    with pytest.raises(ezdxf.DXFStructureError):
        basic_extraction.load_dxf(bad_file)
