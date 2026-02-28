from __future__ import annotations

from io import BytesIO

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from app.constants import FilterPreset, FrameStyle


def _as_rgb(image: Image.Image) -> Image.Image:
    if image.mode != "RGB":
        return image.convert("RGB")
    return image


def _film_grain(image: Image.Image, amount: float) -> Image.Image:
    if amount <= 0:
        return image

    arr = np.array(image).astype(np.int16)
    noise = np.random.normal(0, amount * 255, arr.shape).astype(np.int16)
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def apply_filter_preset(image: Image.Image, preset: str, params: dict) -> Image.Image:
    image = _as_rgb(image)

    if preset == FilterPreset.KODAK_2383.value:
        warmth = float(params.get("warmth", 1.12))
        grain = float(params.get("grain", 0.08))
        vivid = ImageEnhance.Color(image).enhance(1.14)
        warm = ImageEnhance.Brightness(vivid).enhance(1.02)
        warm_arr = np.array(warm).astype(np.float32)
        warm_arr[..., 0] *= warmth
        warm_arr[..., 2] *= 0.95
        warm_arr = np.clip(warm_arr, 0, 255).astype(np.uint8)
        out = Image.fromarray(warm_arr, mode="RGB")
        out = _film_grain(out, grain)
        return out

    if preset == FilterPreset.POLAROID_FADE.value:
        fade = float(params.get("fade", 0.16))
        contrast = float(params.get("contrast", 0.88))
        saturation = float(params.get("saturation", 0.85))
        out = ImageEnhance.Contrast(image).enhance(contrast)
        out = ImageEnhance.Color(out).enhance(saturation)
        out = ImageEnhance.Brightness(out).enhance(1.04)
        overlay = Image.new("RGB", out.size, (245, 235, 220))
        return Image.blend(out, overlay, min(max(fade, 0.0), 0.35))

    if preset == FilterPreset.OIL_CANVAS.value:
        texture = float(params.get("texture", 0.2))
        detail = float(params.get("detail", 0.9))
        out = image.filter(ImageFilter.ModeFilter(size=5))
        out = out.filter(ImageFilter.DETAIL)
        out = ImageEnhance.Sharpness(out).enhance(1.2 * detail)
        out = ImageEnhance.Color(out).enhance(1.08)
        out = _film_grain(out, texture * 0.5)
        return out

    return image


def apply_frame(image: Image.Image, frame_style: str) -> Image.Image:
    image = _as_rgb(image)

    if frame_style == FrameStyle.KODAK_FILM.value:
        framed = ImageOps.expand(image, border=24, fill="black")
        return ImageOps.expand(framed, border=2, fill="#2b2b2b")

    if frame_style == FrameStyle.POLAROID.value:
        bordered = ImageOps.expand(image, border=(18, 18, 18, 64), fill="#f6f6ef")
        shadow = ImageOps.expand(bordered, border=2, fill="#dcd8cc")
        return shadow

    if frame_style == FrameStyle.OIL_PAINT.value:
        framed = ImageOps.expand(image, border=30, fill="#8a6b2f")
        return ImageOps.expand(framed, border=6, fill="#4a3414")

    return image


def to_negative(image: Image.Image) -> Image.Image:
    image = _as_rgb(image)
    return ImageOps.invert(image)


def color_vector(image: Image.Image) -> list[float]:
    small = image.resize((16, 16))
    arr = np.array(small).astype(np.float32) / 255.0
    mean = arr.mean(axis=(0, 1)).tolist()
    return [round(float(value), 4) for value in mean[:3]]


def render_pipeline(
    image: Image.Image,
    *,
    filter_preset: str,
    frame_style: str,
    style_params: dict,
    apply_filter: bool = True,
) -> tuple[bytes, list[float], bytes]:
    styled = apply_filter_preset(image, filter_preset, style_params) if apply_filter else _as_rgb(image)
    framed = apply_frame(styled, frame_style)

    vector = color_vector(framed)

    output_buffer = BytesIO()
    framed.save(output_buffer, format="JPEG", quality=92)

    negative = to_negative(image)
    negative_buffer = BytesIO()
    negative.save(negative_buffer, format="JPEG", quality=92)

    return output_buffer.getvalue(), vector, negative_buffer.getvalue()
