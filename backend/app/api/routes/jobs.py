from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_session
from app.models import PointCloudMetadata, Upload
from app.schemas.upload import (
    JobListResponse,
    JobResponse,
    MetadataResponse,
    PointCloudManifestResponse,
)
from app.services.upload_service import UploadService
from app.services.validation_service import ValidationError

router = APIRouter(tags=["jobs"])
upload_service = UploadService()


@router.get("/job/{job_id}", response_model=JobResponse)
async def get_job(job_id: UUID, session: AsyncSession = Depends(get_session)):
    upload = await session.get(Upload, job_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Job not found")
    return upload


@router.get("/jobs", response_model=JobListResponse)
async def list_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
):
    items, total = await upload_service.list_jobs(session, page, page_size)
    return JobListResponse(
        items=[JobResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/metadata/{job_id}", response_model=MetadataResponse)
async def get_metadata(job_id: UUID, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(PointCloudMetadata).where(PointCloudMetadata.upload_id == job_id)
    )
    meta = result.scalar_one_or_none()
    if not meta:
        raise HTTPException(status_code=404, detail="Metadata not found")
    return meta


@router.get("/pointcloud/{job_id}", response_model=PointCloudManifestResponse)
async def get_pointcloud_manifest(job_id: UUID, session: AsyncSession = Depends(get_session)):
    upload = await session.get(Upload, job_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Job not found")

    result = await session.execute(
        select(PointCloudMetadata).where(PointCloudMetadata.upload_id == job_id)
    )
    meta = result.scalar_one_or_none()

    base = f"/tiles/{job_id}/potree"
    return PointCloudManifestResponse(
        job_id=job_id,
        metadata_url=f"{base}/metadata.json",
        octree_url=f"{base}/octree.bin",
        hierarchy_url=f"{base}/hierarchy.bin",
        bounds=meta.bounds if meta else None,
        point_count=meta.point_count if meta else None,
        status=upload.status.value,
    )


@router.delete("/job/{job_id}")
async def delete_job(job_id: UUID, session: AsyncSession = Depends(get_session)):
    try:
        await upload_service.delete_job(session, job_id)
    except ValidationError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"deleted": True, "job_id": str(job_id)}
