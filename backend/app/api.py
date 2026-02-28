from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import Body, Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.constants import (
    ALLOWED_UPLOAD_EXTENSIONS,
    BatchActiveStage,
    BatchStatus,
    DEFAULT_MEDIUM,
    DEFAULT_ROLL_FRAME_COUNT,
    DevelopStage,
    FrameStyle,
    HomeState,
    MAX_IMAGES_PER_ALBUM,
    MediumType,
    ProcessStatus,
    RollType,
)
from app.db import SessionLocal, get_db, init_db
from app.models import Album, ImageAsset, ProcessBatch
from app.queue import get_queue
from app.schemas import (
    AIHealthOut,
    ActionResultOut,
    ActionResultWithIdsOut,
    AlbumCreate,
    AlbumOut,
    AlbumUpdate,
    BatchDeleteIn,
    BatchFavoriteIn,
    BatchMoveIn,
    BatchRestoreIn,
    DarkroomApplyIn,
    DarkroomQueueOut,
    GlobalImageListOut,
    HomeBoardOut,
    HomeBoardsOut,
    HomeDockOut,
    HomePasteIn,
    HomePlacementUpdateIn,
    HomeRemoveIn,
    ImageListOut,
    ImageOut,
    LayoutRandomizeOut,
    PreferencesOut,
    PreferenceMediumIn,
    RecommendationsOut,
    SetFrameIn,
    StudioBatchFrameIn,
    StudioFrameIn,
    StudioLibraryOut,
    StudioProcessBatchIn,
    StudioReprocessIn,
    StudioUploadOut,
    StyleRelockIn,
    UploadOut,
    ProcessBatchOut,
)
from app.serializers import album_to_dict, image_to_dict
from app.services.ai import ai_service
from app.services.album_stats import refresh_album_stats, refresh_many_albums
from app.services.layout import randomize_layout
from app.services.preferences import get_or_create_preferences
from app.services.recommend import recommend_images
from app.services.style_lock import (
    default_frame_for_filter,
    filter_for_frame,
    inherit_style_for_new_image,
)
from app.services.storage import storage_service
from app.tasks import apply_darkroom_to_image, process_image_asset

settings = get_settings()

app = FastAPI(title="Cyber Gallery API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/media", StaticFiles(directory=settings.data_root), name="media")


def _enqueue_processing(image_id: str) -> None:
    try:
        queue = get_queue()
        queue.enqueue(process_image_asset, image_id)
    except Exception:
        process_image_asset(image_id)


def _validate_file(file: UploadFile, data: bytes) -> None:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"unsupported file type: {suffix}")

    if len(data) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="file too large")


def _normalize_medium(raw_medium: str | None, fallback: str = DEFAULT_MEDIUM) -> str:
    selected = (raw_medium or fallback or DEFAULT_MEDIUM).strip().lower()
    if selected not in {MediumType.POLAROID.value, MediumType.FILM.value}:
        return DEFAULT_MEDIUM
    return selected


def _apply_album_layout(db: Session, album_id: str, theme: str) -> None:
    images = db.scalars(
        select(ImageAsset)
        .where(ImageAsset.album_id == album_id)
        .where(ImageAsset.deleted_at.is_(None))
        .order_by(ImageAsset.created_at.asc())
    ).all()

    layout_items = randomize_layout(
        image_ids=[img.id for img in images],
        theme=theme,
    )
    layout_by_id = {item["imageId"]: item for item in layout_items}

    for image in images:
        item = layout_by_id.get(image.id)
        if not item:
            continue
        image.layout_x = item["x"]
        image.layout_y = item["y"]
        image.layout_w = item["w"]
        image.layout_h = item["h"]
        image.layout_rotation = item["rotation"]
        image.layout_z = item["z"]


def _ensure_home_board(db: Session) -> Album:
    board = db.scalar(
        select(Album)
        .where(Album.is_home_board.is_(True))
        .order_by(Album.created_at.asc())
        .limit(1)
    )
    if board:
        return board

    felt = db.scalar(
        select(Album)
        .where(Album.theme == "feltboard")
        .order_by(Album.created_at.asc())
        .limit(1)
    )
    if felt:
        felt.is_home_board = True
        db.commit()
        db.refresh(felt)
        return felt

    style = ai_service.suggest_album_style("feltboard")
    board = Album(
        id=str(uuid.uuid4()),
        name="我的毛毡板",
        theme="feltboard",
        ceremony_flow="darkroom_develop",
        style_preset=style["preset"],
        style_params=json.dumps(style["params"], ensure_ascii=False),
        style_source=style["source"],
        cover_image_id=None,
        image_count=0,
        is_home_board=True,
    )
    db.add(board)
    db.commit()
    db.refresh(board)
    return board


def _home_boards_query():
    return select(Album).where(
        (Album.is_home_board.is_(True)) | (Album.theme == "feltboard")
    ).order_by(Album.created_at.asc())


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    db = SessionLocal()
    try:
        _ensure_home_board(db)
    finally:
        db.close()


@app.get("/v1/albums", response_model=list[AlbumOut])
def list_albums(db: Session = Depends(get_db)):
    albums = db.scalars(select(Album).order_by(Album.created_at.desc())).all()
    for album in albums:
        refresh_album_stats(db, album.id)
    db.commit()

    return [album_to_dict(album) for album in albums]


@app.post("/v1/albums", response_model=AlbumOut)
def create_album(payload: AlbumCreate, db: Session = Depends(get_db)):
    style = ai_service.suggest_album_style(payload.theme.value)

    album = Album(
        id=str(uuid.uuid4()),
        name=payload.name,
        theme=payload.theme.value,
        ceremony_flow="darkroom_develop",
        style_preset=style["preset"],
        style_params=json.dumps(style["params"], ensure_ascii=False),
        style_source=style["source"],
        cover_image_id=None,
        image_count=0,
    )
    db.add(album)
    db.commit()
    db.refresh(album)

    return album_to_dict(album)


@app.patch("/v1/albums/{album_id}", response_model=AlbumOut)
def update_album(album_id: str, payload: AlbumUpdate, db: Session = Depends(get_db)):
    album = db.get(Album, album_id)
    if not album:
        raise HTTPException(status_code=404, detail="album not found")

    if payload.name is not None:
        album.name = payload.name
    if payload.theme is not None:
        album.theme = payload.theme.value

    db.commit()
    db.refresh(album)
    return album_to_dict(album)


@app.get("/v1/albums/{album_id}", response_model=AlbumOut)
def get_album(album_id: str, db: Session = Depends(get_db)):
    album = db.get(Album, album_id)
    if not album:
        raise HTTPException(status_code=404, detail="album not found")

    refresh_album_stats(db, album.id)
    db.commit()
    db.refresh(album)
    return album_to_dict(album)


@app.post("/v1/albums/{album_id}/images:upload", response_model=UploadOut)
async def upload_images(
    album_id: str,
    files: list[UploadFile] = File(...),
    medium: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    album = db.get(Album, album_id)
    if not album:
        raise HTTPException(status_code=404, detail="album not found")

    pref = get_or_create_preferences(db)
    selected_medium = _normalize_medium(medium, pref.default_medium)

    existing_count = db.scalar(
        select(func.count(ImageAsset.id))
        .where(ImageAsset.album_id == album_id)
        .where(ImageAsset.deleted_at.is_(None))
    )
    if existing_count is None:
        existing_count = 0

    if existing_count + len(files) > MAX_IMAGES_PER_ALBUM:
        raise HTTPException(status_code=400, detail="album image limit reached")

    created: list[ImageAsset] = []

    for file in files:
        raw = await file.read()
        _validate_file(file, raw)

        image_id = str(uuid.uuid4())
        suffix = Path(file.filename or "upload.jpg").suffix.lower() or ".jpg"
        relative_path = f"uploads/{album_id}/{image_id}{suffix}"

        local_url, object_url, degraded = storage_service.dual_write(
            relative_path=relative_path,
            object_key=relative_path,
            data=raw,
            content_type=file.content_type or "application/octet-stream",
        )

        filter_preset, frame_style = inherit_style_for_new_image(
            album.theme, album.style_preset
        )

        image = ImageAsset(
            id=image_id,
            album_id=album.id,
            original_url_local=local_url,
            original_url_object=object_url,
            original_object_key=relative_path,
            rendered_url_local="",
            rendered_url_object="",
            rendered_object_key="",
            frame_style=frame_style,
            filter_preset=filter_preset,
            medium=selected_medium,
            develop_stage=DevelopStage.QUEUED.value,
            develop_pipeline=(
                "polaroid_reveal"
                if selected_medium == MediumType.POLAROID.value
                else "film_negative_scan"
            ),
            ai_tags="[]",
            ai_category="unknown",
            process_status=ProcessStatus.QUEUED.value,
            degraded=degraded,
        )
        db.add(image)
        created.append(image)

    pref.default_medium = selected_medium
    db.commit()

    _apply_album_layout(db, album.id, album.theme)
    refresh_album_stats(db, album.id)
    db.commit()

    for image in created:
        _enqueue_processing(image.id)

    for image in created:
        db.refresh(image)

    return {"albumId": album.id, "items": [image_to_dict(item) for item in created]}


@app.post("/v1/albums/{album_id}/layout:randomize", response_model=LayoutRandomizeOut)
def randomize_album_layout(album_id: str, db: Session = Depends(get_db)):
    album = db.get(Album, album_id)
    if not album:
        raise HTTPException(status_code=404, detail="album not found")

    images = db.scalars(
        select(ImageAsset)
        .where(ImageAsset.album_id == album_id)
        .where(ImageAsset.deleted_at.is_(None))
        .order_by(ImageAsset.created_at.asc())
    ).all()

    layout_items = randomize_layout(
        image_ids=[img.id for img in images],
        theme=album.theme,
    )
    by_id = {item["imageId"]: item for item in layout_items}

    for image in images:
        item = by_id.get(image.id)
        if not item:
            continue
        image.layout_x = item["x"]
        image.layout_y = item["y"]
        image.layout_w = item["w"]
        image.layout_h = item["h"]
        image.layout_rotation = item["rotation"]
        image.layout_z = item["z"]

    db.commit()

    return {
        "albumId": album.id,
        "theme": album.theme,
        "items": layout_items,
    }


@app.get("/v1/albums/{album_id}/images", response_model=ImageListOut)
def list_images(
    album_id: str,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=30, ge=1, le=200),
    tab: str = Query(default="all"),
    db: Session = Depends(get_db),
):
    album = db.get(Album, album_id)
    if not album:
        raise HTTPException(status_code=404, detail="album not found")

    query = select(ImageAsset).where(ImageAsset.album_id == album_id)
    count_query = select(func.count(ImageAsset.id)).where(ImageAsset.album_id == album_id)

    if tab == "favorites":
        query = query.where(ImageAsset.is_favorite.is_(True))
        count_query = count_query.where(ImageAsset.is_favorite.is_(True))

    query = query.where(ImageAsset.deleted_at.is_(None))
    count_query = count_query.where(ImageAsset.deleted_at.is_(None))

    total = db.scalar(count_query) or 0
    offset = (page - 1) * size

    items = db.scalars(
        query.order_by(
            ImageAsset.captured_at.is_(None),
            ImageAsset.captured_at.desc(),
            ImageAsset.created_at.desc(),
        )
        .offset(offset)
        .limit(size)
    ).all()

    return {
        "albumId": album.id,
        "items": [image_to_dict(item) for item in items],
        "total": total,
    }


@app.get("/v1/images", response_model=GlobalImageListOut)
def list_all_images(
    albumId: str | None = Query(default=None),
    tab: str = Query(default="all"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=60, ge=1, le=300),
    db: Session = Depends(get_db),
):
    query = select(ImageAsset)
    count_query = select(func.count(ImageAsset.id))

    if albumId:
        query = query.where(ImageAsset.album_id == albumId)
        count_query = count_query.where(ImageAsset.album_id == albumId)

    if tab == "favorites":
        query = query.where(ImageAsset.is_favorite.is_(True))
        count_query = count_query.where(ImageAsset.is_favorite.is_(True))

    if tab == "deleted":
        query = query.where(ImageAsset.deleted_at.is_not(None))
        count_query = count_query.where(ImageAsset.deleted_at.is_not(None))
    else:
        query = query.where(ImageAsset.deleted_at.is_(None))
        count_query = count_query.where(ImageAsset.deleted_at.is_(None))

    total = db.scalar(count_query) or 0
    offset = (page - 1) * size

    items = db.scalars(
        query.order_by(
            ImageAsset.captured_at.is_(None),
            ImageAsset.captured_at.desc(),
            ImageAsset.created_at.desc(),
        )
        .offset(offset)
        .limit(size)
    ).all()

    return {
        "items": [image_to_dict(item) for item in items],
        "total": total,
        "page": page,
        "size": size,
    }


@app.post("/v1/images:batch-move", response_model=ActionResultOut)
def batch_move_images(payload: BatchMoveIn, db: Session = Depends(get_db)):
    target_album = db.get(Album, payload.toAlbumId)
    if not target_album:
        raise HTTPException(status_code=404, detail="target album not found")

    images = db.scalars(select(ImageAsset).where(ImageAsset.id.in_(payload.imageIds))).all()
    if not images:
        raise HTTPException(status_code=404, detail="no images found")

    affected_albums: set[str] = {payload.toAlbumId}
    for image in images:
        affected_albums.add(image.album_id)
        image.album_id = payload.toAlbumId
        image.deleted_at = None

    for album_id in affected_albums:
        album = db.get(Album, album_id)
        if album:
            _apply_album_layout(db, album.id, album.theme)

    refresh_many_albums(db, affected_albums)
    db.commit()

    return {"affected": len(images), "details": "images moved"}


@app.post("/v1/images:batch-favorite", response_model=ActionResultOut)
def batch_favorite_images(payload: BatchFavoriteIn, db: Session = Depends(get_db)):
    images = db.scalars(select(ImageAsset).where(ImageAsset.id.in_(payload.imageIds))).all()
    for image in images:
        if image.deleted_at is None:
            image.is_favorite = payload.favorite

    db.commit()
    return {"affected": len(images), "details": "favorites updated"}


@app.delete("/v1/images:batch", response_model=ActionResultOut)
def batch_delete_images(payload: BatchDeleteIn = Body(...), db: Session = Depends(get_db)):
    images = db.scalars(select(ImageAsset).where(ImageAsset.id.in_(payload.imageIds))).all()
    if not images:
        raise HTTPException(status_code=404, detail="no images found")

    affected_albums: set[str] = set()
    for image in images:
        affected_albums.add(image.album_id)
        if payload.softDelete:
            image.deleted_at = datetime.utcnow()
        else:
            db.delete(image)

    refresh_many_albums(db, affected_albums)
    db.commit()

    return {
        "affected": len(images),
        "details": "soft deleted" if payload.softDelete else "deleted",
    }


@app.post("/v1/images:restore", response_model=ActionResultOut)
def batch_restore_images(payload: BatchRestoreIn, db: Session = Depends(get_db)):
    images = db.scalars(select(ImageAsset).where(ImageAsset.id.in_(payload.imageIds))).all()
    affected_albums: set[str] = set()

    for image in images:
        if image.deleted_at is not None:
            image.deleted_at = None
            affected_albums.add(image.album_id)

    refresh_many_albums(db, affected_albums)
    db.commit()

    return {"affected": len(images), "details": "restored"}


@app.get("/v1/darkroom/queue", response_model=DarkroomQueueOut)
def darkroom_queue(
    albumId: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = (
        select(ImageAsset)
        .where(ImageAsset.deleted_at.is_(None))
        .where(ImageAsset.medium == MediumType.FILM.value)
        .where(
            ImageAsset.develop_stage.in_(
                [DevelopStage.DARKROOM_PENDING.value, DevelopStage.FAILED.value]
            )
        )
    )

    if albumId:
        query = query.where(ImageAsset.album_id == albumId)

    items = db.scalars(query.order_by(ImageAsset.created_at.desc())).all()

    return {
        "items": [image_to_dict(item) for item in items],
        "total": len(items),
    }


@app.post("/v1/darkroom/apply", response_model=ActionResultOut)
def darkroom_apply(payload: DarkroomApplyIn, db: Session = Depends(get_db)):
    images = db.scalars(select(ImageAsset).where(ImageAsset.id.in_(payload.imageIds))).all()
    if not images:
        raise HTTPException(status_code=404, detail="no images found")

    pref = get_or_create_preferences(db)

    success_count = 0
    affected_albums: set[str] = set()
    for image in images:
        if image.deleted_at is not None:
            continue

        result = apply_darkroom_to_image(
            image_id=image.id,
            film_preset=payload.filmPreset,
            intensity=payload.intensity,
        )
        if result.get("ok"):
            success_count += 1
            affected_albums.add(image.album_id)

    pref.last_film_preset = payload.filmPreset
    refresh_many_albums(db, affected_albums)
    db.commit()

    return {"affected": success_count, "details": "darkroom applied"}


@app.get("/v1/preferences/medium", response_model=PreferencesOut)
def get_preferences(db: Session = Depends(get_db)):
    pref = get_or_create_preferences(db)
    return {
        "defaultMedium": pref.default_medium,
        "lastFilmPreset": pref.last_film_preset,
    }


@app.post("/v1/preferences/medium", response_model=PreferencesOut)
def set_default_medium(payload: PreferenceMediumIn, db: Session = Depends(get_db)):
    pref = get_or_create_preferences(db)
    pref.default_medium = payload.defaultMedium.value
    db.commit()
    db.refresh(pref)

    return {
        "defaultMedium": pref.default_medium,
        "lastFilmPreset": pref.last_film_preset,
    }


@app.get("/v1/albums/{album_id}/recommendations", response_model=RecommendationsOut)
def recommendations(album_id: str, limit: int = 10, db: Session = Depends(get_db)):
    album = db.get(Album, album_id)
    if not album:
        raise HTTPException(status_code=404, detail="album not found")

    images = db.scalars(
        select(ImageAsset)
        .where(ImageAsset.album_id == album_id)
        .where(ImageAsset.process_status == ProcessStatus.DONE.value)
        .where(ImageAsset.deleted_at.is_(None))
        .order_by(ImageAsset.created_at.desc())
    ).all()

    anchor_id, recs = recommend_images(images, limit=min(max(limit, 1), 30))

    return {
        "albumId": album.id,
        "anchorImageId": anchor_id,
        "recommendations": recs,
    }


@app.post("/v1/images/{image_id}/frame", response_model=ImageOut)
def set_frame(image_id: str, payload: SetFrameIn, db: Session = Depends(get_db)):
    image = db.get(ImageAsset, image_id)
    if not image or image.deleted_at is not None:
        raise HTTPException(status_code=404, detail="image not found")

    image.frame_style = payload.frameStyle.value
    if payload.frameStyle.value != FrameStyle.NONE.value:
        image.filter_preset = filter_for_frame(payload.frameStyle.value)
        image.frame_applied_at = datetime.utcnow()
    else:
        image.frame_applied_at = None
    image.process_status = ProcessStatus.QUEUED.value
    db.commit()

    _enqueue_processing(image.id)
    db.refresh(image)
    return image_to_dict(image)


@app.post("/v1/albums/{album_id}/style:relock", response_model=AlbumOut)
def relock_style(album_id: str, payload: StyleRelockIn, db: Session = Depends(get_db)):
    album = db.get(Album, album_id)
    if not album:
        raise HTTPException(status_code=404, detail="album not found")

    sample_paths: list[str] = []
    if payload.sampleImageIds:
        samples = db.scalars(
            select(ImageAsset)
            .where(ImageAsset.album_id == album_id)
            .where(ImageAsset.id.in_(payload.sampleImageIds))
            .where(ImageAsset.deleted_at.is_(None))
        ).all()
        sample_paths = [
            str(storage_service.resolve_media_path(sample.original_url_local))
            for sample in samples
            if sample.original_url_local
        ]

    suggestion = ai_service.suggest_album_style(album.theme, sample_paths)
    album.style_preset = suggestion["preset"]
    album.style_params = json.dumps(suggestion["params"], ensure_ascii=False)
    album.style_source = suggestion["source"]

    images = db.scalars(
        select(ImageAsset)
        .where(ImageAsset.album_id == album_id)
        .where(ImageAsset.deleted_at.is_(None))
    ).all()
    default_frame = default_frame_for_filter(album.style_preset)
    for image in images:
        image.filter_preset = album.style_preset
        image.frame_style = default_frame
        image.process_status = ProcessStatus.QUEUED.value

    db.commit()

    for image in images:
        _enqueue_processing(image.id)

    db.refresh(album)
    return album_to_dict(album)


@app.get("/v1/health/ai", response_model=AIHealthOut)
def ai_health():
    return ai_service.health()


def _to_batch_dict(batch: ProcessBatch) -> dict:
    return {
        "id": batch.id,
        "mediumType": batch.medium_type,
        "rollType": batch.roll_type,
        "totalFrames": int(batch.total_frames or 0),
        "doneFrames": int(batch.done_frames or 0),
        "failedFrames": int(batch.failed_frames or 0),
        "status": batch.status,
        "activeStage": batch.active_stage or BatchActiveStage.QUEUED.value,
        "progress": max(0.0, min(float(batch.progress or 0.0), 1.0)),
        "createdAt": batch.created_at,
    }


def _resolve_home_board(db: Session, board_id: str | None) -> Album:
    if board_id:
        board = db.get(Album, board_id)
        if not board:
            raise HTTPException(status_code=404, detail="board not found")
        return board
    return _ensure_home_board(db)


def _render_image_for_medium(
    image: ImageAsset,
    medium_type: str,
    default_params: dict,
    *,
    db: Session | None = None,
    batch: ProcessBatch | None = None,
) -> bool:
    image.medium = medium_type
    image.process_status = ProcessStatus.QUEUED.value
    if medium_type == MediumType.FILM.value:
        image.film_preset = str(default_params.get("filmPreset") or "kodak_gold_200")
    result = process_image_asset(image.id)
    if not result.get("ok"):
        return False
    if medium_type == MediumType.FILM.value:
        if batch and db:
            batch.active_stage = BatchActiveStage.SCANNING.value
            db.commit()
        intensity = float(default_params.get("intensity") or 1.0)
        darkroom_result = apply_darkroom_to_image(
            image_id=image.id,
            film_preset=image.film_preset or "kodak_gold_200",
            intensity=max(0.1, min(intensity, 2.0)),
        )
        ok = bool(darkroom_result.get("ok"))
    else:
        ok = True

    if ok and batch and db and image.frame_style != FrameStyle.NONE.value:
        batch.active_stage = BatchActiveStage.FRAMING.value
        db.commit()

    return ok


@app.get("/v1/home/boards", response_model=HomeBoardsOut)
def home_boards(db: Session = Depends(get_db)):
    boards = db.scalars(_home_boards_query()).all()
    if not boards:
        boards = [_ensure_home_board(db)]
    return {"boards": [album_to_dict(board) for board in boards]}


@app.get("/v1/home/boards/{board_id}", response_model=HomeBoardOut)
def home_board_detail(board_id: str, db: Session = Depends(get_db)):
    board = db.get(Album, board_id)
    if not board:
        raise HTTPException(status_code=404, detail="board not found")
    refresh_album_stats(db, board.id)
    db.commit()
    db.refresh(board)
    items = db.scalars(
        select(ImageAsset)
        .where(ImageAsset.board_id == board.id)
        .where(ImageAsset.home_state == HomeState.PLACED_SUCCESS.value)
        .where(ImageAsset.deleted_at.is_(None))
        .order_by(ImageAsset.layout_z.asc(), ImageAsset.created_at.asc())
    ).all()
    return {
        "board": album_to_dict(board),
        "items": [image_to_dict(item) for item in items],
        "total": len(items),
    }


@app.get("/v1/home/dock", response_model=HomeDockOut)
def home_dock(boardId: str | None = Query(default=None), db: Session = Depends(get_db)):
    if boardId:
        _resolve_home_board(db, boardId)
    items = db.scalars(
        select(ImageAsset)
        .where(ImageAsset.home_state == HomeState.READY_IN_DOCK.value)
        .where(ImageAsset.process_status == ProcessStatus.DONE.value)
        .where(ImageAsset.deleted_at.is_(None))
        .order_by(ImageAsset.created_at.desc())
    ).all()
    return {
        "boardId": boardId,
        "items": [image_to_dict(item) for item in items],
        "total": len(items),
    }


@app.post("/v1/home/boards/{board_id}/paste", response_model=ImageOut)
def home_paste(board_id: str, payload: HomePasteIn, db: Session = Depends(get_db)):
    board = _resolve_home_board(db, board_id)
    image = db.get(ImageAsset, payload.imageId)
    if not image or image.deleted_at is not None:
        raise HTTPException(status_code=404, detail="image not found")
    if image.home_state != HomeState.READY_IN_DOCK.value:
        raise HTTPException(status_code=400, detail="image is not ready in dock")
    if image.process_status != ProcessStatus.DONE.value:
        raise HTTPException(status_code=400, detail="image is not processed")

    max_z = db.scalar(
        select(func.max(ImageAsset.layout_z))
        .where(ImageAsset.board_id == board.id)
        .where(ImageAsset.home_state == HomeState.PLACED_SUCCESS.value)
        .where(ImageAsset.deleted_at.is_(None))
    )
    image.board_id = board.id
    image.home_state = HomeState.PLACED_SUCCESS.value
    image.placed_at = datetime.utcnow()
    image.recycled_at = None
    image.layout_x = payload.x
    image.layout_y = payload.y
    image.layout_rotation = payload.rotation
    image.layout_z = int(max_z or 0) + 1
    db.commit()
    db.refresh(image)
    return image_to_dict(image)


@app.patch("/v1/home/boards/{board_id}/placements/{image_id}", response_model=ImageOut)
def home_update_placement(
    board_id: str,
    image_id: str,
    payload: HomePlacementUpdateIn,
    db: Session = Depends(get_db),
):
    _resolve_home_board(db, board_id)
    image = db.get(ImageAsset, image_id)
    if not image or image.deleted_at is not None:
        raise HTTPException(status_code=404, detail="image not found")
    if image.home_state != HomeState.PLACED_SUCCESS.value or image.board_id != board_id:
        raise HTTPException(status_code=400, detail="image is not placed on this board")
    image.layout_x = payload.x
    image.layout_y = payload.y
    image.layout_rotation = payload.rotation
    db.commit()
    db.refresh(image)
    return image_to_dict(image)


@app.post("/v1/home/boards/{board_id}/remove", response_model=ActionResultOut)
def home_remove(board_id: str, payload: HomeRemoveIn, db: Session = Depends(get_db)):
    _resolve_home_board(db, board_id)
    image = db.get(ImageAsset, payload.imageId)
    if not image or image.deleted_at is not None:
        raise HTTPException(status_code=404, detail="image not found")
    if image.board_id != board_id or image.home_state != HomeState.PLACED_SUCCESS.value:
        raise HTTPException(status_code=400, detail="image is not on this board")

    image.home_state = HomeState.RECYCLED.value
    image.recycled_at = datetime.utcnow()
    image.placed_at = None
    image.board_id = None
    db.commit()
    return {"affected": 1, "details": "moved to recycle"}


@app.post("/v1/studio/uploads", response_model=StudioUploadOut)
async def studio_uploads(
    files: list[UploadFile] = File(...),
    boardId: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    board = _resolve_home_board(db, boardId)
    existing_count = db.scalar(
        select(func.count(ImageAsset.id)).where(ImageAsset.deleted_at.is_(None))
    ) or 0
    if existing_count + len(files) > MAX_IMAGES_PER_ALBUM * 4:
        raise HTTPException(status_code=400, detail="library image limit reached")

    created: list[ImageAsset] = []
    for file in files:
        raw = await file.read()
        _validate_file(file, raw)

        image_id = str(uuid.uuid4())
        suffix = Path(file.filename or "upload.jpg").suffix.lower() or ".jpg"
        relative_path = f"uploads/{board.id}/{image_id}{suffix}"
        local_url, object_url, degraded = storage_service.dual_write(
            relative_path=relative_path,
            object_key=relative_path,
            data=raw,
            content_type=file.content_type or "application/octet-stream",
        )
        image = ImageAsset(
            id=image_id,
            album_id=board.id,
            original_url_local=local_url,
            original_url_object=object_url,
            original_object_key=relative_path,
            rendered_url_local="",
            rendered_url_object="",
            rendered_object_key="",
            frame_style=FrameStyle.NONE.value,
            filter_preset="polaroid_fade",
            medium=MediumType.POLAROID.value,
            develop_stage=DevelopStage.QUEUED.value,
            develop_pipeline="polaroid_reveal",
            ai_tags="[]",
            ai_category="unknown",
            process_status=ProcessStatus.QUEUED.value,
            degraded=degraded,
            home_state=HomeState.PROCESSING.value,
            board_id=None,
        )
        db.add(image)
        created.append(image)
    db.commit()
    for image in created:
        db.refresh(image)
    return {"boardId": board.id, "items": [image_to_dict(item) for item in created]}


@app.get("/v1/studio/library", response_model=StudioLibraryOut)
def studio_library(
    state: HomeState | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = select(ImageAsset).where(ImageAsset.deleted_at.is_(None))
    if state is not None:
        query = query.where(ImageAsset.home_state == state.value)
    items = db.scalars(query.order_by(ImageAsset.created_at.desc())).all()
    return {
        "state": state.value if state else None,
        "items": [image_to_dict(item) for item in items],
        "total": len(items),
    }


@app.post("/v1/studio/process-batches", response_model=ProcessBatchOut)
def studio_process_batches(payload: StudioProcessBatchIn, db: Session = Depends(get_db)):
    images = db.scalars(
        select(ImageAsset)
        .where(ImageAsset.id.in_(payload.imageIds))
        .where(ImageAsset.deleted_at.is_(None))
    ).all()
    if not images:
        raise HTTPException(status_code=404, detail="no images found")

    total_frames = len(images)
    if payload.rollType is not None:
        roll_key = payload.rollType.value
        total_frames = max(total_frames, DEFAULT_ROLL_FRAME_COUNT.get(roll_key, len(images)))

    batch = ProcessBatch(
        id=str(uuid.uuid4()),
        medium_type=payload.mediumType.value,
        roll_type=payload.rollType.value if payload.rollType else None,
        total_frames=total_frames,
        done_frames=0,
        failed_frames=0,
        status=BatchStatus.PROCESSING.value,
        active_stage=BatchActiveStage.DEVELOPING.value,
        progress=0.0,
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)

    default_params = payload.defaultParams or {}
    # Keep request/body forward-compatible for animation orchestration.
    _ = payload.animationProfile
    frame_style = str(default_params.get("frameStyle") or FrameStyle.NONE.value)
    if frame_style not in {
        FrameStyle.NONE.value,
        FrameStyle.POLAROID.value,
        FrameStyle.KODAK_FILM.value,
        FrameStyle.OIL_PAINT.value,
    }:
        frame_style = FrameStyle.NONE.value
    roll_cycle = DEFAULT_ROLL_FRAME_COUNT.get(batch.roll_type or "", len(images))

    done = 0
    failed = 0
    processed_count = 0
    for index, image in enumerate(images):
        batch.active_stage = BatchActiveStage.DEVELOPING.value
        db.commit()
        image.home_state = HomeState.PROCESSING.value
        image.board_id = None
        image.recycled_at = None
        image.placed_at = None
        image.process_batch_id = batch.id
        image.medium = payload.mediumType.value
        image.roll_type = batch.roll_type
        image.roll_frame_index = (index % max(roll_cycle, 1)) + 1
        image.frame_style = frame_style
        image.frame_applied_at = (
            datetime.utcnow() if frame_style != FrameStyle.NONE.value else None
        )
        if payload.mediumType.value == MediumType.POLAROID.value:
            image.filter_preset = "polaroid_fade"
        else:
            image.filter_preset = "kodak_2383"
            image.film_preset = str(default_params.get("filmPreset") or "kodak_gold_200")
    db.commit()

    for image in images:
        ok = _render_image_for_medium(
            image,
            payload.mediumType.value,
            default_params,
            db=db,
            batch=batch,
        )
        db.refresh(image)
        if ok and image.process_status == ProcessStatus.DONE.value:
            image.home_state = HomeState.READY_IN_DOCK.value
            done += 1
        else:
            image.home_state = HomeState.PROCESSING.value
            failed += 1
        processed_count += 1
        batch.progress = max(0.0, min(processed_count / max(len(images), 1), 1.0))
        db.commit()

    batch.done_frames = done
    batch.failed_frames = failed
    batch.status = (
        BatchStatus.DONE.value if failed == 0 else BatchStatus.FAILED.value
    )
    batch.active_stage = (
        BatchActiveStage.DONE.value
        if failed == 0
        else BatchActiveStage.FAILED.value
    )
    batch.progress = 1.0
    db.commit()
    db.refresh(batch)
    return _to_batch_dict(batch)


@app.get("/v1/studio/process-batches/{batch_id}", response_model=ProcessBatchOut)
def studio_get_batch(batch_id: str, db: Session = Depends(get_db)):
    batch = db.get(ProcessBatch, batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail="batch not found")
    return _to_batch_dict(batch)


@app.post("/v1/studio/images/{image_id}/reprocess", response_model=ImageOut)
def studio_reprocess_image(
    image_id: str, payload: StudioReprocessIn, db: Session = Depends(get_db)
):
    image = db.get(ImageAsset, image_id)
    if not image or image.deleted_at is not None:
        raise HTTPException(status_code=404, detail="image not found")
    image.home_state = HomeState.PROCESSING.value
    db.commit()
    _render_image_for_medium(image, image.medium, payload.params or {})
    db.refresh(image)
    if image.process_status == ProcessStatus.DONE.value and image.home_state not in {
        HomeState.PLACED_SUCCESS.value,
        HomeState.RECYCLED.value,
    }:
        image.home_state = HomeState.READY_IN_DOCK.value
        db.commit()
        db.refresh(image)
    return image_to_dict(image)


@app.post("/v1/studio/images/{image_id}/frame", response_model=ImageOut)
def studio_set_frame(
    image_id: str, payload: StudioFrameIn, db: Session = Depends(get_db)
):
    image = db.get(ImageAsset, image_id)
    if not image or image.deleted_at is not None:
        raise HTTPException(status_code=404, detail="image not found")

    frame_style = payload.frameStyle.strip().lower()
    if frame_style not in {
        FrameStyle.NONE.value,
        FrameStyle.POLAROID.value,
        FrameStyle.KODAK_FILM.value,
        FrameStyle.OIL_PAINT.value,
    }:
        raise HTTPException(status_code=400, detail="invalid frame style")
    image.frame_style = frame_style
    image.frame_applied_at = (
        datetime.utcnow() if frame_style != FrameStyle.NONE.value else None
    )
    db.commit()

    if image.medium == MediumType.FILM.value:
        result = apply_darkroom_to_image(
            image_id=image.id,
            film_preset=image.film_preset or "kodak_gold_200",
            intensity=1.0,
        )
        if not result.get("ok"):
            raise HTTPException(status_code=500, detail=result.get("error", "frame apply failed"))
    else:
        result = process_image_asset(image.id)
        if not result.get("ok"):
            raise HTTPException(status_code=500, detail=result.get("error", "frame apply failed"))

    db.refresh(image)
    if image.home_state not in {
        HomeState.PLACED_SUCCESS.value,
        HomeState.RECYCLED.value,
    }:
        image.home_state = HomeState.READY_IN_DOCK.value
        db.commit()
        db.refresh(image)
    return image_to_dict(image)


@app.post("/v1/studio/images:batch-frame", response_model=ActionResultWithIdsOut)
def studio_batch_set_frame(payload: StudioBatchFrameIn, db: Session = Depends(get_db)):
    affected = 0
    updated_ids: list[str] = []
    for image_id in payload.imageIds:
        image = db.get(ImageAsset, image_id)
        if not image or image.deleted_at is not None:
            continue
        frame_style = payload.frameStyle.strip().lower()
        if frame_style not in {
            FrameStyle.NONE.value,
            FrameStyle.POLAROID.value,
            FrameStyle.KODAK_FILM.value,
            FrameStyle.OIL_PAINT.value,
        }:
            raise HTTPException(status_code=400, detail="invalid frame style")
        image.frame_style = frame_style
        image.frame_applied_at = (
            datetime.utcnow() if frame_style != FrameStyle.NONE.value else None
        )
        db.commit()
        if image.medium == MediumType.FILM.value:
            apply_darkroom_to_image(
                image_id=image.id,
                film_preset=image.film_preset or "kodak_gold_200",
                intensity=1.0,
            )
        else:
            process_image_asset(image.id)
        db.refresh(image)
        if image.home_state not in {
            HomeState.PLACED_SUCCESS.value,
            HomeState.RECYCLED.value,
        }:
            image.home_state = HomeState.READY_IN_DOCK.value
            db.commit()
        affected += 1
        updated_ids.append(image.id)
    return {"affected": affected, "details": "frames updated", "ids": updated_ids}


@app.get("/v1/studio/recycle", response_model=StudioLibraryOut)
def studio_recycle(db: Session = Depends(get_db)):
    items = db.scalars(
        select(ImageAsset)
        .where(ImageAsset.home_state == HomeState.RECYCLED.value)
        .where(ImageAsset.deleted_at.is_(None))
        .order_by(ImageAsset.recycled_at.desc(), ImageAsset.created_at.desc())
    ).all()
    return {
        "state": HomeState.RECYCLED.value,
        "items": [image_to_dict(item) for item in items],
        "total": len(items),
    }


@app.post("/v1/studio/recycle/{image_id}/restore-to-dock", response_model=ImageOut)
def studio_restore_to_dock(image_id: str, db: Session = Depends(get_db)):
    image = db.get(ImageAsset, image_id)
    if not image or image.deleted_at is not None:
        raise HTTPException(status_code=404, detail="image not found")
    if image.home_state != HomeState.RECYCLED.value:
        raise HTTPException(status_code=400, detail="image is not recycled")
    image.home_state = HomeState.READY_IN_DOCK.value
    image.recycled_at = None
    image.board_id = None
    db.commit()
    db.refresh(image)
    return image_to_dict(image)


@app.delete("/v1/studio/recycle/{image_id}", response_model=ActionResultOut)
def studio_delete_recycle(image_id: str, db: Session = Depends(get_db)):
    image = db.get(ImageAsset, image_id)
    if not image:
        raise HTTPException(status_code=404, detail="image not found")
    image.deleted_at = datetime.utcnow()
    db.commit()
    return {"affected": 1, "details": "deleted from recycle"}
