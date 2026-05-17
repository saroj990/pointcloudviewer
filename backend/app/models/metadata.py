import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PointCloudMetadata(Base):
    __tablename__ = "pointcloud_metadata"

    upload_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("uploads.id", ondelete="CASCADE"), primary_key=True
    )
    bounds: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    epsg: Mapped[int | None] = mapped_column(Integer, nullable=True)
    crs_wkt: Mapped[str | None] = mapped_column(Text, nullable=True)
    point_count: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    min_elevation: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_elevation: Mapped[float | None] = mapped_column(Float, nullable=True)
    rgb_available: Mapped[bool] = mapped_column(Boolean, default=False)
    has_intensity: Mapped[bool] = mapped_column(Boolean, default=False)
    density_estimate: Mapped[float | None] = mapped_column(Float, nullable=True)
    classifications: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    potree_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    upload = relationship("Upload", back_populates="metadata_row")
