import json
import random
from datetime import datetime, timedelta
from types import SimpleNamespace

from app.services.recommend import recommend_images, score_candidate


def _img(id_: str, tags: list[str], category: str, vec: list[float], hours_ago: int):
    return SimpleNamespace(
        id=id_,
        ai_tags=json.dumps(tags),
        ai_category=category,
        color_vector=json.dumps(vec),
        created_at=datetime.utcnow() - timedelta(hours=hours_ago),
    )


def test_score_prefers_semantic_and_color_alignment():
    anchor = _img("a", ["city", "night"], "urban", [0.6, 0.4, 0.2], 1)
    similar = _img("b", ["city", "night"], "urban", [0.62, 0.41, 0.21], 2)
    far = _img("c", ["portrait"], "person", [0.1, 0.8, 0.9], 2)

    rng = random.Random(7)
    sim_score = score_candidate(anchor, similar, rng=rng)
    far_score = score_candidate(anchor, far, rng=rng)
    assert sim_score > far_score


def test_recommend_returns_anchor_and_limited_items():
    images = [
        _img("a", ["city"], "urban", [0.6, 0.4, 0.2], 1),
        _img("b", ["city", "night"], "urban", [0.61, 0.43, 0.24], 2),
        _img("c", ["portrait"], "person", [0.2, 0.7, 0.8], 3),
    ]

    anchor_id, recs = recommend_images(images, limit=1, seed=2)
    assert anchor_id in {"a", "b", "c"}
    assert len(recs) == 1
    assert recs[0]["imageId"] != anchor_id
