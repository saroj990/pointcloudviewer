import uuid
from pathlib import Path

from celery import shared_task
from sqlalchemy import select

from app.config import settings
from app.database import SyncSessionLocal
from app.logging_setup import get_logger
from app.models import PointCloudMetadata, ProcessingLog, Upload, UploadStatus
from app.services.progress import ProgressPublisher
from app.services.storage_service import StorageService
from app.services.validation_service import ValidationError, ValidationService
from app.worker.celery_app import celery_app
from app.worker.pipeline.pdal_metadata import extract_metadata
from app.worker.pipeline.potree_convert import run_potree_converter

logger = get_logger(__name__)
storage = StorageService()
validator = ValidationService()
progress = ProgressPublisher()


def _log(session, job_id: uuid.UUID, phase: str, message: str, level: str = "info") -> None:
    session.add(
        ProcessingLog(upload_id=job_id, phase=phase, level=level, message=message)
    )
    session.commit()
    logger.info("processing_log", job_id=str(job_id), phase=phase, message=message)


def _update_progress(job_id: uuid.UUID, status: str, pct: float, message: str) -> None:
    payload = {"job_id": str(job_id), "status": status, "progress": pct, "message": message}
    progress.publish(job_id, payload)
    progress.set_status_cache(job_id, payload)


@celery_app.task(
    bind=True,
    name="process_pointcloud",
    max_retries=settings.celery_task_max_retries,
    autoretry_for=(RuntimeError, OSError),
    retry_backoff=True,
    retry_backoff_max=600,
)
def process_pointcloud_task(self, job_id_str: str) -> dict:
    job_id = uuid.UUID(job_id_str)
    session = SyncSessionLocal()

    try:
        upload = session.get(Upload, job_id)
        if not upload:
            raise ValueError(f"Job {job_id} not found")
        if upload.status == UploadStatus.CANCELLED:
            return {"status": "cancelled"}

        upload.status = UploadStatus.PROCESSING
        upload.progress = 5.0
        session.commit()
        _update_progress(job_id, UploadStatus.PROCESSING.value, 5.0, "Processing started")

        input_path = Path(upload.storage_path or storage.upload_path(job_id))
        if not input_path.exists():
            raise FileNotFoundError(f"Input file missing: {input_path}")

        _log(session, job_id, "validation", "Validating LAS/LAZ signature")
        validator.validate_las_signature(input_path)
        upload.progress = 10.0
        session.commit()
        _update_progress(job_id, UploadStatus.PROCESSING.value, 10.0, "Validating with PDAL")

        _log(session, job_id, "metadata", "Extracting metadata with PDAL")
        validator.validate_with_pdal(input_path)
        meta = extract_metadata(input_path)
        upload.progress = 30.0
        session.commit()
        _update_progress(job_id, UploadStatus.PROCESSING.value, 30.0, "Metadata extracted")

        potree_dir = storage.potree_output_dir(job_id)
        _log(session, job_id, "conversion", "Running PotreeConverter")
        output_root = run_potree_converter(input_path, potree_dir)
        upload.progress = 85.0
        session.commit()
        _update_progress(job_id, UploadStatus.PROCESSING.value, 85.0, "Potree conversion complete")

        potree_url = f"/tiles/{job_id}/potree/metadata.json"
        metadata_row = session.execute(
            select(PointCloudMetadata).where(PointCloudMetadata.upload_id == job_id)
        ).scalar_one_or_none()

        if metadata_row is None:
            metadata_row = PointCloudMetadata(upload_id=job_id)
            session.add(metadata_row)

        metadata_row.bounds = meta.get("bounds")
        metadata_row.epsg = meta.get("epsg")
        metadata_row.crs_wkt = meta.get("crs_wkt")
        metadata_row.point_count = meta.get("point_count")
        metadata_row.min_elevation = meta.get("min_elevation")
        metadata_row.max_elevation = meta.get("max_elevation")
        metadata_row.rgb_available = bool(meta.get("rgb_available"))
        metadata_row.has_intensity = bool(meta.get("has_intensity"))
        metadata_row.density_estimate = meta.get("density_estimate")
        metadata_row.classifications = meta.get("classifications")
        metadata_row.file_size_bytes = meta.get("file_size_bytes")
        metadata_row.potree_url = potree_url

        upload.processed_path = str(output_root)
        upload.status = UploadStatus.COMPLETED
        upload.progress = 100.0
        upload.error_message = None

        storage.write_manifest(
            job_id,
            {
                "job_id": str(job_id),
                "potree_url": potree_url,
                "bounds": meta.get("bounds"),
                "point_count": meta.get("point_count"),
            },
        )

        _log(session, job_id, "complete", "Processing completed successfully")
        session.commit()
        _update_progress(job_id, UploadStatus.COMPLETED.value, 100.0, "Completed")

        return {"status": "completed", "job_id": str(job_id), "potree_url": potree_url}

    except Exception as exc:
        session.rollback()
        upload = session.get(Upload, job_id)
        if upload:
            upload.status = UploadStatus.FAILED
            upload.error_message = str(exc)[:2000]
            upload.progress = upload.progress or 0.0
            _log(session, job_id, "error", str(exc), level="error")
            session.commit()
            _update_progress(job_id, UploadStatus.FAILED.value, upload.progress, str(exc))
        logger.exception("processing_failed", job_id=str(job_id))
        raise
    finally:
        session.close()
