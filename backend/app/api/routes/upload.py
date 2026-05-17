from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session
from app.schemas.upload import (
    ChunkUploadResponse,
    UploadCompleteRequest,
    UploadInitRequest,
    UploadInitResponse,
    UploadStatusResponse,
)
from app.services.upload_service import UploadService
from app.services.validation_service import ValidationError

router = APIRouter(prefix="/upload", tags=["upload"])
upload_service = UploadService()


@router.post("/init", response_model=UploadInitResponse)
async def init_upload(
    body: UploadInitRequest,
    session: AsyncSession = Depends(get_session),
):
    try:
        upload = await upload_service.init_resumable(
            session, body.filename, body.file_size, body.mime_type
        )
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    from app.config import settings

    return UploadInitResponse(
        job_id=upload.id,
        chunk_size=settings.chunk_size_bytes,
        total_chunks=upload.total_chunks or 1,
        upload_url=f"/api/upload/{upload.id}/chunk/{{index}}",
    )


@router.get("/{job_id}/status", response_model=UploadStatusResponse)
async def upload_status(
    job_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    try:
        upload, received = await upload_service.get_upload_status(session, job_id)
    except ValidationError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return UploadStatusResponse(
        job_id=upload.id,
        received_chunks=sorted(received),
        total_chunks=upload.total_chunks or 1,
        progress=upload.progress,
        status=upload.status.value,
    )


@router.put("/{job_id}/chunk/{chunk_index}", response_model=ChunkUploadResponse)
async def upload_chunk(
    job_id: UUID,
    chunk_index: int,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    data = await request.body()
    if not data:
        raise HTTPException(status_code=400, detail="Empty chunk body")
    try:
        upload = await upload_service.save_chunk(session, job_id, chunk_index, data)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return ChunkUploadResponse(
        job_id=upload.id,
        chunk_index=chunk_index,
        received=True,
        progress=upload.progress,
    )


@router.post("/{job_id}/complete", response_model=UploadStatusResponse)
async def complete_upload(
    job_id: UUID,
    body: UploadCompleteRequest | None = None,
    session: AsyncSession = Depends(get_session),
):
    try:
        upload = await upload_service.complete_upload(session, job_id)
        received = upload_service.storage.load_chunk_manifest(upload.chunk_manifest)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return UploadStatusResponse(
        job_id=upload.id,
        received_chunks=sorted(received),
        total_chunks=upload.total_chunks or 1,
        progress=upload.progress,
        status=upload.status.value,
    )


@router.delete("/{job_id}")
async def cancel_upload(
    job_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    try:
        upload = await upload_service.cancel_upload(session, job_id)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"job_id": str(upload.id), "status": upload.status.value}


@router.post("", status_code=201)
async def simple_upload(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
):
    data = await file.read()
    try:
        upload = await upload_service.simple_upload(
            session,
            file.filename or "upload.laz",
            data,
            file.content_type,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "job_id": str(upload.id),
        "status": upload.status.value,
        "progress": upload.progress,
    }
