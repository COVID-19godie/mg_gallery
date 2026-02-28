from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    data_root: str = "/app/data"
    database_url: str = "sqlite:////app/data/gallery.db"
    redis_url: str = "redis://redis:6379/0"

    ollama_host: str = "http://ollama:11434"
    vl_primary_model: str = "qwen3-vl:4b"
    vl_fallback_model: str = "llava:7b"

    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "gallery"
    minio_secure: bool = False

    max_upload_size_mb: int = 20

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def data_root_path(self) -> Path:
        return Path(self.data_root)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
