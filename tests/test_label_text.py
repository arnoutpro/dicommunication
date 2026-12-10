from __future__ import annotations

import numpy as np

from app.tools.label_text import draw_label


def _box(dtype=np.uint8, shape=(100, 300)):
    return np.zeros(shape, dtype=dtype)


def test_label_is_anti_aliased_and_stays_inside_the_box() -> None:
    array = _box()
    assert draw_label(array, "Redacted", 20, 20, 280, 80, 255)
    inside = array[20:80, 20:280]
    assert (inside == 255).any()
    assert ((inside > 0) & (inside < 255)).any()  # smooth edges, not a hard on/off
    assert not array[:20].any() and not array[80:].any()
    assert not array[:, :20].any() and not array[:, 280:].any()


def test_label_keeps_lower_case_and_other_characters() -> None:
    upper, mixed = _box(), _box()
    draw_label(upper, "GGG", 0, 0, 300, 100, 255)
    draw_label(mixed, "ggg", 0, 0, 300, 100, 255)
    assert not np.array_equal(upper, mixed)
    accented = _box()
    assert draw_label(accented, "Röntgen Ä", 0, 0, 300, 100, 255) and accented.any()


def test_label_uses_the_full_range_of_deeper_pixel_data_and_colour() -> None:
    deep = _box(np.uint16)
    draw_label(deep, "Redacted", 0, 0, 300, 100, 4095)
    assert deep.max() == 4095
    colour = np.zeros((100, 300, 3), dtype=np.uint8)
    draw_label(colour, "Redacted", 0, 0, 300, 100, 255, is_color=True)
    assert (colour[..., 0] == colour[..., 1]).all() and (colour[..., 1] == colour[..., 2]).all() and colour.any()


def test_label_is_dropped_when_the_box_is_too_small_or_empty() -> None:
    small = _box(shape=(30, 30))
    assert draw_label(small, "Redacted", 0, 0, 12, 6, 255) and not small.any()
    assert draw_label(small, "   ", 0, 0, 30, 30, 255) and not small.any()
    assert draw_label(small, "X", 5, 5, 5, 5, 255) and not small.any()


def test_label_box_past_the_frame_edge_does_not_fail() -> None:
    array = _box(shape=(40, 60))
    assert draw_label(array, "Redacted", 30, 10, 400, 90, 255)
