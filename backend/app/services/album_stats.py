from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Album, ImageAsset


def refresh_album_stats(db: Session, album_id: str) -> None:
    album = db.get(Album, album_id)
    if not album:
        return

    count = db.scalar(
        select(func.count(ImageAsset.id))
        .where(ImageAsset.album_id == album_id)
        .where(ImageAsset.deleted_at.is_(None))
    )
    cover = db.scalar(
        select(ImageAsset.id)
        .where(ImageAsset.album_id == album_id)
        .where(ImageAsset.deleted_at.is_(None))
        .order_by(ImageAsset.created_at.desc())
        .limit(1)
    )

    album.image_count = int(count or 0)
    album.cover_image_id = cover


def refresh_many_albums(db: Session, album_ids: set[str]) -> None:
    for album_id in album_ids:
        refresh_album_stats(db, album_id)
