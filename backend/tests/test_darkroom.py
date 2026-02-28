from io import BytesIO

from PIL import Image

from app.services.darkroom import apply_film_simulation, list_film_presets


def _dummy_jpeg() -> bytes:
    image = Image.new("RGB", (64, 64), color=(200, 150, 120))
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def test_darkroom_presets_listed():
    presets = list_film_presets()
    ids = {item["id"] for item in presets}
    assert "kodak_gold_200" in ids
    assert "fuji_superia_400" in ids
    assert "ilford_bw" in ids


def test_apply_film_simulation_fallbacks_to_default():
    rendered, vector, negative, preset, params = apply_film_simulation(
        _dummy_jpeg(),
        film_preset="unknown",
        frame_style="polaroid",
        intensity=1.2,
    )

    assert preset == "kodak_gold_200"
    assert len(rendered) > 0
    assert len(negative) > 0
    assert len(vector) == 3
    assert "warmth" in params
