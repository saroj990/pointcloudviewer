import math
import shutil
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import PointCloudMetadata, ProcessingLog, Upload, UploadStatus
from app.services.progress import ProgressPublisher
from app.services.storage_service import StorageService
from app.services.validation_service import ValidationError, ValidationService
from app.worker.tasks import process_pointcloud_task


class UploadService:
    def __init__(self):
        self.storage = StorageService()
        self.validator = ValidationService()
        self.progress = ProgressPublisher()

    def _emit(self, job_id: UUID, status: str, progress: float, message: str = "") -> None:
        payload = {"job_id": str(job_id), "status": status, "progress": progress, "message": message}
        self.progress.publish(job_id, payload)
        self.progress.set_status_cache(job_id, payload)

    async def init_resumable(
        self,
        session: AsyncSession,
        filename: str,
        file_size: int,
        mime_type: str | None,
    ) -> Upload:
        self.validator.validate_upload_request(filename, file_size, mime_type)
        safe_name = self.storage.sanitize_filename(filename)
        chunk_size = settings.chunk_size_bytes
        total_chunks = max(1, math.ceil(file_size / chunk_size))

        upload = Upload(
            filename=safe_name,
            original_name=filename,
            upload_size=file_size,
            status=UploadStatus.UPLOADING,
            progress=0.0,
            mime_type=mime_type,
            total_chunks=total_chunks,
            chunk_manifest=self.storage.dump_chunk_manifest(set()),
        )
        session.add(upload)
        await session.flush()

        path = self.storage.upload_path(upload.id)
        upload.storage_path = str(path)
        self._emit(upload.id, UploadStatus.UPLOADING.value, 0.0, "Upload initialized")
        return upload

    async def save_chunk(
        self,
        session: AsyncSession,
        job_id: UUID,
        chunk_index: int,
        data: bytes,
    ) -> Upload:
        upload = await self._get_upload(session, job_id)
        if upload.status not in (UploadStatus.UPLOADING,):
            raise ValidationError("Upload is not accepting chunks.")

        if upload.total_chunks is None or chunk_index < 0 or chunk_index >= upload.total_chunks:
            raise ValidationError("Invalid chunk index.")

        chunk_path = self.storage.chunk_path(job_id, chunk_index)
        self.validator.check_path_safety(chunk_path, self.storage.root)
        chunk_path.write_bytes(data)

        received = self.storage.load_chunk_manifest(upload.chunk_manifest)
        received.add(chunk_index)
        upload.chunk_manifest = self.storage.dump_chunk_manifest(received)
        upload.progress = min(99.0, (len(received) / upload.total_chunks) * 100.0)
        self._emit(job_id, upload.status.value, upload.progress, f"Chunk {chunk_index} received")
        return upload

    async def get_upload_status(self, session: AsyncSession, job_id: UUID) -> tuple[Upload, set[int]]:
        upload = await self._get_upload(session, job_id)
        received = self.storage.load_chunk_manifest(upload.chunk_manifest)
        return upload, received

    async def complete_upload(self, session: AsyncSession, job_id: UUID) -> Upload:
        upload = await self._get_upload(session, job_id)
        if upload.status != UploadStatus.UPLOADING:
            raise ValidationError("Upload cannot be completed in current state.")

        received = self.storage.load_chunk_manifest(upload.chunk_manifest)
        if upload.total_chunks and len(received) != upload.total_chunks:
            raise ValidationError(
                f"Missing chunks: received {len(received)} of {upload.total_chunks}."
            )

        final_path = self.storage.upload_path(job_id)
        self._assemble_chunks(job_id, final_path, upload.total_chunks or 1)

        self.validator.validate_las_signature(final_path)
        upload.storage_path = str(final_path)
        upload.status = UploadStatus.QUEUED
        upload.progress = 100.0
        await session.flush()

        process_pointcloud_task.delay(str(job_id))
        self._emit(job_id, UploadStatus.QUEUED.value, 100.0, "Queued for processing")
        return upload

    async def simple_upload(
        self,
        session: AsyncSession,
        filename: str,
        data: bytes,
        mime_type: str | None,
    ) -> Upload:
        self.validator.validate_upload_request(filename, len(data), mime_type)
        upload = await self.init_resumable(session, filename, len(data), mime_type)
        path = self.storage.upload_path(upload.id)
        path.write_bytes(data)
        self.validator.validate_las_signature(path)
        upload.status = UploadStatus.QUEUED
        upload.progress = 100.0
        await session.flush()
        process_pointcloud_task.delay(str(upload.id))
        self._emit(upload.id, UploadStatus.QUEUED.value, 100.0, "Queued for processing")
        return upload

    async def cancel_upload(self, session: AsyncSession, job_id: UUID) -> Upload:
        upload = await self._get_upload(session, job_id)
        if upload.status in (UploadStatus.COMPLETED,):
            raise ValidationError("Cannot cancel completed job.")
        upload.status = UploadStatus.CANCELLED
        self.storage.delete_job_files(job_id)
        self._emit(job_id, UploadStatus.CANCELLED.value, upload.progress, "Cancelled")
        return upload

    async def delete_job(self, session: AsyncSession, job_id: UUID) -> None:
        upload = await self._get_upload(session, job_id)
        self.storage.delete_job_files(job_id)
        await session.delete(upload)

    async def list_jobs(
        self, session: AsyncSession, page: int = 1, page_size: int = 20
    ) -> tuple[list[Upload], int]:
        page_size = min(max(page_size, 1), 100)
        offset = (max(page, 1) - 1) * page_size
        total = await session.scalar(select(func.count()).select_from(Upload))
        result = await session.execute(
            select(Upload).order_by(Upload.created_at.desc()).offset(offset).limit(page_size)
        )
        return list(result.scalars().all()), int(total or 0)

    def _assemble_chunks(self, job_id: UUID, final_path: Path, total_chunks: int) -> None:
        with open(final_path, "wb") as out:
            for i in range(total_chunks):
                chunk = self.storage.chunk_path(job_id, i)
                if not chunk.exists():
                    raise ValidationError(f"Missing chunk {i}")
                with open(chunk, "rb") as src:
                    shutil.copyfileobj(src, out, length=1024 * 1024)
        chunk_dir = self.storage.uploads / "chunks" / str(job_id)
        if chunk_dir.exists():
            shutil.rmtree(chunk_dir)

    async def _get_upload(self, session: AsyncSession, job_id: UUID) -> Upload:
        upload = await session.get(Upload, job_id)
        if not upload:
            raise ValidationError("Job not found.")
        return upload
