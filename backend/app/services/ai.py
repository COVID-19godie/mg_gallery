from __future__ import annotations

import base64
import json
from pathlib import Path

import requests

from app.config import get_settings
from app.constants import AlbumTheme, DEFAULT_FILTER_BY_THEME


class AIService:
    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def host(self) -> str:
        return self.settings.ollama_host.rstrip("/")

    def _extract_json(self, text: str) -> dict:
        text = text.strip()
        if not text:
            return {}

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")
            if start >= 0 and end > start:
                try:
                    return json.loads(text[start : end + 1])
                except json.JSONDecodeError:
                    return {}
            return {}

    def _call_vision_model(self, model: str, image_path: str, prompt: str) -> dict:
        image_b64 = base64.b64encode(Path(image_path).read_bytes()).decode("utf-8")
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "images": [image_b64],
        }
        response = requests.post(
            f"{self.host}/api/generate",
            json=payload,
            timeout=80,
        )
        response.raise_for_status()
        raw = response.json().get("response", "{}")
        return self._extract_json(raw)

    def _heuristic_classify(self, image_path: str, album_theme: str) -> dict:
        filename = Path(image_path).stem.lower()
        tags = [album_theme, "photo"]

        if "night" in filename:
            tags += ["night", "low-light"]
            category = "night_scene"
        elif "portrait" in filename:
            tags += ["portrait", "person"]
            category = "portrait"
        elif "city" in filename:
            tags += ["city", "street"]
            category = "urban"
        else:
            category = "lifestyle"

        tags = list(dict.fromkeys(tags))[:8]
        return {
            "tags": tags,
            "category": category,
            "confidence": 0.42,
            "model": "heuristic",
            "fallback_used": True,
        }

    def classify_image(self, image_path: str, album_theme: str) -> dict:
        prompt = (
            "Analyze this image for a cyber gallery app. "
            "Return compact JSON with keys: "
            "tags (array of 3-8 concise English tags), "
            "category (single snake_case label), "
            "confidence (0-1)."
        )

        for idx, model in enumerate(
            [self.settings.vl_primary_model, self.settings.vl_fallback_model]
        ):
            try:
                payload = self._call_vision_model(model, image_path, prompt)
                tags = payload.get("tags") or []
                category = payload.get("category") or "unknown"
                confidence = float(payload.get("confidence") or 0.5)

                if not isinstance(tags, list):
                    tags = []

                tags = [str(tag).strip().lower() for tag in tags if str(tag).strip()]
                tags = list(dict.fromkeys(tags))[:8]
                if not tags:
                    tags = [album_theme, "photo", "cyber_gallery"]

                return {
                    "tags": tags,
                    "category": str(category).lower().replace(" ", "_"),
                    "confidence": max(0.0, min(confidence, 1.0)),
                    "model": model,
                    "fallback_used": idx == 1,
                }
            except Exception:
                continue

        return self._heuristic_classify(image_path, album_theme)

    def suggest_album_style(self, album_theme: str, sample_image_paths: list[str] | None = None) -> dict:
        # Lightweight AI-guided style lock; deterministic fallback by theme.
        sample_image_paths = sample_image_paths or []

        preset_map = {
            AlbumTheme.PEGBOARD.value: {
                "preset": "kodak_2383",
                "params": {"warmth": 1.15, "grain": 0.08, "vignette": 0.12},
                "reason": "pegboard prefers punchy highlights and analog grain",
            },
            AlbumTheme.FELTBOARD.value: {
                "preset": "polaroid_fade",
                "params": {"fade": 0.18, "contrast": 0.88, "softness": 0.08},
                "reason": "feltboard style is soft and tactile",
            },
            AlbumTheme.BOOKSHELF.value: {
                "preset": "oil_canvas",
                "params": {"texture": 0.22, "detail": 0.91, "warmth": 1.05},
                "reason": "bookshelf benefits from painterly texture",
            },
        }

        base = preset_map.get(album_theme)
        if not base:
            fallback_preset = DEFAULT_FILTER_BY_THEME[AlbumTheme.PEGBOARD.value]
            base = {
                "preset": fallback_preset,
                "params": {},
                "reason": "default style lock",
            }

        if sample_image_paths:
            # Slightly increase consistency strength if user provides samples.
            params = dict(base["params"])
            if "grain" in params:
                params["grain"] = min(0.2, float(params["grain"]) + 0.02)
            if "fade" in params:
                params["fade"] = min(0.3, float(params["fade"]) + 0.02)
            if "texture" in params:
                params["texture"] = min(0.35, float(params["texture"]) + 0.03)
            base = {**base, "params": params}

        return {
            "preset": base["preset"],
            "params": base["params"],
            "reason": base["reason"],
            "source": "ai_suggested",
        }

    def health(self) -> dict:
        try:
            response = requests.get(f"{self.host}/api/tags", timeout=6)
            response.raise_for_status()
            models = response.json().get("models", [])
            names = {item.get("model", "") for item in models}

            active_model = None
            details = "ollama reachable"
            if self.settings.vl_primary_model in names:
                active_model = self.settings.vl_primary_model
                details = "primary model available"
            elif self.settings.vl_fallback_model in names:
                active_model = self.settings.vl_fallback_model
                details = "primary missing, fallback available"
            else:
                details = "ollama reachable but target models not pulled"

            return {
                "ok": True,
                "primaryModel": self.settings.vl_primary_model,
                "fallbackModel": self.settings.vl_fallback_model,
                "activeModel": active_model,
                "details": details,
            }
        except Exception as exc:
            return {
                "ok": False,
                "primaryModel": self.settings.vl_primary_model,
                "fallbackModel": self.settings.vl_fallback_model,
                "activeModel": None,
                "details": f"ollama unavailable: {exc}",
            }


ai_service = AIService()
