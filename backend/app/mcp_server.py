from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP
from sqlalchemy import select

from app.db import SessionLocal, init_db
from app.models import Album, ImageAsset
from app.queue import get_queue
from app.services.ai import ai_service
from app.services.recommend import _json_list
from app.services.storage import storage_service
from app.tasks import process_image_asset

mcp = FastMCP("cyber-gallery-tools")


def _enqueue(image_id: str) -> str:
    try:
        queue = get_queue()
        job = queue.enqueue(process_image_asset, image_id)
        return job.id
    except Exception:
        process_image_asset(image_id)
        return f"sync-{image_id}"


@mcp.tool()
def classify_image(image_path: str, album_theme: str) -> dict:
    """Classify a single image with VL tags and category."""
    result = ai_service.classify_image(image_path=image_path, album_theme=album_theme)
    return {
        "tags": result.get("tags", []),
        "category": result.get("category", "unknown"),
        "confidence": result.get("confidence", 0.0),
        "model": result.get("model", "unknown"),
    }


@mcp.tool()
def group_images(image_ids: list[str], strategy: str = "semantic") -> dict:
    """Group images by semantic tags or color tone."""
    db = SessionLocal()
    try:
        images = db.scalars(select(ImageAsset).where(ImageAsset.id.in_(image_ids))).all()
        groups: dict[str, list[str]] = {}

        for image in images:
            if strategy == "color":
                vec = _json_list(image.color_vector)
                if len(vec) == 3:
                    key = (
                        "warm"
                        if vec[0] > vec[2]
                        else "cool"
                        if vec[2] > vec[0]
                        else "neutral"
                    )
                else:
                    key = "neutral"
            else:
                key = image.ai_category or "unknown"

            groups.setdefault(key, []).append(image.id)

        return {
            "strategy": strategy,
            "groups": [
                {"group": label, "imageIds": ids, "count": len(ids)}
                for label, ids in groups.items()
            ],
        }
    finally:
        db.close()


@mcp.tool()
def suggest_album_style(album_id: str, sample_image_ids: list[str] | None = None) -> dict:
    """Suggest consistent style lock for an album."""
    db = SessionLocal()
    try:
        album = db.get(Album, album_id)
        if not album:
            return {"error": "album not found"}

        sample_image_ids = sample_image_ids or []
        sample_paths: list[str] = []
        if sample_image_ids:
            samples = db.scalars(
                select(ImageAsset)
                .where(ImageAsset.album_id == album_id)
                .where(ImageAsset.id.in_(sample_image_ids))
            ).all()
            sample_paths = [
                str(storage_service.resolve_media_path(item.original_url_local))
                for item in samples
                if item.original_url_local
            ]

        style = ai_service.suggest_album_style(album.theme, sample_paths)
        return {
            "preset": style["preset"],
            "params": style["params"],
            "reason": style["reason"],
        }
    finally:
        db.close()


@mcp.tool()
def apply_consistent_filter(
    album_id: str,
    image_ids: list[str] | None = None,
    style_profile: dict | None = None,
) -> dict:
    """Apply consistent filter profile to one or more album images."""
    db = SessionLocal()
    try:
        album = db.get(Album, album_id)
        if not album:
            return {"error": "album not found"}

        if style_profile:
            preset = style_profile.get("preset")
            params = style_profile.get("params", {})
            if preset:
                album.style_preset = str(preset)
                album.style_params = json.dumps(params, ensure_ascii=False)

        query = select(ImageAsset).where(ImageAsset.album_id == album_id)
        if image_ids:
            query = query.where(ImageAsset.id.in_(image_ids))

        images = db.scalars(query).all()
        target_ids: list[str] = []
        for image in images:
            if style_profile and style_profile.get("preset"):
                image.filter_preset = str(style_profile["preset"])
            image.process_status = "queued"
            target_ids.append(image.id)

        db.commit()
        job_ids = [_enqueue(image_id) for image_id in target_ids]
        return {
            "job_id": f"batch-{album_id}",
            "status": "queued",
            "jobs": job_ids,
            "count": len(job_ids),
        }
    finally:
        db.close()


def main() -> None:
    init_db()
    mcp.run()


if __name__ == "__main__":
    main()
