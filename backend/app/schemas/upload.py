from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class UploadInitRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=512)
    file_size: int = Field(..., gt=0)
    mime_type: str | None = None
    total_chunks: int | None = None


class UploadInitResponse(BaseModel):
    job_id: UUID
    chunk_size: int
    total_chunks: int
    upload_url: str


class ChunkUploadResponse(BaseModel):
    job_id: UUID
    chunk_index: int
    received: bool
    progress: float


class UploadStatusResponse(BaseModel):
    job_id: UUID
    received_chunks: list[int]
    total_chunks: int
    progress: float
    status: str


class UploadCompleteRequest(BaseModel):
    sha256: str | None = None


class JobResponse(BaseModel):
    id: UUID
    filename: str
    original_name: str
    upload_size: int
    status: str
    progress: float
    created_at: datetime
    updated_at: datetime
    error_message: str | None = None
    processed_path: str | None = None

    model_config = {"from_attributes": True}


class JobListResponse(BaseModel):
    items: list[JobResponse]
    total: int
    page: int
    page_size: int


class MetadataResponse(BaseModel):
    upload_id: UUID
    bounds: dict[str, Any] | None = None
    epsg: int | None = None
    crs_wkt: str | None = None
    point_count: int | None = None
    min_elevation: float | None = None
    max_elevation: float | None = None
    rgb_available: bool = False
    has_intensity: bool = False
    density_estimate: float | None = None
    classifications: dict[str, Any] | None = None
    file_size_bytes: int | None = None
    potree_url: str | None = None

    model_config = {"from_attributes": True}


class PointCloudManifestResponse(BaseModel):
    job_id: UUID
    metadata_url: str
    octree_url: str
    hierarchy_url: str
    bounds: dict[str, Any] | None = None
    point_count: int | None = None
    status: str
