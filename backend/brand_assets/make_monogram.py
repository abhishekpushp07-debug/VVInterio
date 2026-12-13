"""Builds the interim VV monogram + wordmark SVGs (all vector paths, no fonts needed). Run: python make_monogram.py"""
import os

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

G = "#C8A66A"
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "fonts", "Cormorant_Garamond_wght_500.ttf")


def V(L, A, R, top=48, bot=162, tk=15, tn=6.5):
    return f"{L-tk/2},{top} {L+tk/2},{top} {A+1.2},{bot-24} {R-tn/2},{top} {R+tn/2},{top} {A+2.6},{bot} {A-2.6},{bot}"


def text_path(text, x, baseline, size, tracking):
    f = TTFont(FONT)
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    k = size / f["head"].unitsPerEm
    pen = SVGPathPen(gs)
    for ch in text:
        if ch == " ":
            x += hmtx["space"][0] * k + tracking
            continue
        g = cmap[ord(ch)]
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x, baseline)))
        x += hmtx[g][0] * k + tracking
    return pen.getCommands(), x - tracking


def build(gap, d=58):
    L1, A1, R1 = 28, 80, 132
    L2, A2, R2 = L1 + d, A1 + d, R1 + d
    cx = (L1 - 7.5 + R2 + 3.25) / 2
    ser = lambda x, w: f'<rect x="{x-w/2}" y="45.5" width="{w}" height="2.6"/>'  # noqa: E731
    vv = (f'<g fill="{G}"><polygon points="{V(L1, A1, R1)}"/>{ser(L1, 30)}{ser(R1, 20)}</g>'
          f'<polygon points="{V(L2, A2, R2)}" fill="{gap}" stroke="{G}" stroke-width="2.2"/>'
          f'<rect x="{L2-15}" y="45.5" width="30" height="2.6" fill="{gap}" stroke="{G}" stroke-width="1.2"/><rect x="{R2-10}" y="45.5" width="20" height="2.6" fill="{gap}" stroke="{G}" stroke-width="1.2"/>')
    mono = (f'<circle cx="{cx}" cy="104" r="98" fill="none" stroke="{G}" stroke-width="1.8"/><circle cx="{cx}" cy="104" r="92" fill="none" stroke="{G}" stroke-width="0.7"/>'
            f'<g transform="translate({cx} 104) scale(0.8) translate({-cx} -104)">{vv}</g>')
    return cx, mono


for variant, gap in (("light", "#FFFFFF"), ("dark", "#4A1420")):
    cx, mono = build(gap)
    path, end = text_path("VV INTERIO", cx + 130, 125, 74, 12)
    w = end + 16 - (cx - 105)
    open(os.path.join(HERE, f"monogram_{variant}.svg"), "w").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{cx-105} 0 210 208" width="420" height="416" role="img" aria-label="VV">{mono}</svg>')
    open(os.path.join(HERE, f"logo_{variant}.svg"), "w").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{cx-105} 0 {w:.1f} 208" width="{2*w:.0f}" height="416" role="img" aria-label="VV Interio">{mono}'
        f'<path fill="{G}" d="{path}"/><rect x="{cx+132}" y="149" width="{end-cx-132:.1f}" height="1.4" fill="{G}"/></svg>')
print("written")
