#!/usr/bin/env python3
"""Draw the catalog icon as a 64 px PNG: shaded mountain ridges over a dark ground.

No third-party logo. stac-js rejects SVG icons, hence PNG.

    python3 tools/icon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "catalog" / "_assets" / "icon.png"
S = 256  # drawn at 4x, saved at 64 px
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([0, 0, S - 1, S - 1], radius=48, fill="#00224e")
# Two ridges, each with a lit and a shaded face, in the overview's ramp.
for peak, base, lit, dark in (((96, 70), 200, "#bcaf6f", "#7c7b78"),
                              ((170, 104), 200, "#fdea45", "#bcaf6f")):
    px, py = peak
    d.polygon([(px - 90, base), (px, py), (px, base)], fill=lit)
    d.polygon([(px, py), (px + 80, base), (px, base)], fill=dark)
d.rectangle([28, 200, S - 29, 214], fill="#414d6b")
img.resize((64, 64), Image.LANCZOS).save(OUT)
print(OUT)
