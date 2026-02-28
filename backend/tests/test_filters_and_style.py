from app.constants import DEFAULT_FRAME_BY_FILTER, FILTER_BY_FRAME, FrameStyle
from app.services.style_lock import inherit_style_for_new_image


def test_frame_filter_mapping_is_reversible():
    for frame, preset in FILTER_BY_FRAME.items():
        back = DEFAULT_FRAME_BY_FILTER[preset]
        back_value = back.value if hasattr(back, "value") else str(back)
        frame_value = frame.value if hasattr(frame, "value") else str(frame)
        assert back_value == frame_value


def test_style_lock_inheritance_default_theme_mapping():
    preset, frame = inherit_style_for_new_image("pegboard", None)
    assert preset == "kodak_2383"
    assert frame == FrameStyle.KODAK_FILM.value


def test_style_lock_inheritance_respects_album_preset():
    preset, frame = inherit_style_for_new_image("feltboard", "polaroid_fade")
    assert preset == "polaroid_fade"
    assert frame == FrameStyle.POLAROID.value
