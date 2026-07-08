# DXF Extraction Pipeline

A small pipeline for extracting, structuring, and quantifying geometric data
from DXF (AutoCAD Drawing Exchange Format) files using [ezdxf](https://ezdxf.readthedocs.io/).

This project is an early-stage prototype for **automated quantity takeoff
(construction estimation) from CAD drawings**: reading raw DXF entities,
turning them into structured JSON, and applying simple rule-based
calculations (wall area, pillar count, opening perimeter) as a first step
toward automating manual quantity-surveying work.

## Scripts

| Script | Role |
|---|---|
| `scripts/01_dxf_basic_extraction.py` | Extracts LINE, CIRCLE, LWPOLYLINE, TEXT, and ARC entities with their basic attributes (layer, coordinates, length, area), prints a summary by type/layer, and saves the full result as JSON. |
| `scripts/02_dxf_properties_to_json.py` | Structures the DXF's layer definitions (color, linetype) and aggregate statistics (entity counts, total line length, total area) into a single JSON file. |
| `scripts/03_dxf_quantity_calc.py` | Applies rule-based quantity calculations that simulate construction estimation: wall area (wall-layer line length x height), pillar count/cross-section area (circle-layer entities), and opening perimeter (polyline-layer entities). Each result includes a human-readable calculation note. |

## Setup

```bash
pip install -r requirements.txt
```

## Usage

Each script can be run standalone. By default they read
`sample_data/sample.dxf`; pass a path as the first argument to use a
different file.

```bash
python scripts/01_dxf_basic_extraction.py [path/to/file.dxf]
python scripts/02_dxf_properties_to_json.py [path/to/file.dxf]
python scripts/03_dxf_quantity_calc.py [path/to/file.dxf]
```

Each run prints a summary to the console/log and writes its result under
`output/`:

- `output/extracted_entities.json`
- `output/dxf_properties.json`
- `output/calculated_quantities.json`

## Output format

**`extracted_entities.json`** (from script 01) groups entities by type:

```json
{
  "LINE": [
    {"type": "LINE", "layer": "Wall", "start": [0, 0], "end": [10, 0], "length": 10.0}
  ],
  "CIRCLE": [
    {"type": "CIRCLE", "layer": "Pillar", "center": [1, 1], "radius": 0.3, "area": 0.2827}
  ]
}
```

**`dxf_properties.json`** (from script 02) reports layers and statistics:

```json
{
  "file_name": "sample.dxf",
  "layers": {
    "Wall": {"color": 1, "linetype": "CONTINUOUS"}
  },
  "statistics": {
    "total_entities": 14,
    "entity_types": {"LINE": 5, "CIRCLE": 4},
    "total_line_length": 44.7425,
    "total_area": 1.591
  }
}
```

**`calculated_quantities.json`** (from script 03) reports rule-based
quantities with the calculation formula behind each number:

```json
{
  "results": {
    "wall_area": {"total_length": 38.0, "height": 3.0, "calculated_area": 114.0, "unit": "m2"}
  },
  "details": [
    {"type": "wall_calculation", "formula": "Total length(38.0m) x Height(3.0m) = 114.0m2"}
  ]
}
```

## Sample data

`sample_data/sample.dxf` is a small synthetic floor-plan-style drawing
generated with ezdxf, containing:

- `Wall` layer: LINE entities forming a room perimeter and a partition
- `Pillar` layer: CIRCLE entities representing structural columns
- `Opening` layer: closed LWPOLYLINE entities representing a door and a window
- `Annotation` layer: TEXT room labels
- `Detail` layer: an ARC (e.g. a door-swing indicator)

It is self-contained and requires no external download.

## Tests

```bash
python -m pytest tests/ -v
```

Tests cover the core extraction and calculation functions in each script
with normal, boundary, and error cases, using in-memory DXF documents built
with ezdxf (no dependency on the sample file).

## Tech stack

- Python 3.11
- [ezdxf](https://ezdxf.readthedocs.io/) — DXF parsing and generation
- pytest — testing

## Roadmap / possible extensions

- Feed extracted entity/layer JSON into an LLM or VLM alongside the
  rendered drawing to classify ambiguous layers and infer missing
  attributes (e.g. wall thickness, material) from context.
- Expand the rule engine in script 03 into a configurable rule set
  (YAML/JSON) instead of hard-coded layer names, so estimation rules can
  be adapted per client/drawing convention without code changes.
- Add PDF-based floor plans (raster/vector) as an alternative input path,
  using computer vision to detect entities where DXF is not available.
