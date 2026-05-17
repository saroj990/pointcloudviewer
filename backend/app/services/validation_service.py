import os
import struct
import subprocess
from pathlib import Path

from app.config import settings
from app.logging_setup import get_logger

logger = get_logger(__name__)

ALLOWED_EXTENSIONS = {".laz", ".las"}
ALLOWED_MIMES = {
    "application/octet-stream",
    "application/vnd.las",
    "application/vnd.laszip",
    "application/x-las",
    "application/x-laz",
}


class ValidationError(Exception):
    pass


class ValidationService:
    def validate_upload_request(self, filename: str, file_size: int, mime_type: str | None) -> None:
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValidationError(f"Unsupported extension '{ext}'. Only .laz and .las are allowed.")
        if file_size <= 0:
            raise ValidationError("File size must be greater than zero.")
        if file_size > settings.max_upload_bytes:
            raise ValidationError(
                f"File exceeds maximum allowed size of {settings.max_upload_bytes} bytes."
            )
        if mime_type and mime_type not in ALLOWED_MIMES:
            raise ValidationError(f"MIME type '{mime_type}' is not allowed.")

    def validate_las_signature(self, file_path: Path) -> None:
        if not file_path.exists():
            raise ValidationError("Upload file not found.")
        size = file_path.stat().st_size
        if size < 227:
            raise ValidationError("File is too small to be a valid LAS/LAZ file.")
        with open(file_path, "rb") as f:
            header = f.read(4)
        if header != b"LASF":
            raise ValidationError("Invalid LAS/LAZ signature.")

    def validate_with_pdal(self, file_path: Path) -> dict:
        try:
            result = subprocess.run(
                [settings.pdal_path, "info", str(file_path), "--metadata"],
                capture_output=True,
                text=True,
                timeout=600,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValidationError("PDAL validation timed out.") from exc
        except FileNotFoundError as exc:
            raise ValidationError("PDAL is not available in this environment.") from exc

        if result.returncode != 0:
            stderr = (result.stderr or "").strip()
            raise ValidationError(f"PDAL rejected file: {stderr[:500]}")

        import json

        try:
            meta = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ValidationError("PDAL returned invalid metadata.") from exc

        stats = meta.get("metadata", {}).get("stats", {})
        count = stats.get("statistic", [{}])
        point_count = 0
        for stat in count if isinstance(count, list) else []:
            if stat.get("name") == "count":
                point_count = int(stat.get("value", 0))
                break

        if point_count <= 0:
            bbox = meta.get("metadata", {}).get("maxx")
            if bbox is None:
                raise ValidationError("File contains no readable points.")

        if point_count > settings.max_point_count:
            raise ValidationError(
                f"Point count {point_count} exceeds maximum allowed {settings.max_point_count}."
            )

        file_size = file_path.stat().st_size
        if file_size > 0 and point_count > 0:
            ratio = point_count / file_size
            if ratio > 5000:
                raise ValidationError("Suspicious compression ratio; file rejected as potential zip bomb.")

        return meta

    def check_path_safety(self, path: Path, base: Path) -> Path:
        resolved = path.resolve()
        base_resolved = base.resolve()
        if not str(resolved).startswith(str(base_resolved)):
            raise ValidationError("Path traversal detected.")
        return resolved
