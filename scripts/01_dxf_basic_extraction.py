"""Extract basic geometric entities (LINE, CIRCLE, LWPOLYLINE, TEXT, ARC) from a DXF file.

Prints a summary grouped by entity type and layer, and writes the full
extraction result to output/extracted_entities.json.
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
OUTPUT_PATH = PROJECT_ROOT / "output" / "extracted_entities.json"

TARGET_TYPES = ["LINE", "CIRCLE", "LWPOLYLINE", "TEXT", "ARC"]


def load_dxf(file_path: Path) -> Drawing:
    """Load a DXF file and return the parsed document.

    Args:
        file_path: Path to the DXF file.

    Returns:
        The parsed ezdxf Drawing object.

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


def extract_line(entity: Any) -> Dict[str, Any]:
    """Extract attributes from a LINE entity."""
    start = tuple(entity.dxf.start)[:2]
    end = tuple(entity.dxf.end)[:2]
    length = math.dist(start, end)
    return {
        "type": "LINE",
        "layer": entity.dxf.layer,
        "start": list(start),
        "end": list(end),
        "length": round(length, 4),
    }


def extract_circle(entity: Any) -> Dict[str, Any]:
    """Extract attributes from a CIRCLE entity."""
    center = tuple(entity.dxf.center)[:2]
    radius = entity.dxf.radius
    area = math.pi * radius ** 2
    return {
        "type": "CIRCLE",
        "layer": entity.dxf.layer,
        "center": list(center),
        "radius": round(radius, 4),
        "area": round(area, 4),
    }


def extract_lwpolyline(entity: Any) -> Dict[str, Any]:
    """Extract attributes from an LWPOLYLINE entity."""
    points = [list(p[:2]) for p in entity.get_points()]
    closed = bool(entity.closed)
    perimeter = 0.0
    for start, end in zip(points, points[1:] + ([points[0]] if closed else [])):
        perimeter += math.dist(start, end)
    return {
        "type": "LWPOLYLINE",
        "layer": entity.dxf.layer,
        "points": points,
        "closed": closed,
        "length": round(perimeter, 4),
    }


def extract_text(entity: Any) -> Dict[str, Any]:
    """Extract attributes from a TEXT entity."""
    insert = tuple(entity.dxf.insert)[:2]
    return {
        "type": "TEXT",
        "layer": entity.dxf.layer,
        "text": entity.dxf.text,
        "insert": list(insert),
        "height": entity.dxf.height,
    }


def extract_arc(entity: Any) -> Dict[str, Any]:
    """Extract attributes from an ARC entity."""
    center = tuple(entity.dxf.center)[:2]
    radius = entity.dxf.radius
    start_angle = entity.dxf.start_angle
    end_angle = entity.dxf.end_angle
    sweep = (end_angle - start_angle) % 360
    arc_length = math.radians(sweep) * radius
    return {
        "type": "ARC",
        "layer": entity.dxf.layer,
        "center": list(center),
        "radius": round(radius, 4),
        "start_angle": start_angle,
        "end_angle": end_angle,
        "length": round(arc_length, 4),
    }


EXTRACTORS = {
    "LINE": extract_line,
    "CIRCLE": extract_circle,
    "LWPOLYLINE": extract_lwpolyline,
    "TEXT": extract_text,
    "ARC": extract_arc,
}


def extract_entities(doc: Drawing) -> Dict[str, List[Dict[str, Any]]]:
    """Extract all target entity types from the model space.

    Args:
        doc: Parsed ezdxf Drawing object.

    Returns:
        Mapping of entity type to a list of extracted attribute dicts.
    """
    msp = doc.modelspace()
    result: Dict[str, List[Dict[str, Any]]] = {t: [] for t in TARGET_TYPES}
    for entity in msp.query(" ".join(TARGET_TYPES)):
        dxftype = entity.dxftype()
        extractor = EXTRACTORS.get(dxftype)
        if extractor is None:
            continue
        try:
            result[dxftype].append(extractor(entity))
        except (AttributeError, ValueError) as exc:
            logger.warning("Skipped malformed %s entity: %s", dxftype, exc)
    return result


def print_summary(entities: Dict[str, List[Dict[str, Any]]]) -> None:
    """Print a summary of extracted entities grouped by type and layer."""
    logger.info("=== Entity Summary ===")
    for entity_type, items in entities.items():
        logger.info("%s: %d entities", entity_type, len(items))
        layer_counts: Dict[str, int] = {}
        for item in items:
            layer_counts[item["layer"]] = layer_counts.get(item["layer"], 0) + 1
        for layer, count in layer_counts.items():
            logger.info("  - layer '%s': %d", layer, count)


def save_json(data: Dict[str, Any], output_path: Path) -> None:
    """Save extraction results as a JSON file.

    Args:
        data: Data to serialize.
        output_path: Destination file path.

    Raises:
        OSError: If the file cannot be written.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError as exc:
        raise OSError(f"Failed to write output file: {output_path}") from exc
    logger.info("Saved extraction result to %s", output_path)


def main() -> None:
    """Entry point: load DXF, extract entities, print summary, save JSON."""
    dxf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DXF_PATH
    try:
        doc = load_dxf(dxf_path)
    except (FileNotFoundError, ezdxf.DXFStructureError) as exc:
        logger.error("Failed to load DXF file: %s", exc)
        sys.exit(1)

    entities = extract_entities(doc)
    print_summary(entities)

    try:
        save_json(entities, OUTPUT_PATH)
    except OSError as exc:
        logger.error("Failed to save output: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
