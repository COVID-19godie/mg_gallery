from __future__ import annotations

import io
from pathlib import Path

from minio import Minio
from minio.error import S3Error

from app.config import get_settings


class StorageService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.data_root = self.settings.data_root_path
        self.uploads_dir = self.data_root / "uploads"
        self.processed_dir = self.data_root / "processed"
        self.thumbs_dir = self.data_root / "thumbs"
        self.runtime_dir = self.data_root / "runtime"

        for directory in [
            self.data_root,
            self.uploads_dir,
            self.processed_dir,
            self.thumbs_dir,
            self.runtime_dir,
        ]:
            directory.mkdir(parents=True, exist_ok=True)

        self.minio = None
        self._init_minio()

    def _init_minio(self) -> None:
        try:
            self.minio = Minio(
                self.settings.minio_endpoint,
                access_key=self.settings.minio_access_key,
                secret_key=self.settings.minio_secret_key,
                secure=self.settings.minio_secure,
            )
            if not self.minio.bucket_exists(self.settings.minio_bucket):
                self.minio.make_bucket(self.settings.minio_bucket)
        except Exception:
            self.minio = None

    def media_url(self, relative_path: str) -> str:
        return f"/media/{relative_path}"

    def resolve_media_path(self, media_url: str) -> Path:
        relative = media_url.replace("/media/", "", 1)
        return self.data_root / relative

    def write_local(self, relative_path: str, data: bytes) -> str:
        target = self.data_root / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return self.media_url(relative_path)

    def write_object(self, object_key: str, data: bytes, content_type: str) -> str:
        if not self.minio:
            raise RuntimeError("minio unavailable")

        try:
            stream = io.BytesIO(data)
            self.minio.put_object(
                bucket_name=self.settings.minio_bucket,
                object_name=object_key,
                data=stream,
                length=len(data),
                content_type=content_type,
            )
            return f"s3://{self.settings.minio_bucket}/{object_key}"
        except S3Error as exc:
            raise RuntimeError(str(exc)) from exc

    def dual_write(
        self,
        *,
        relative_path: str,
        object_key: str,
        data: bytes,
        content_type: str,
    ) -> tuple[str, str, bool]:
        local_url = self.write_local(relative_path, data)
        object_url = ""
        degraded = False

        try:
            object_url = self.write_object(object_key, data, content_type)
        except Exception:
            degraded = True

        return local_url, object_url, degraded

    def retry_object_from_local(
        self,
        *,
        media_url: str,
        object_key: str,
        content_type: str,
    ) -> bool:
        path = self.resolve_media_path(media_url)
        if not path.exists():
            return False

        data = path.read_bytes()
        try:
            self.write_object(object_key, data, content_type)
            return True
        except Exception:
            return False


storage_service = StorageService()
