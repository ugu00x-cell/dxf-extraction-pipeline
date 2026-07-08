"""Tests for scripts/02_dxf_properties_to_json.py."""
import ezdxf
import pytest


def test_polygon_area_normal_square(properties_to_json):
    """Normal case: unit square has area 1."""
    area = properties_to_json.polygon_area([(0, 0), (1, 0), (1, 1), (0, 1)])
    assert area == pytest.approx(1.0)


def test_polygon_area_normal_triangle(properties_to_json):
    """Normal case: right triangle area matches 0.5 * base * height."""
    area = properties_to_json.polygon_area([(0, 0), (4, 0), (0, 3)])
    assert area == pytest.approx(6.0)


def test_polygon_area_boundary_degenerate(properties_to_json):
    """Boundary case: collinear points (degenerate polygon) yield zero area."""
    area = properties_to_json.polygon_area([(0, 0), (1, 0), (2, 0)])
    assert area == 0.0


def test_extract_layers_normal(properties_to_json):
    """Normal case: custom layer attributes are read back correctly."""
    doc = ezdxf.new()
    doc.layers.add(name="Wall", color=1, linetype="CONTINUOUS")
    layers = properties_to_json.extract_layers(doc)
    assert layers["Wall"] == {"color": 1, "linetype": "CONTINUOUS"}


def test_compute_statistics_normal(properties_to_json):
    """Normal case: mixed entities produce correct totals."""
    doc = ezdxf.new()
    msp = doc.modelspace()
    msp.add_line((0, 0), (10, 0), dxfattribs={"layer": "Wall"})
    msp.add_circle((0, 0), radius=1, dxfattribs={"layer": "Pillar"})
    stats = properties_to_json.compute_statistics(doc)
    assert stats["total_entities"] == 2
    assert stats["entity_types"] == {"LINE": 1, "CIRCLE": 1}
    assert stats["total_line_length"] == pytest.approx(10.0)


def test_load_dxf_file_not_found(properties_to_json, tmp_path):
    """Abnormal case: missing file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        properties_to_json.load_dxf(tmp_path / "missing.dxf")


def test_load_dxf_invalid_structure(properties_to_json, tmp_path):
    """Abnormal case: non-DXF content raises ezdxf.DXFStructureError."""
    bad_file = tmp_path / "bad.dxf"
    bad_file.write_text("not a dxf", encoding="utf-8")
    with pytest.raises(ezdxf.DXFStructureError):
        properties_to_json.load_dxf(bad_file)
