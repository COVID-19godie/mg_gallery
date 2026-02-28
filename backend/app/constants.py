from enum import StrEnum


class AlbumTheme(StrEnum):
    PEGBOARD = "pegboard"
    FELTBOARD = "feltboard"
    BOOKSHELF = "bookshelf"


class FrameStyle(StrEnum):
    NONE = "none"
    KODAK_FILM = "kodak_film"
    POLAROID = "polaroid"
    OIL_PAINT = "oil_paint"


class FilterPreset(StrEnum):
    KODAK_2383 = "kodak_2383"
    POLAROID_FADE = "polaroid_fade"
    OIL_CANVAS = "oil_canvas"


class ProcessStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


class HomeState(StrEnum):
    PROCESSING = "processing"
    READY_IN_DOCK = "ready_in_dock"
    PLACED_SUCCESS = "placed_success"
    RECYCLED = "recycled"


class RollType(StrEnum):
    R135_24 = "135_24"
    R135_36 = "135_36"
    R120_645 = "120_645"
    R120_66 = "120_66"
    R120_67 = "120_67"
    R120_69 = "120_69"


class BatchStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


class BatchActiveStage(StrEnum):
    QUEUED = "queued"
    DEVELOPING = "developing"
    SCANNING = "scanning"
    FRAMING = "framing"
    DONE = "done"
    FAILED = "failed"


class MediumType(StrEnum):
    POLAROID = "polaroid"
    FILM = "film"


class DevelopStage(StrEnum):
    QUEUED = "queued"
    INSTANT_DEVELOP = "instant_develop"
    DARKROOM_PENDING = "darkroom_pending"
    DARKROOM_DONE = "darkroom_done"
    FAILED = "failed"


class DevelopPipeline(StrEnum):
    POLAROID_REVEAL = "polaroid_reveal"
    FILM_NEGATIVE_SCAN = "film_negative_scan"


DEFAULT_FILTER_BY_THEME = {
    AlbumTheme.PEGBOARD.value: FilterPreset.KODAK_2383.value,
    AlbumTheme.FELTBOARD.value: FilterPreset.POLAROID_FADE.value,
    AlbumTheme.BOOKSHELF.value: FilterPreset.OIL_CANVAS.value,
}

DEFAULT_FRAME_BY_FILTER = {
    FilterPreset.KODAK_2383.value: FrameStyle.KODAK_FILM.value,
    FilterPreset.POLAROID_FADE.value: FrameStyle.POLAROID.value,
    FilterPreset.OIL_CANVAS.value: FrameStyle.OIL_PAINT.value,
}

FILTER_BY_FRAME = {
    FrameStyle.KODAK_FILM.value: FilterPreset.KODAK_2383.value,
    FrameStyle.POLAROID.value: FilterPreset.POLAROID_FADE.value,
    FrameStyle.OIL_PAINT.value: FilterPreset.OIL_CANVAS.value,
}

DEFAULT_ROLL_FRAME_COUNT = {
    RollType.R135_24.value: 24,
    RollType.R135_36.value: 36,
    RollType.R120_645.value: 16,
    RollType.R120_66.value: 12,
    RollType.R120_67.value: 10,
    RollType.R120_69.value: 8,
}

ALLOWED_UPLOAD_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGES_PER_ALBUM = 300

DEFAULT_MEDIUM = MediumType.POLAROID.value

FILM_PRESETS = {
    "kodak_gold_200": {
        "filter_preset": FilterPreset.KODAK_2383.value,
        "params": {"warmth": 1.2, "grain": 0.11, "vignette": 0.18},
    },
    "fuji_superia_400": {
        "filter_preset": FilterPreset.POLAROID_FADE.value,
        "params": {"fade": 0.12, "contrast": 0.95, "saturation": 1.08},
    },
    "ilford_bw": {
        "filter_preset": FilterPreset.POLAROID_FADE.value,
        "params": {"fade": 0.08, "contrast": 1.1, "saturation": 0.12},
    },
}
