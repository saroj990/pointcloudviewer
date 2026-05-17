import subprocess
from pathlib import Path

from app.config import settings
from app.logging_setup import get_logger

logger = get_logger(__name__)


def run_potree_converter(input_path: Path, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        settings.potree_converter_path,
        str(input_path),
        "-o",
        str(output_dir),
    ]
    if settings.potree_spacing > 0:
        cmd.extend(["--spacing", str(settings.potree_spacing)])

    logger.info("potree_conversion_start", cmd=cmd)
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=7200,
        check=False,
    )
    if result.returncode != 0:
        stderr = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(f"PotreeConverter failed: {stderr[:2000]}")

    metadata = output_dir / "metadata.json"
    if not metadata.exists():
        candidates = list(output_dir.rglob("metadata.json"))
        if not candidates:
            raise RuntimeError("PotreeConverter did not produce metadata.json")
        metadata = candidates[0]

    logger.info("potree_conversion_complete", metadata=str(metadata))
    return metadata.parent
