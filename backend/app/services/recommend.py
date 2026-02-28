from __future__ import annotations

import json
import math
import random
from datetime import datetime, timezone

from app.models import ImageAsset


def _json_list(value: str) -> list:
    try:
        raw = json.loads(value)
        return raw if isinstance(raw, list) else []
    except Exception:
        return []


def semantic_similarity(a: ImageAsset, b: ImageAsset) -> float:
    tags_a = set(_json_list(a.ai_tags))
    tags_b = set(_json_list(b.ai_tags))
    if not tags_a and not tags_b:
        overlap = 0.0
    elif tags_a or tags_b:
        overlap = len(tags_a & tags_b) / max(1, len(tags_a | tags_b))
    else:
        overlap = 0.0

    category_bonus = 0.25 if a.ai_category and a.ai_category == b.ai_category else 0.0
    return min(1.0, overlap + category_bonus)


def color_similarity(a: ImageAsset, b: ImageAsset) -> float:
    vec_a = _json_list(a.color_vector)
    vec_b = _json_list(b.color_vector)
    if len(vec_a) != 3 or len(vec_b) != 3:
        return 0.4

    distance = math.sqrt(sum((float(x) - float(y)) ** 2 for x, y in zip(vec_a, vec_b)))
    normalized = min(1.0, distance / math.sqrt(3))
    return 1.0 - normalized


def freshness_score(image: ImageAsset, now: datetime | None = None) -> float:
    now = now or datetime.now(timezone.utc)
    created = image.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)

    age_hours = max(0.0, (now - created).total_seconds() / 3600)
    return 1.0 / (1.0 + age_hours / 72.0)


def score_candidate(anchor: ImageAsset, candidate: ImageAsset, *, rng: random.Random) -> float:
    semantic = semantic_similarity(anchor, candidate)
    color = color_similarity(anchor, candidate)
    fresh = freshness_score(candidate)
    explore = rng.random()

    return 0.45 * semantic + 0.30 * color + 0.15 * fresh + 0.10 * explore


def recommend_images(
    images: list[ImageAsset],
    *,
    limit: int = 10,
    anchor_id: str | None = None,
    seed: int | None = None,
) -> tuple[str | None, list[dict]]:
    if len(images) <= 1:
        return None, []

    rng = random.Random(seed)
    anchor = next((img for img in images if img.id == anchor_id), None)
    if anchor is None:
        anchor = max(images, key=lambda img: img.created_at)

    scored: list[tuple[ImageAsset, float]] = []
    for candidate in images:
        if candidate.id == anchor.id:
            continue
        score = score_candidate(anchor, candidate, rng=rng)
        scored.append((candidate, score))

    scored.sort(key=lambda pair: pair[1], reverse=True)

    output: list[dict] = []
    recent_categories: list[str] = []
    for candidate, score in scored:
        category = candidate.ai_category or "unknown"
        if recent_categories[-2:] == [category, category]:
            continue

        output.append(
            {
                "imageId": candidate.id,
                "score": round(score, 4),
                "reason": (
                    "high semantic/color alignment with freshness bonus"
                    if category == anchor.ai_category
                    else "diverse pick with style consistency"
                ),
            }
        )
        recent_categories.append(category)

        if len(output) >= limit:
            break

    return anchor.id, output
