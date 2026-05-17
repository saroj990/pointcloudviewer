import json
import os
import re
import uuid
from pathlib import Path

from app.config import settings


SAFE_NAME_PATTERN = re.compile(r"[^a-zA-Z0-9._-]+")


class StorageService:
    def __init__(self, root: str | None = None):
        self.root = Path(root or settings.storage_root)
        self.uploads = self.root / "uploads"
        self.processed = self.root / "processed"
        self.metadata = self.root / "metadata"
        self.logs = self.root / "logs"
        for path in (self.uploads, self.processed, self.metadata, self.logs):
            path.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def sanitize_filename(name: str) -> str:
        base = os.path.basename(name).strip()
        if not base:
            raise ValueError("Invalid filename")
        cleaned = SAFE_NAME_PATTERN.sub("_", base)
        if cleaned.startswith("."):
            cleaned = f"file{cleaned}"
        return cleaned[:255]

    def upload_path(self, job_id: uuid.UUID, extension: str = ".laz") -> Path:
        return self.uploads / f"{job_id}{extension}"

    def chunk_path(self, job_id: uuid.UUID, chunk_index: int) -> Path:
        chunk_dir = self.uploads / "chunks" / str(job_id)
        chunk_dir.mkdir(parents=True, exist_ok=True)
        return chunk_dir / f"{chunk_index:08d}.part"

    def processed_dir(self, job_id: uuid.UUID) -> Path:
        path = self.processed / str(job_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def potree_output_dir(self, job_id: uuid.UUID) -> Path:
        return self.processed_dir(job_id) / "potree"

    def manifest_path(self, job_id: uuid.UUID) -> Path:
        return self.metadata / f"{job_id}.json"

    def write_manifest(self, job_id: uuid.UUID, data: dict) -> Path:
        path = self.manifest_path(job_id)
        path.write_text(json.dumps(data, indent=2))
        return path

    def load_chunk_manifest(self, manifest_json: str | None) -> set[int]:
        if not manifest_json:
            return set()
        try:
            data = json.loads(manifest_json)
            return set(int(x) for x in data.get("received", []))
        except (json.JSONDecodeError, TypeError, ValueError):
            return set()

    def dump_chunk_manifest(self, received: set[int]) -> str:
        return json.dumps({"received": sorted(received)})

    def delete_job_files(self, job_id: uuid.UUID) -> None:
        paths = [
            self.upload_path(job_id),
            self.upload_path(job_id, ".las"),
            self.uploads / "chunks" / str(job_id),
            self.processed_dir(job_id),
            self.manifest_path(job_id),
        ]
        for path in paths:
            if path.is_dir():
                for child in path.rglob("*"):
                    if child.is_file():
                        child.unlink()
                for child in sorted(path.rglob("*"), reverse=True):
                    if child.is_dir():
                        child.rmdir()
                if path.exists():
                    path.rmdir()
            elif path.exists():
                path.unlink()
