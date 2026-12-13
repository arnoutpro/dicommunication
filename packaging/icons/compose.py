"""Compose the app icon designs from the vector "A" (arnoutpro-a.svg).

Flat and white: the multicolour A, in its own colours, on a white tile. No glow,
no shadow, no gradient. Run this after changing arnoutpro-a.svg or the layout
below, then render.py for the .ico / .icns / .png files. Writes, next to this file:
  icon-macos.svg       1024 canvas, Apple's 824 px rounded tile, hairline edge
  icon-windows.svg     1024 canvas, fuller rounded tile (48 px and up), hairline edge
  icon-small.svg       for 16-32 px: tile edge to edge, a heavier edge so it reads
  icon-flat-white.svg  a plain white square with no rounding: the ZimaOS / CasaOS dashboard icon
"""

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
A_SVG = (HERE / "arnoutpro-a.svg").read_text()

# The A's artwork on its 512 canvas: the clip outline and the two band layers.
A_DEFS = re.search(r"<defs>(.*?)</defs>", A_SVG, re.S).group(1).strip()
A_BODY = re.search(r'(<g clip-path="url\(#arnoutpro-a\)">.*</g>)\s*</svg>', A_SVG, re.S).group(1)
A_OUTLINE = re.search(r'<clipPath id="arnoutpro-a"><path fill-rule="evenodd" d="([^"]+)"', A_SVG).group(1)

# The A's ink box on the 512 canvas (from the traced outline).
nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", A_OUTLINE)]
xs, ys = nums[0::2], nums[1::2]
A_BOX = (min(xs), min(ys), max(xs), max(ys))

EDGE = "#000000"  # the hairline; drawn at a low opacity so a white tile still shows on a white Dock or window


def placed_a(cx: float, cy: float, width: float) -> str:
    """The A scaled to `width` px wide and centred on (cx, cy)."""
    x0, y0, x1, y1 = A_BOX
    s = width / (x1 - x0)
    tx = cx - s * (x0 + x1) / 2
    ty = cy - s * (y0 + y1) / 2
    return f'<g transform="translate({tx:.2f} {ty:.2f}) scale({s:.5f})">{A_BODY}</g>'


def icon(*, tile: float, radius: float, a_width: float, edge: float = 0, edge_opacity: float = 0.12) -> str:
    """One icon on a 1024 canvas: a white tile (rounded unless radius is 0), the A on top."""
    x = (1024 - tile) / 2
    border = ""
    if edge:
        inset = edge / 2
        border = (f'  <rect x="{x + inset}" y="{x + inset}" width="{tile - edge}" height="{tile - edge}" '
                  f'rx="{max(radius - inset, 0)}" fill="none" stroke="{EDGE}" stroke-opacity="{edge_opacity}" stroke-width="{edge}"/>\n')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
  <title>Dicommunication</title>
  <defs>
    {A_DEFS}
  </defs>
  <rect x="{x}" y="{x}" width="{tile}" height="{tile}" rx="{radius}" fill="#ffffff"/>
{border}  {placed_a(512, 512, a_width)}
</svg>
"""


DESIGNS = {
    # macOS: Apple's grid, a 824 px tile centred in 1024.
    "icon-macos.svg": icon(tile=824, radius=185, a_width=650, edge=3),
    # Windows (48 px and up): icons fill more of their square.
    "icon-windows.svg": icon(tile=940, radius=170, a_width=770, edge=3),
    # 16-32 px: no room for a hairline; the tile edge to edge with a heavier edge, the A as large as possible.
    "icon-small.svg": icon(tile=1000, radius=180, a_width=880, edge=30, edge_opacity=0.28),
    # ZimaOS / CasaOS: a plain white square (the dashboard rounds it itself), the A filling it.
    "icon-flat-white.svg": icon(tile=1024, radius=0, a_width=885),
}

if __name__ == "__main__":
    for name, svg in DESIGNS.items():
        (HERE / name).write_text(svg)
        print("wrote", name, len(svg), "bytes")
