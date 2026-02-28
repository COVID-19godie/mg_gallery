from app.services.layout import randomize_layout


def test_layout_randomization_is_stable_with_seed():
    image_ids = [f"img-{i}" for i in range(12)]
    a = randomize_layout(image_ids=image_ids, theme="pegboard", seed=42)
    b = randomize_layout(image_ids=image_ids, theme="pegboard", seed=42)
    assert a == b


def test_bookshelf_layout_keeps_low_rotation():
    image_ids = [f"img-{i}" for i in range(12)]
    items = randomize_layout(image_ids=image_ids, theme="bookshelf", seed=4)
    assert all(abs(item["rotation"]) <= 1.2 for item in items)
