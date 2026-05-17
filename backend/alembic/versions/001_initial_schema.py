"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-05-16

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    upload_status = postgresql.ENUM(
        "uploading",
        "queued",
        "processing",
        "completed",
        "failed",
        "cancelled",
        name="upload_status",
        create_type=False,
    )
    upload_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "uploads",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("filename", sa.String(512), nullable=False),
        sa.Column("original_name", sa.String(512), nullable=False),
        sa.Column("upload_size", sa.BigInteger(), server_default="0"),
        sa.Column("status", upload_status, nullable=False, server_default="uploading"),
        sa.Column("progress", sa.Float(), server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("storage_path", sa.Text(), nullable=True),
        sa.Column("processed_path", sa.Text(), nullable=True),
        sa.Column("chunk_manifest", sa.Text(), nullable=True),
        sa.Column("mime_type", sa.String(128), nullable=True),
        sa.Column("total_chunks", sa.Integer(), nullable=True),
    )

    op.create_table(
        "pointcloud_metadata",
        sa.Column("upload_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("uploads.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("bounds", postgresql.JSONB(), nullable=True),
        sa.Column("epsg", sa.Integer(), nullable=True),
        sa.Column("crs_wkt", sa.Text(), nullable=True),
        sa.Column("point_count", sa.BigInteger(), nullable=True),
        sa.Column("min_elevation", sa.Float(), nullable=True),
        sa.Column("max_elevation", sa.Float(), nullable=True),
        sa.Column("rgb_available", sa.Boolean(), server_default="false"),
        sa.Column("has_intensity", sa.Boolean(), server_default="false"),
        sa.Column("density_estimate", sa.Float(), nullable=True),
        sa.Column("classifications", postgresql.JSONB(), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("potree_url", sa.String(1024), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "processing_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("upload_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("uploads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("phase", sa.String(128), nullable=False),
        sa.Column("level", sa.String(32), server_default="info"),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_processing_logs_upload_id", "processing_logs", ["upload_id"])


def downgrade() -> None:
    op.drop_index("ix_processing_logs_upload_id", table_name="processing_logs")
    op.drop_table("processing_logs")
    op.drop_table("pointcloud_metadata")
    op.drop_table("uploads")
    op.execute("DROP TYPE IF EXISTS upload_status")
