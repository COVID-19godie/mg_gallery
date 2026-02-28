import json
from datetime import datetime
from typing import Any

from app.models import Album, ImageAsset


def _load_json(value: str, default: Any) -> Any:
    try:
        return json.loads(value)
    except Exception:
        return default


def album_to_dict(album: Album) -> dict[str, Any]:
    style_params = _load_json(album.style_params, {})
    locked_at = album.created_at if isinstance(album.created_at, datetime) else datetime.utcnow()

    return {
        "id": album.id,
        "name": album.name,
        "theme": album.theme,
        "ceremonyFlow": album.ceremony_flow,
        "styleLock": {
            "preset": album.style_preset,
            "params": style_params,
            "lockedAt": locked_at,
            "source": album.style_source,
        },
        "coverImageId": album.cover_image_id,
        "imageCount": int(album.image_count or 0),
        "isHomeBoard": bool(album.is_home_board),
        "createdAt": album.created_at,
    }


def image_to_dict(image: ImageAsset) -> dict[str, Any]:
    tags = _load_json(image.ai_tags, [])

    return {
        "id": image.id,
        "albumId": image.album_id,
        "originalUrlLocal": image.original_url_local,
        "originalUrlObject": image.original_url_object,
        "renderedUrlLocal": image.rendered_url_local,
        "renderedUrlObject": image.rendered_url_object,
        "negativeUrlLocal": image.negative_url_local or "",
        "negativeUrlObject": image.negative_url_object or "",
        "frameStyle": image.frame_style,
        "filterPreset": image.filter_preset,
        "medium": image.medium,
        "developStage": image.develop_stage,
        "developPipeline": image.develop_pipeline or "polaroid_reveal",
        "filmPreset": image.film_preset or None,
        "homeState": image.home_state,
        "boardId": image.board_id,
        "frameAppliedAt": image.frame_applied_at,
        "processBatchId": image.process_batch_id,
        "rollType": image.roll_type,
        "rollFrameIndex": image.roll_frame_index,
        "placedAt": image.placed_at,
        "recycledAt": image.recycled_at,
        "aiTags": tags,
        "aiCategory": image.ai_category,
        "score": image.score,
        "processStatus": image.process_status,
        "degraded": image.degraded,
        "fallbackUsed": image.fallback_used,
        "isFavorite": image.is_favorite,
        "deletedAt": image.deleted_at,
        "capturedAt": image.captured_at,
        "layout": {
            "imageId": image.id,
            "x": image.layout_x,
            "y": image.layout_y,
            "w": image.layout_w,
            "h": image.layout_h,
            "rotation": image.layout_rotation,
            "z": image.layout_z,
        },
        "createdAt": image.created_at,
    }
