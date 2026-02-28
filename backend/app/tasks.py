from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path

from PIL import Image

from datetime import datetime

from app.constants import (
    DevelopPipeline,
    DevelopStage,
    FrameStyle,
    HomeState,
    MediumType,
    ProcessStatus,
)
from app.db import SessionLocal
from app.models import ImageAsset
from app.services.ai import ai_service
from app.services.darkroom import apply_film_simulation
from app.services.filters import render_pipeline
from app.services.storage import storage_service


def _safe_json(value: str, default):
    try:
        return json.loads(value)
    except Exception:
        return default


def _store_rendered_assets(
    *,
    album_id: str,
    image_id: str,
    rendered_bytes: bytes,
    negative_bytes: bytes,
) -> tuple[str, str, str, str, str, bool]:
    rendered_rel = f"processed/{album_id}/{image_id}.jpg"
    rendered_local, rendered_object, rendered_degraded = storage_service.dual_write(
        relative_path=rendered_rel,
        object_key=rendered_rel,
        data=rendered_bytes,
        content_type="image/jpeg",
    )

    negative_rel = f"processed/{album_id}/{image_id}_negative.jpg"
    negative_local, negative_object, negative_degraded = storage_service.dual_write(
        relative_path=negative_rel,
        object_key=negative_rel,
        data=negative_bytes,
        content_type="image/jpeg",
    )

    with Image.open(BytesIO(rendered_bytes)) as thumb:
        thumb.thumbnail((320, 320))
        thumb_buf = BytesIO()
        thumb.save(thumb_buf, format="JPEG", quality=88)
    thumb_rel = f"thumbs/{album_id}/{image_id}.jpg"
    storage_service.dual_write(
        relative_path=thumb_rel,
        object_key=thumb_rel,
        data=thumb_buf.getvalue(),
        content_type="image/jpeg",
    )

    return (
        rendered_local,
        rendered_object,
        rendered_rel,
        negative_local,
        negative_object,
        bool(rendered_degraded or negative_degraded),
    )


def process_image_asset(image_id: str) -> dict:
    db = SessionLocal()
    try:
        image = db.get(ImageAsset, image_id)
        if not image:
            return {"ok": False, "error": "image not found"}

        album = image.album
        image.process_status = ProcessStatus.PROCESSING.value
        image.error_message = ""
        db.commit()

        source_path = storage_service.resolve_media_path(image.original_url_local)
        if not source_path.exists():
            raise FileNotFoundError(f"missing source image: {source_path}")

        classify = ai_service.classify_image(str(source_path), album.theme)
        style_params = _safe_json(album.style_params, {})

        with Image.open(source_path) as pil_image:
            rendered_bytes, color_vec, negative_bytes = render_pipeline(
                pil_image,
                filter_preset=image.filter_preset,
                frame_style=image.frame_style,
                style_params=style_params,
                apply_filter=image.medium == MediumType.POLAROID.value,
            )

        (
            rendered_local,
            rendered_object,
            rendered_key,
            negative_local,
            negative_object,
            rendered_degraded,
        ) = _store_rendered_assets(
            album_id=album.id,
            image_id=image.id,
            rendered_bytes=rendered_bytes,
            negative_bytes=negative_bytes,
        )

        image.rendered_url_local = rendered_local
        image.rendered_url_object = rendered_object
        image.rendered_object_key = rendered_key
        image.negative_url_local = negative_local
        image.negative_url_object = negative_object

        image.ai_tags = json.dumps(classify["tags"], ensure_ascii=False)
        image.ai_category = classify["category"]
        image.ai_confidence = classify["confidence"]
        image.fallback_used = bool(classify.get("fallback_used", False))
        image.color_vector = json.dumps(color_vec)

        image.process_status = ProcessStatus.DONE.value
        image.develop_stage = (
            DevelopStage.INSTANT_DEVELOP.value
            if image.medium == MediumType.POLAROID.value
            else DevelopStage.DARKROOM_PENDING.value
        )
        image.develop_pipeline = (
            DevelopPipeline.POLAROID_REVEAL.value
            if image.medium == MediumType.POLAROID.value
            else DevelopPipeline.FILM_NEGATIVE_SCAN.value
        )
        if image.frame_style and image.frame_style != FrameStyle.NONE.value:
            image.frame_applied_at = datetime.utcnow()
        else:
            image.frame_applied_at = None
        if image.home_state not in {
            HomeState.PLACED_SUCCESS.value,
            HomeState.RECYCLED.value,
        }:
            image.home_state = HomeState.READY_IN_DOCK.value
        image.degraded = bool(image.degraded or rendered_degraded)
        image.error_message = ""
        db.commit()

        return {"ok": True, "image_id": image_id}
    except Exception as exc:
        image = db.get(ImageAsset, image_id)
        if image:
            image.process_status = ProcessStatus.FAILED.value
            image.develop_stage = DevelopStage.FAILED.value
            image.error_message = str(exc)
            db.commit()
        return {"ok": False, "error": str(exc), "image_id": image_id}
    finally:
        db.close()


def apply_darkroom_to_image(image_id: str, film_preset: str, intensity: float = 1.0) -> dict:
    db = SessionLocal()
    try:
        image = db.get(ImageAsset, image_id)
        if not image:
            return {"ok": False, "error": "image not found"}

        source_path = storage_service.resolve_media_path(image.original_url_local)
        if not source_path.exists():
            raise FileNotFoundError(f"missing source image: {source_path}")

        image.process_status = ProcessStatus.PROCESSING.value
        db.commit()

        rendered_bytes, color_vec, negative_bytes, selected_preset, _ = apply_film_simulation(
            source_path.read_bytes(),
            film_preset=film_preset,
            frame_style=image.frame_style,
            intensity=intensity,
        )

        (
            rendered_local,
            rendered_object,
            rendered_key,
            negative_local,
            negative_object,
            rendered_degraded,
        ) = _store_rendered_assets(
            album_id=image.album_id,
            image_id=image.id,
            rendered_bytes=rendered_bytes,
            negative_bytes=negative_bytes,
        )

        image.rendered_url_local = rendered_local
        image.rendered_url_object = rendered_object
        image.rendered_object_key = rendered_key
        image.negative_url_local = negative_local
        image.negative_url_object = negative_object
        image.color_vector = json.dumps(color_vec)
        image.film_preset = selected_preset
        image.develop_stage = DevelopStage.DARKROOM_DONE.value
        image.develop_pipeline = DevelopPipeline.FILM_NEGATIVE_SCAN.value
        image.process_status = ProcessStatus.DONE.value
        if image.frame_style and image.frame_style != FrameStyle.NONE.value:
            image.frame_applied_at = datetime.utcnow()
        else:
            image.frame_applied_at = None
        if image.home_state not in {
            HomeState.PLACED_SUCCESS.value,
            HomeState.RECYCLED.value,
        }:
            image.home_state = HomeState.READY_IN_DOCK.value
        image.degraded = bool(image.degraded or rendered_degraded)
        image.error_message = ""
        db.commit()

        return {"ok": True, "image_id": image.id, "film_preset": selected_preset}
    except Exception as exc:
        image = db.get(ImageAsset, image_id)
        if image:
            image.process_status = ProcessStatus.FAILED.value
            image.develop_stage = DevelopStage.FAILED.value
            image.error_message = str(exc)
            db.commit()
        return {"ok": False, "error": str(exc), "image_id": image_id}
    finally:
        db.close()


def retry_object_write(image_id: str, variant: str = "original") -> dict:
    db = SessionLocal()
    try:
        image = db.get(ImageAsset, image_id)
        if not image:
            return {"ok": False, "error": "image not found"}

        if variant == "rendered":
            media_url = image.rendered_url_local
            object_key = image.rendered_object_key
            content_type = "image/jpeg"
        else:
            media_url = image.original_url_local
            object_key = image.original_object_key
            suffix = Path(media_url).suffix.lower()
            content_type = "image/png" if suffix == ".png" else "image/jpeg"

        if not media_url or not object_key:
            return {"ok": False, "error": "missing media or object key"}

        ok = storage_service.retry_object_from_local(
            media_url=media_url,
            object_key=object_key,
            content_type=content_type,
        )

        if ok:
            if variant == "rendered":
                image.rendered_url_object = f"s3://gallery/{object_key}"
            else:
                image.original_url_object = f"s3://gallery/{object_key}"

            if image.original_url_object and image.rendered_url_object:
                image.degraded = False
            db.commit()

        return {"ok": ok, "image_id": image_id, "variant": variant}
    finally:
        db.close()
