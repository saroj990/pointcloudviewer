import json
import subprocess
from pathlib import Path
from typing import Any

from app.config import settings
from app.logging_setup import get_logger

logger = get_logger(__name__)


def extract_metadata(file_path: Path) -> dict[str, Any]:
    result = subprocess.run(
        [settings.pdal_path, "info", str(file_path), "--metadata"],
        capture_output=True,
        text=True,
        timeout=900,
        check=True,
    )
    meta = json.loads(result.stdout)
    return parse_pdal_metadata(meta, file_path)


def parse_pdal_metadata(meta: dict[str, Any], file_path: Path) -> dict[str, Any]:
    md = meta.get("metadata", {})
    stats = md.get("stats", {}).get("statistic", [])
    stat_map = {s.get("name"): s.get("value") for s in stats if isinstance(s, dict)}

    minx = md.get("minx", stat_map.get("minx"))
    miny = md.get("miny", stat_map.get("miny"))
    minz = md.get("minz", stat_map.get("minz"))
    maxx = md.get("maxx", stat_map.get("maxx"))
    maxy = md.get("maxy", stat_map.get("maxy"))
    maxz = md.get("maxz", stat_map.get("maxz"))

    point_count = int(stat_map.get("count", 0) or 0)
    if point_count == 0:
        point_count = int(md.get("count", 0) or 0)

    bounds = None
    if all(v is not None for v in (minx, miny, minz, maxx, maxy, maxz)):
        bounds = {
            "min": [float(minx), float(miny), float(minz)],
            "max": [float(maxx), float(maxy), float(maxz)],
        }

    srs = md.get("srs", {}) or {}
    crs_wkt = srs.get("wkt") or srs.get("json", {}).get("wkt") if isinstance(srs.get("json"), dict) else None
    if isinstance(crs_wkt, dict):
        crs_wkt = json.dumps(crs_wkt)
    epsg = None
    if isinstance(srs.get("epsg"), int):
        epsg = srs["epsg"]
    elif isinstance(srs.get("horizontal"), str) and "EPSG" in srs["horizontal"]:
        try:
            epsg = int(srs["horizontal"].split("EPSG:")[-1].split()[0])
        except (ValueError, IndexError):
            epsg = None

    schema = md.get("schema", {}) or {}
    dimensions = schema.get("dimensions", []) if isinstance(schema, dict) else []
    dim_names = {d.get("name") for d in dimensions if isinstance(d, dict)}

    rgb_available = {"red", "green", "blue"}.issubset(dim_names) or "Color" in dim_names
    has_intensity = "intensity" in dim_names or "Intensity" in dim_names

    classifications = _extract_classifications(file_path)

    file_size = file_path.stat().st_size
    density = None
    if bounds and point_count > 0:
        dx = bounds["max"][0] - bounds["min"][0]
        dy = bounds["max"][1] - bounds["min"][1]
        area = max(dx * dy, 1e-6)
        density = point_count / area

    return {
        "bounds": bounds,
        "epsg": epsg,
        "crs_wkt": crs_wkt if isinstance(crs_wkt, str) else None,
        "point_count": point_count,
        "min_elevation": float(minz) if minz is not None else None,
        "max_elevation": float(maxz) if maxz is not None else None,
        "rgb_available": rgb_available,
        "has_intensity": has_intensity,
        "density_estimate": density,
        "classifications": classifications,
        "file_size_bytes": file_size,
    }


def _extract_classifications(file_path: Path) -> dict[str, int] | None:
    pipeline = {
        "pipeline": [
            {"type": "readers.las", "filename": str(file_path)},
            {
                "type": "filters.stats",
                "dimensions": "Classification",
                "count": "total",
            },
        ]
    }
    try:
        result = subprocess.run(
            [settings.pdal_path, "pipeline", "--metadata"],
            input=json.dumps(pipeline),
            capture_output=True,
            text=True,
            timeout=600,
            check=True,
        )
        data = json.loads(result.stdout)
        stats = data.get("metadata", {}).get("filters.stats", [])
        counts: dict[str, int] = {}
        for entry in stats:
            if entry.get("name") == "Classification":
                counts[str(int(entry.get("value", 0)))] = int(entry.get("count", 0))
        return counts or None
    except (subprocess.CalledProcessError, json.JSONDecodeError, KeyError):
        logger.warning("classification_stats_failed", file=str(file_path))
        return None
