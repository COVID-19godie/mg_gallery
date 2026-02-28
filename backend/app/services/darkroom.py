from __future__ import annotations

from io import BytesIO

from PIL import Image

from app.constants import FILM_PRESETS
from app.services.filters import render_pipeline


def list_film_presets() -> list[dict]:
    return [
        {
            "id": preset_id,
            "filterPreset": payload["filter_preset"],
            "params": payload["params"],
        }
        for preset_id, payload in FILM_PRESETS.items()
    ]


def _scaled_params(params: dict, intensity: float) -> dict:
    clamped = max(0.1, min(float(intensity), 2.0))
    scaled: dict[str, float] = {}
    for key, value in params.items():
        if isinstance(value, (int, float)):
            baseline = 1.0 if key in {"warmth", "contrast", "saturation", "detail"} else 0.0
            scaled[key] = round(baseline + (float(value) - baseline) * clamped, 4)
    return scaled


def apply_film_simulation(
    image_bytes: bytes,
    *,
    film_preset: str,
    frame_style: str,
    intensity: float = 1.0,
) -> tuple[bytes, list[float], bytes, str, dict]:
    profile = FILM_PRESETS.get(film_preset)
    if not profile:
        profile = FILM_PRESETS["kodak_gold_200"]
        film_preset = "kodak_gold_200"

    params = _scaled_params(profile["params"], intensity)
    with Image.open(BytesIO(image_bytes)) as image:
        rendered, color_vec, negative = render_pipeline(
            image,
            filter_preset=profile["filter_preset"],
            frame_style=frame_style,
            style_params=params,
            apply_filter=True,
        )

    return rendered, color_vec, negative, film_preset, params
