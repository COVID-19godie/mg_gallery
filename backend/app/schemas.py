from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.constants import (
    AlbumTheme,
    BatchActiveStage,
    BatchStatus,
    DevelopPipeline,
    DevelopStage,
    FilterPreset,
    FrameStyle,
    HomeState,
    MediumType,
    ProcessStatus,
    RollType,
)


class StyleLock(BaseModel):
    preset: FilterPreset
    params: dict[str, Any]
    lockedAt: datetime
    source: str


class AlbumCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    theme: AlbumTheme


class AlbumUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    theme: AlbumTheme | None = None


class AlbumOut(BaseModel):
    id: str
    name: str
    theme: AlbumTheme
    ceremonyFlow: str
    styleLock: StyleLock
    coverImageId: str | None = None
    imageCount: int = 0
    isHomeBoard: bool = False
    createdAt: datetime


class LayoutItem(BaseModel):
    imageId: str
    x: float
    y: float
    w: float
    h: float
    rotation: float
    z: int


class LayoutRandomizeOut(BaseModel):
    albumId: str
    theme: AlbumTheme
    items: list[LayoutItem]


class ImageOut(BaseModel):
    id: str
    albumId: str
    originalUrlLocal: str
    originalUrlObject: str
    renderedUrlLocal: str
    renderedUrlObject: str
    negativeUrlLocal: str = ""
    negativeUrlObject: str = ""
    frameStyle: FrameStyle
    filterPreset: FilterPreset
    medium: MediumType
    developStage: DevelopStage
    developPipeline: DevelopPipeline = DevelopPipeline.POLAROID_REVEAL
    filmPreset: str | None = None
    homeState: HomeState
    boardId: str | None = None
    frameAppliedAt: datetime | None = None
    processBatchId: str | None = None
    rollType: RollType | None = None
    rollFrameIndex: int | None = None
    placedAt: datetime | None = None
    recycledAt: datetime | None = None
    aiTags: list[str]
    aiCategory: str
    score: float
    processStatus: ProcessStatus
    degraded: bool
    fallbackUsed: bool
    isFavorite: bool
    deletedAt: datetime | None = None
    capturedAt: datetime | None = None
    layout: LayoutItem
    createdAt: datetime


class ImageListOut(BaseModel):
    albumId: str
    items: list[ImageOut]
    total: int


class GlobalImageListOut(BaseModel):
    items: list[ImageOut]
    total: int
    page: int
    size: int


class UploadOut(BaseModel):
    albumId: str
    items: list[ImageOut]


class SetFrameIn(BaseModel):
    frameStyle: FrameStyle


class StyleRelockIn(BaseModel):
    sampleImageIds: list[str] = Field(default_factory=list)


class RecommendationItem(BaseModel):
    imageId: str
    score: float
    reason: str


class RecommendationsOut(BaseModel):
    albumId: str
    anchorImageId: str | None
    recommendations: list[RecommendationItem]


class AIHealthOut(BaseModel):
    ok: bool
    primaryModel: str
    fallbackModel: str
    activeModel: str | None
    details: str


class BatchMoveIn(BaseModel):
    imageIds: list[str] = Field(min_length=1)
    toAlbumId: str


class BatchFavoriteIn(BaseModel):
    imageIds: list[str] = Field(min_length=1)
    favorite: bool


class BatchDeleteIn(BaseModel):
    imageIds: list[str] = Field(min_length=1)
    softDelete: bool = True


class BatchRestoreIn(BaseModel):
    imageIds: list[str] = Field(min_length=1)


class DarkroomApplyIn(BaseModel):
    imageIds: list[str] = Field(min_length=1)
    filmPreset: str
    intensity: float = Field(default=1.0, ge=0.1, le=2.0)


class PreferenceMediumIn(BaseModel):
    defaultMedium: MediumType


class PreferencesOut(BaseModel):
    defaultMedium: MediumType
    lastFilmPreset: str | None


class DarkroomQueueOut(BaseModel):
    items: list[ImageOut]
    total: int


class ActionResultOut(BaseModel):
    affected: int
    details: str


class ActionResultWithIdsOut(ActionResultOut):
    ids: list[str] = Field(default_factory=list)


class HomeBoardsOut(BaseModel):
    boards: list[AlbumOut]


class HomeBoardOut(BaseModel):
    board: AlbumOut
    items: list[ImageOut]
    total: int


class HomeDockOut(BaseModel):
    boardId: str | None = None
    items: list[ImageOut]
    total: int


class HomePasteIn(BaseModel):
    imageId: str
    x: float
    y: float
    rotation: float = 0.0


class HomePlacementUpdateIn(BaseModel):
    x: float
    y: float
    rotation: float = 0.0


class HomeRemoveIn(BaseModel):
    imageId: str


class StudioUploadOut(BaseModel):
    boardId: str
    items: list[ImageOut]


class ProcessBatchOut(BaseModel):
    id: str
    mediumType: MediumType
    rollType: RollType | None = None
    totalFrames: int
    doneFrames: int
    failedFrames: int
    status: BatchStatus
    activeStage: BatchActiveStage = BatchActiveStage.QUEUED
    progress: float = 0.0
    createdAt: datetime


class StudioProcessBatchIn(BaseModel):
    imageIds: list[str] = Field(min_length=1)
    mediumType: MediumType
    rollType: RollType | None = None
    animationProfile: str = "cinematic_fast"
    defaultParams: dict[str, Any] = Field(default_factory=dict)


class StudioReprocessIn(BaseModel):
    params: dict[str, Any] = Field(default_factory=dict)


class StudioFrameIn(BaseModel):
    frameStyle: str


class StudioBatchFrameIn(BaseModel):
    imageIds: list[str] = Field(min_length=1)
    frameStyle: str


class StudioLibraryOut(BaseModel):
    state: HomeState | None = None
    items: list[ImageOut]
    total: int
