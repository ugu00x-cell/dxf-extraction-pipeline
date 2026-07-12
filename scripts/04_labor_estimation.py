"""Estimate labor hours from calculated quantities using a unit-rate table.

Reads output/calculated_quantities.json (produced by script 03) and
config/labor_rates.json, multiplies each quantity by its unit rate, and
writes the result to output/labor_estimation.json.

NOTE: the rates in config/labor_rates.json are illustrative placeholders,
not verified industry figures. Replace them with real unit rates before
using this for actual estimation.
"""
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict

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
DEFAULT_QUANTITIES_PATH = PROJECT_ROOT / "output" / "calculated_quantities.json"
DEFAULT_RATES_PATH = PROJECT_ROOT / "config" / "labor_rates.json"
OUTPUT_PATH = PROJECT_ROOT / "output" / "labor_estimation.json"


def load_json(file_path: Path) -> Dict[str, Any]:
    """Load and parse a JSON file.

    Args:
        file_path: Path to the JSON file.

    Returns:
        The parsed JSON content.

    Raises:
        FileNotFoundError: If the file does not exist.
        json.JSONDecodeError: If the file content is not valid JSON.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    with file_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def calc_wall_labor(wall_area: Dict[str, Any], rate: Dict[str, Any]) -> Dict[str, Any]:
    """Rule: wall labor hours = calculated wall area x unit hours per m2."""
    unit_rate = rate["unit_hours_per_m2"]
    hours = wall_area["calculated_area"] * unit_rate
    return {
        "quantity": wall_area["calculated_area"],
        "unit_rate": unit_rate,
        "hours": round(hours, 4),
    }


def calc_pillar_labor(pillar: Dict[str, Any], rate: Dict[str, Any]) -> Dict[str, Any]:
    """Rule: pillar labor hours = pillar count x unit hours per pillar."""
    unit_rate = rate["unit_hours_per_unit"]
    hours = pillar["count"] * unit_rate
    return {
        "quantity": pillar["count"],
        "unit_rate": unit_rate,
        "hours": round(hours, 4),
    }


def calc_opening_labor(opening: Dict[str, Any], rate: Dict[str, Any]) -> Dict[str, Any]:
    """Rule: opening labor hours = total perimeter x unit hours per meter."""
    unit_rate = rate["unit_hours_per_m"]
    hours = opening["total_perimeter"] * unit_rate
    return {
        "quantity": opening["total_perimeter"],
        "unit_rate": unit_rate,
        "hours": round(hours, 4),
    }


def build_details(wall: Dict[str, Any], pillar: Dict[str, Any], opening: Dict[str, Any]) -> list:
    """Build human-readable calculation notes for each labor estimate."""
    return [
        {
            "type": "wall_labor",
            "formula": f"{wall['quantity']}m2 x {wall['unit_rate']}h/m2 = {wall['hours']}h",
        },
        {
            "type": "pillar_labor",
            "formula": f"{pillar['quantity']} units x {pillar['unit_rate']}h/unit = {pillar['hours']}h",
        },
        {
            "type": "opening_labor",
            "formula": f"{opening['quantity']}m x {opening['unit_rate']}h/m = {opening['hours']}h",
        },
    ]


def build_labor_estimation(quantities: Dict[str, Any], rates: Dict[str, Any]) -> Dict[str, Any]:
    """Apply unit rates to calculated quantities and assemble the output structure.

    Raises:
        KeyError: If a required quantity or rate field is missing.
    """
    results = quantities["results"]
    wall = calc_wall_labor(results["wall_area"], rates["wall_area"])
    pillar = calc_pillar_labor(results["pillar_quantities"], rates["pillar"])
    opening = calc_opening_labor(results["opening_perimeter"], rates["opening"])
    total_hours = round(wall["hours"] + pillar["hours"] + opening["hours"], 4)
    return {
        "results": {
            "wall_labor": wall,
            "pillar_labor": pillar,
            "opening_labor": opening,
            "total_hours": total_hours,
        },
        "details": build_details(wall, pillar, opening),
    }


def save_json(data: Dict[str, Any], output_path: Path) -> None:
    """Save the labor estimation result as a JSON file.

    Raises:
        OSError: If the file cannot be written.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError as exc:
        raise OSError(f"Failed to write output file: {output_path}") from exc
    logger.info("Saved labor estimation result to %s", output_path)


def main() -> None:
    """Entry point: load quantities and rates, estimate labor hours, save JSON."""
    quantities_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_QUANTITIES_PATH
    rates_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_RATES_PATH

    try:
        quantities = load_json(quantities_path)
        rates = load_json(rates_path)
    except FileNotFoundError as exc:
        logger.error("Failed to load input file: %s", exc)
        sys.exit(1)
    except json.JSONDecodeError as exc:
        logger.error("Failed to parse JSON: %s", exc)
        sys.exit(1)

    try:
        estimation = build_labor_estimation(quantities, rates)
    except KeyError as exc:
        logger.error("Missing required field in input data: %s", exc)
        sys.exit(1)

    logger.info("Labor estimation: %s", estimation["results"])

    try:
        save_json(estimation, OUTPUT_PATH)
    except OSError as exc:
        logger.error("Failed to save output: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
