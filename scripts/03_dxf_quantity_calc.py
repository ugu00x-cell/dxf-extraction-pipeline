"""Rule-based quantity takeoff simulation from a DXF file.

Applies simple construction-estimation rules (wall area, pillar count/area,
opening perimeter) to entities on specific layers and writes the result to
output/calculated_quantities.json.
"""
import json
import logging
import math
import sys
from pathlib import Path
from typing import Any, Dict, List

import ezdxf
from ezdxf.document import Drawing

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("dxf_pipeline.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DEFAULT_DXF_PATH = PROJECT_ROOT / "sample_data" / "sample.dxf"
OUTPUT_PATH = PROJECT_ROOT / "output" / "calculated_quantities.json"

WALL_LAYER = "Wall"
WALL_HEIGHT = 3.0  # meters, assumed standard ceiling height
PILLAR_LAYER = "Pillar"
OPENING_LAYER = "Opening"


def load_dxf(file_path: Path) -> Drawing:
    """Load a DXF file and return the parsed document.

    Raises:
        FileNotFoundError: If the file does not exist.
        ezdxf.DXFStructureError: If the file content is not a valid DXF structure.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"DXF file not found: {file_path}")
    try:
        return ezdxf.readfile(str(file_path))
    except (ezdxf.DXFStructureError, OSError) as exc:
        raise ezdxf.DXFStructureError(f"Invalid DXF structure: {file_path}") from exc


def query_by_layer(doc: Drawing, dxftype: str, layer: str) -> List[Any]:
    """Return entities of the given type on the given layer."""
    msp = doc.modelspace()
    return [e for e in msp.query(dxftype) if e.dxf.layer == layer]


def calc_wall_area(doc: Drawing, layer: str = WALL_LAYER, height: float = WALL_HEIGHT) -> Dict[str, Any]:
    """Rule: wall area = total length of LINE entities on the wall layer x height."""
    lines = query_by_layer(doc, "LINE", layer)
    total_length = sum(
        math.dist(tuple(e.dxf.start)[:2], tuple(e.dxf.end)[:2]) for e in lines
    )
    calculated_area = total_length * height
    return {
        "total_length": round(total_length, 4),
        "height": height,
        "calculated_area": round(calculated_area, 4),
        "unit": "m2",
    }


def calc_pillar_quantities(doc: Drawing, layer: str = PILLAR_LAYER) -> Dict[str, Any]:
    """Rule: pillar count and total cross-section area of CIRCLE entities."""
    circles = query_by_layer(doc, "CIRCLE", layer)
    count = len(circles)
    total_area = sum(math.pi * e.dxf.radius ** 2 for e in circles)
    return {
        "count": count,
        "total_area": round(total_area, 4),
        "unit": "m2",
    }


def calc_opening_perimeter(doc: Drawing, layer: str = OPENING_LAYER) -> Dict[str, Any]:
    """Rule: total perimeter of LWPOLYLINE entities on the opening layer."""
    polylines = query_by_layer(doc, "LWPOLYLINE", layer)
    total_perimeter = 0.0
    for entity in polylines:
        points = [tuple(p[:2]) for p in entity.get_points()]
        closed = bool(entity.closed)
        pairs = zip(points, points[1:] + ([points[0]] if closed else []))
        total_perimeter += sum(math.dist(a, b) for a, b in pairs)
    return {
        "count": len(polylines),
        "total_perimeter": round(total_perimeter, 4),
        "unit": "m",
    }


def build_details(wall: Dict[str, Any], pillar: Dict[str, Any], opening: Dict[str, Any]) -> List[Dict[str, str]]:
    """Build human-readable calculation notes for each rule applied."""
    return [
        {
            "type": "wall_calculation",
            "formula": (
                f"Total length({wall['total_length']}m) x "
                f"Height({wall['height']}m) = {wall['calculated_area']}m2"
            ),
        },
        {
            "type": "pillar_calculation",
            "formula": (
                f"{pillar['count']} pillars, total cross-section area = {pillar['total_area']}m2"
            ),
        },
        {
            "type": "opening_calculation",
            "formula": (
                f"{opening['count']} openings, total perimeter = {opening['total_perimeter']}m"
            ),
        },
    ]


def build_results(doc: Drawing) -> Dict[str, Any]:
    """Apply all quantity-calculation rules and assemble the output structure."""
    wall = calc_wall_area(doc)
    pillar = calc_pillar_quantities(doc)
    opening = calc_opening_perimeter(doc)
    return {
        "results": {
            "wall_area": wall,
            "pillar_quantities": pillar,
            "opening_perimeter": opening,
        },
        "details": build_details(wall, pillar, opening),
    }


def save_json(data: Dict[str, Any], output_path: Path) -> None:
    """Save the calculation results as a JSON file.

    Raises:
        OSError: If the file cannot be written.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError as exc:
        raise OSError(f"Failed to write output file: {output_path}") from exc
    logger.info("Saved quantity calculation result to %s", output_path)


def main() -> None:
    """Entry point: load DXF, run rule-based calculations, save JSON."""
    dxf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DXF_PATH
    try:
        doc = load_dxf(dxf_path)
    except (FileNotFoundError, ezdxf.DXFStructureError) as exc:
        logger.error("Failed to load DXF file: %s", exc)
        sys.exit(1)

    results = build_results(doc)
    logger.info("Results: %s", results["results"])

    try:
        save_json(results, OUTPUT_PATH)
    except OSError as exc:
        logger.error("Failed to save output: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
