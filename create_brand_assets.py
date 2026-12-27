# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Abdul Rauf
"""Recreate the ScholarMD logo and Windows icon. Requires Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw

DEST = Path(__file__).resolve().parent / "app" / "assets"
DEST.mkdir(parents=True, exist_ok=True)
S = 4
im = Image.new("RGBA", (256*S, 256*S))
d = ImageDraw.Draw(im)
def coords(items):
    return [(round(x*S),round(y*S)) for x,y in items]
def rounded(box, radius, fill):
    d.rounded_rectangle(tuple(round(v*S) for v in box), radius*S, fill=fill)
def polygon(points, fill):
    d.polygon(coords(points), fill=fill)
def line(points, fill, width):
    d.line(coords(points), fill=fill, width=width*S, joint="curve")
# Paper silhouette, folded corner, M for Markdown and a conversion arrow.
rounded((5,5,251,251), 55, "#205D4D")
polygon([(57,43),(153,43),(196,86),(196,213),(57,213)], "#F6FAF7")
polygon([(153,43),(196,86),(153,86)], "#A8D5C2")
# The angular M is designed to remain recognizable at small sizes.
line([(77,158),(77,104),(106,134),(135,104),(135,158)], "#205D4D", 14)
# Down arrow aligned to the M baseline.
line([(166,104),(166,156)], "#205D4D", 13)
line([(149,140),(166,157),(183,140)], "#205D4D", 13)
rounded((78,180,175,188),4,"#A8D5C2")
im.save(DEST / "scholarmd_logo.png")
im.save(DEST / "scholarmd.ico", sizes=[(16,16),(20,20),(24,24),(32,32),(40,40),(48,48),(64,64),(128,128),(256,256)])
