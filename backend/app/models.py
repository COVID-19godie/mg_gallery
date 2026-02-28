from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Album(Base):
    __tablename__ = "albums"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    theme: Mapped[str] = mapped_column(String, nullable=False)
    ceremony_flow: Mapped[str] = mapped_column(String, default="darkroom_develop")
    style_preset: Mapped[str] = mapped_column(String, nullable=False)
    style_params: Mapped[str] = mapped_column(Text, default="{}")
    style_source: Mapped[str] = mapped_column(String, default="ai_suggested")
    cover_image_id: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    image_count: Mapped[int] = mapped_column(default=0)
    is_home_board: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    images: Mapped[list["ImageAsset"]] = relationship(
        back_populates="album", cascade="all, delete-orphan"
    )


class ImageAsset(Base):
    __tablename__ = "image_assets"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    album_id: Mapped[str] = mapped_column(ForeignKey("albums.id"), index=True)

    original_url_local: Mapped[str] = mapped_column(String, nullable=False)
    original_url_object: Mapped[str] = mapped_column(String, default="")
    original_object_key: Mapped[str] = mapped_column(String, default="")

    rendered_url_local: Mapped[str] = mapped_column(String, default="")
    rendered_url_object: Mapped[str] = mapped_column(String, default="")
    rendered_object_key: Mapped[str] = mapped_column(String, default="")
    negative_url_local: Mapped[str] = mapped_column(String, default="")
    negative_url_object: Mapped[str] = mapped_column(String, default="")

    frame_style: Mapped[str] = mapped_column(String, nullable=False)
    filter_preset: Mapped[str] = mapped_column(String, nullable=False)
    medium: Mapped[str] = mapped_column(String, default="polaroid")
    develop_stage: Mapped[str] = mapped_column(String, default="queued")
    develop_pipeline: Mapped[str] = mapped_column(String, default="polaroid_reveal")
    film_preset: Mapped[str] = mapped_column(String, default="")
    frame_applied_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, default=None
    )
    home_state: Mapped[str] = mapped_column(String, default="processing")
    board_id: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    process_batch_id: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    roll_type: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    roll_frame_index: Mapped[int | None] = mapped_column(default=None)
    placed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=None)
    recycled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=None)

    ai_tags: Mapped[str] = mapped_column(Text, default="[]")
    ai_category: Mapped[str] = mapped_column(String, default="unknown")
    ai_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    score: Mapped[float] = mapped_column(Float, default=0.0)

    process_status: Mapped[str] = mapped_column(String, default="queued")
    degraded: Mapped[bool] = mapped_column(Boolean, default=False)
    fallback_used: Mapped[bool] = mapped_column(Boolean, default=False)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=None)
    captured_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=None)

    color_vector: Mapped[str] = mapped_column(Text, default="[]")

    layout_x: Mapped[float] = mapped_column(Float, default=0.0)
    layout_y: Mapped[float] = mapped_column(Float, default=0.0)
    layout_w: Mapped[float] = mapped_column(Float, default=220.0)
    layout_h: Mapped[float] = mapped_column(Float, default=220.0)
    layout_rotation: Mapped[float] = mapped_column(Float, default=0.0)
    layout_z: Mapped[int] = mapped_column(default=1)

    error_message: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    album: Mapped[Album] = relationship(back_populates="images")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    default_medium: Mapped[str] = mapped_column(String, default="polaroid")
    last_film_preset: Mapped[str] = mapped_column(String, default="kodak_gold_200")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class ProcessBatch(Base):
    __tablename__ = "process_batches"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    medium_type: Mapped[str] = mapped_column(String, default="polaroid")
    roll_type: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    total_frames: Mapped[int] = mapped_column(default=0)
    done_frames: Mapped[int] = mapped_column(default=0)
    failed_frames: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(String, default="queued")
    active_stage: Mapped[str] = mapped_column(String, default="queued")
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
