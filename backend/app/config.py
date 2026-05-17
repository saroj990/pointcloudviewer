from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "PointCloudConverter"
    environment: str = "production"
    debug: bool = False
    log_level: str = "INFO"
    secret_key: str = Field(default="dev-secret-change-in-production")

    cors_origins: str = "http://localhost:8080,http://localhost"
    rate_limit_per_minute: int = 120
    max_upload_bytes: int = 10 * 1024 * 1024 * 1024
    chunk_size_bytes: int = 16 * 1024 * 1024
    max_point_count: int = 2_000_000_000

    database_url: str = "postgresql+asyncpg://pointcloud:pointcloud_secret@postgres:5432/pointcloud"
    sync_database_url: str = Field(
        default="postgresql+psycopg2://pointcloud:pointcloud_secret@postgres:5432/pointcloud"
    )

    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"

    storage_root: str = "/storage"
    potree_spacing: float = 0.0
    worker_concurrency: int = 1

    celery_task_max_retries: int = 3
    celery_task_retry_delay_seconds: int = 60

    potree_converter_path: str = "/opt/potree/PotreeConverter"
    pdal_path: str = "pdal"

    progress_channel_prefix: str = "job:progress:"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def uploads_dir(self) -> str:
        return f"{self.storage_root}/uploads"

    @property
    def processed_dir(self) -> str:
        return f"{self.storage_root}/processed"

    @property
    def metadata_dir(self) -> str:
        return f"{self.storage_root}/metadata"

    @property
    def logs_dir(self) -> str:
        return f"{self.storage_root}/logs"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
