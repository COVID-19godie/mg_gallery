from __future__ import annotations

import random

from app.constants import AlbumTheme


def randomize_layout(
    *,
    image_ids: list[str],
    theme: str,
    canvas_w: int = 1600,
    canvas_h: int = 1000,
    seed: int | None = None,
) -> list[dict]:
    rng = random.Random(seed)
    items: list[dict] = []

    if theme == AlbumTheme.PEGBOARD.value:
        gap = 120
        cols = max(1, canvas_w // gap)
        for idx, image_id in enumerate(image_ids):
            row = idx // cols
            col = idx % cols
            x = 40 + col * gap + rng.uniform(-12, 12)
            y = 40 + row * gap + rng.uniform(-8, 8)
            items.append(
                {
                    "imageId": image_id,
                    "x": x,
                    "y": y,
                    "w": 180,
                    "h": 180,
                    "rotation": rng.uniform(-3.5, 3.5),
                    "z": idx + 1,
                }
            )
    elif theme == AlbumTheme.FELTBOARD.value:
        for idx, image_id in enumerate(image_ids):
            items.append(
                {
                    "imageId": image_id,
                    "x": rng.uniform(30, canvas_w - 260),
                    "y": rng.uniform(30, canvas_h - 260),
                    "w": rng.uniform(170, 240),
                    "h": rng.uniform(170, 240),
                    "rotation": rng.uniform(-8.5, 8.5),
                    "z": idx + 1,
                }
            )
    else:
        # bookshelf
        row_h = 260
        shelf_padding = 24
        per_row = max(1, canvas_w // 240)
        for idx, image_id in enumerate(image_ids):
            row = idx // per_row
            col = idx % per_row
            base_y = 40 + row * row_h
            x = 30 + col * 235 + rng.uniform(-6, 6)
            y = base_y + rng.uniform(0, shelf_padding)
            items.append(
                {
                    "imageId": image_id,
                    "x": x,
                    "y": y,
                    "w": 210,
                    "h": 210,
                    "rotation": rng.uniform(-1.2, 1.2),
                    "z": row * 100 + col,
                }
            )

    return items
