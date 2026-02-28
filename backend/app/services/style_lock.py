from __future__ import annotations

from app.constants import (
    AlbumTheme,
    DEFAULT_FILTER_BY_THEME,
    DEFAULT_FRAME_BY_FILTER,
    FILTER_BY_FRAME,
    FilterPreset,
    FrameStyle,
)


def inherit_style_for_new_image(album_theme: str, album_style_preset: str | None) -> tuple[str, str]:
    theme_key = album_theme
    if theme_key not in DEFAULT_FILTER_BY_THEME:
        try:
            theme_key = AlbumTheme(album_theme).value
        except Exception:
            theme_key = AlbumTheme.PEGBOARD.value

    preset = album_style_preset or DEFAULT_FILTER_BY_THEME[theme_key]
    frame = DEFAULT_FRAME_BY_FILTER[preset]

    return preset, frame


def default_frame_for_filter(filter_preset: str) -> str:
    filter_key = filter_preset
    if filter_key not in DEFAULT_FRAME_BY_FILTER:
        try:
            filter_key = FilterPreset(filter_preset).value
        except Exception:
            filter_key = FilterPreset.KODAK_2383.value

    return DEFAULT_FRAME_BY_FILTER[filter_key]


def filter_for_frame(frame_style: str) -> str:
    frame_key = frame_style
    if frame_key not in FILTER_BY_FRAME:
        try:
            frame_key = FrameStyle(frame_style).value
        except Exception:
            frame_key = FrameStyle.KODAK_FILM.value

    return FILTER_BY_FRAME[frame_key]
