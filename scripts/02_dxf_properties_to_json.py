"""Structure DXF layer information and entity statistics into a single JSON file.

Writes output/dxf_properties.json containing layer definitions and
aggregate statistics (entity counts, total line length, total area).
"""
import json
import logging
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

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
OUTPUT_PATH = PROJECT_ROOT / "output" / "dxf_properties.json"

LINE_LIKE_TYPES = ("LINE", "LWPOLYLINE", "ARC")
AREA_TYPES = ("CIRCLE", "LWPOLYLINE")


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


def extract_layers(doc: Drawing) -> Dict[str, Dict[str, Any]]:
    """Extract layer name, color, and linetype for every layer in the document."""
    layers: Dict[str, Dict[str, Any]] = {}
    for layer in doc.layers:
        layers[layer.dxf.name] = {
            "color": layer.dxf.color,
            "linetype": layer.dxf.linetype,
        }
    return layers


def polygon_area(points: List[Tuple[float, float]]) -> float:
    """Compute the area of a closed polygon using the shoelace formula."""
    area = 0.0
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0


def entity_length(entity: Any, dxftype: str) -> float:
    """Compute the length contribution of a line-like entity."""
    if dxftype == "LINE":
        return math.dist(tuple(entity.dxf.start)[:2], tuple(entity.dxf.end)[:2])
    if dxftype == "ARC":
        sweep = (entity.dxf.end_angle - entity.dxf.start_angle) % 360
        return math.radians(sweep) * entity.dxf.radius
    if dxftype == "LWPOLYLINE":
        points = [tuple(p[:2]) for p in entity.get_points()]
        closed = bool(entity.closed)
        pairs = zip(points, points[1:] + ([points[0]] if closed else []))
        return sum(math.dist(a, b) for a, b in pairs)
    return 0.0


def entity_area(entity: Any, dxftype: str) -> float:
    """Compute the area contribution of an area-bearing entity."""
    if dxftype == "CIRCLE":
        return math.pi * entity.dxf.radius ** 2
    if dxftype == "LWPOLYLINE" and entity.closed:
        points = [tuple(p[:2]) for p in entity.get_points()]
        return polygon_area(points)
    return 0.0


def compute_statistics(doc: Drawing) -> Dict[str, Any]:
    """Aggregate entity counts, total line length, and total area."""
    entity_types: Dict[str, int] = {}
    total_length = 0.0
    total_area = 0.0
    for entity in doc.modelspace():
        dxftype = entity.dxftype()
        entity_types[dxftype] = entity_types.get(dxftype, 0) + 1
        try:
            if dxftype in LINE_LIKE_TYPES:
                total_length += entity_length(entity, dxftype)
            if dxftype in AREA_TYPES:
                total_area += entity_area(entity, dxftype)
        except (AttributeError, ValueError) as exc:
            logger.warning("Skipped malformed %s entity: %s", dxftype, exc)
    return {
        "total_entities": sum(entity_types.values()),
        "entity_types": entity_types,
        "total_line_length": round(total_length, 4),
        "total_area": round(total_area, 4),
    }


def build_properties(doc: Drawing, file_name: str) -> Dict[str, Any]:
    """Assemble the full properties structure for JSON output."""
    return {
        "file_name": file_name,
        "layers": extract_layers(doc),
        "statistics": compute_statistics(doc),
    }


def save_json(data: Dict[str, Any], output_path: Path) -> None:
    """Save the properties structure as a JSON file.

    Raises:
        OSError: If the file cannot be written.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError as exc:
        raise OSError(f"Failed to write output file: {output_path}") from exc
    logger.info("Saved properties result to %s", output_path)


def main() -> None:
    """Entry point: load DXF, build properties structure, save JSON."""
    dxf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DXF_PATH
    try:
        doc = load_dxf(dxf_path)
    except (FileNotFoundError, ezdxf.DXFStructureError) as exc:
        logger.error("Failed to load DXF file: %s", exc)
        sys.exit(1)

    properties = build_properties(doc, dxf_path.name)
    logger.info("Statistics: %s", properties["statistics"])

    try:
        save_json(properties, OUTPUT_PATH)
    except OSError as exc:
        logger.error("Failed to save output: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
