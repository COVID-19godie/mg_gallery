from __future__ import annotations

from redis import Redis
from rq import Queue

from app.config import get_settings


settings = get_settings()


def get_redis_connection() -> Redis:
    return Redis.from_url(settings.redis_url)


def get_queue() -> Queue:
    return Queue("gallery", connection=get_redis_connection(), default_timeout=900)
