"""Smooth text for the Pixel Redact's optional label, drawn with Pillow's built-in scalable font.

The label is burned into the black box in the brightest value the pixel data supports. It is drawn
anti-aliased in normal upper and lower case (any character the font has), sized to the box. If Pillow or
its font cannot be used, the caller falls back to the plain stroke font in ``stroke_font``.
"""

from __future__ import annotations

import numpy as np

MIN_FONT_PX = 8  # below this the text would be an illegible smear; draw nothing, like the stroke font


def _font(size: int):
    from PIL import ImageFont

    return ImageFont.load_default(size=size)


def _ink_box(font, text: str) -> tuple[int, int, int, int]:
    return font.getbbox(text)


def draw_label(array: np.ndarray, text: str, x0: int, y0: int, x1: int, y1: int, color, is_color: bool = False) -> bool:
    """Burn ``text`` anti-aliased and centred into the box x0,y0,x1,y1 of one 2-D (or 2-D + channel) frame.

    Returns True when this drew the label or deliberately drew nothing (empty text, box too small for a
    legible label). Returns False only when Pillow's font could not be used, so the caller can fall back.
    """
    text = " ".join(text.split())
    width_px, height_px = x1 - x0, y1 - y0
    if not text or width_px <= 0 or height_px <= 0:
        return True
    try:
        from PIL import Image, ImageDraw

        low, high = MIN_FONT_PX, max(MIN_FONT_PX, int(height_px * 0.6))
        best = None
        while low <= high:  # the largest size whose ink fits the box
            mid = (low + high) // 2
            left, top, right, bottom = _ink_box(_font(mid), text)
            if (right - left) <= width_px * 0.9 and (bottom - top) <= height_px * 0.8:
                best, low = mid, mid + 1
            else:
                high = mid - 1
        if best is None:
            return True
        font = _font(best)
        left, top, right, bottom = _ink_box(font, text)
        mask_w, mask_h = right - left, bottom - top
        image = Image.new("L", (mask_w, mask_h), 0)
        ImageDraw.Draw(image).text((-left, -top), text, fill=255, font=font)
    except Exception:  # noqa: BLE001 - no FreeType, or an unusable font: let the caller fall back
        return False
    alpha = np.asarray(image, dtype=np.float32) / 255.0
    ox = x0 + (width_px - mask_w) // 2
    oy = y0 + (height_px - mask_h) // 2
    # Clip to the frame as well as the box, so a box that runs past the edge cannot fail.
    ys, xs = max(oy, 0, y0), max(ox, 0, x0)
    ye, xe = min(oy + mask_h, y1, array.shape[0]), min(ox + mask_w, x1, array.shape[1])
    if ye <= ys or xe <= xs:
        return True
    part = alpha[ys - oy : ye - oy, xs - ox : xe - ox]
    region = array[ys:ye, xs:xe]
    # The box is black, so blending towards ``color`` is just color * alpha.
    value = np.rint(part * float(color)) if np.issubdtype(array.dtype, np.integer) else part * float(color)
    if is_color:
        value = value[..., None]
    region[...] = np.maximum(region, value.astype(array.dtype))
    return True
