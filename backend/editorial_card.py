"""Print board card: one A4 page, maroon + champagne gold frame, ivory panel (REQ-484)."""
import io

import pymupdf
from PIL import Image

from brand import brand as get_brand, logo_bytes, logo_pdf
from editorial import LABEL
from media import _serve
from selpdf_v2 import ANTIQUE, GOLD, INK, IVORY, MAROON, rgb
from selreview import FONTS

LEVEL = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}


async def jpeg(asset_id):
    try:
        data, _ = await _serve(asset_id, "large")
    except Exception:  # noqa: BLE001
        return None
    out = io.BytesIO()
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((900, 900), Image.LANCZOS)
    im.save(out, "JPEG", quality=82)
    return out.getvalue()


def box_image(pg, rect, data):
    pg.insert_image(rect, stream=data, keep_proportion=True)


def text(pg, rect, s, font="mr", size=8.5, color=INK, align=0):
    if rect.height < size * 1.75:
        rect = pymupdf.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + size * 1.75)
    pg.insert_textbox(rect, s, fontname=font, fontsize=size, color=rgb(color), align=align)


async def render_card(b):
    imgs = {i["slot"]: await jpeg(i["asset_id"]) for i in b.get("images", []) if i["status"] == "ready" and i.get("approved") is True}
    brand = await get_brand()
    logo = logo_pdf(*await logo_bytes("dark"))
    doc = pymupdf.open()
    a4 = pymupdf.paper_rect("a4")
    pg = doc.new_page(width=a4.width, height=a4.height)
    for name, f in (("cg", "Cormorant_Garamond_wght_500.ttf"), ("cgi", "Cormorant_Garamond_ital_wght_1_500.ttf"), ("mr", "Manrope_wght_400.ttf"), ("mb", "Manrope_wght_600.ttf")):
        pg.insert_font(fontname=name, fontfile=f"{FONTS}/{f}")
    pg.draw_rect(pg.rect, color=None, fill=rgb(MAROON))
    for inset, w in ((16, 0.9), (21, 0.35)):
        pg.draw_rect(a4 + (inset, inset, -inset, -inset), color=rgb(GOLD), width=w)
    lr = logo[0].rect
    lw = 150
    pg.show_pdf_page(pymupdf.Rect((a4.width - lw) / 2, 32, (a4.width + lw) / 2, 32 + lw * lr.height / lr.width), logo, 0)
    text(pg, pymupdf.Rect(40, 82, a4.width - 40, 116), b["name"], "cg", 26, IVORY, 1)
    text(pg, pymupdf.Rect(40, 116, a4.width - 40, 136), b.get("subtitle", ""), "cgi", 14, GOLD, 1)
    text(pg, pymupdf.Rect(40, 136, a4.width - 40, 148), " ".join(f"{LEVEL.get(b.get('level'), '')} · EDITORIAL BOARD".upper()), "mr", 6.5, GOLD, 1)
    if b.get("mood_words"):
        text(pg, pymupdf.Rect(40, 145, a4.width - 40, 158), " · ".join(b["mood_words"]), "cgi", 10, IVORY, 1)
    panel = pymupdf.Rect(34, 160, a4.width - 34, a4.height - 34)
    pg.draw_rect(panel, color=None, fill=rgb(IVORY))
    x0, y = panel.x0 + 16, panel.y0 + 16
    hero = pymupdf.Rect(x0, y, x0 + 318, y + 212)
    if imgs.get("hero"):
        box_image(pg, hero, imgs["hero"])
    else:
        pg.draw_rect(hero, color=rgb(ANTIQUE), width=0.5)
        text(pg, hero + (0, 96, 0, 0), "Pending generation", "mr", 9, "#6E3B44", 1)
    cx = hero.x1 + 16
    text(pg, pymupdf.Rect(cx, y, panel.x1 - 14, y + 12), "COLOUR PALETTE", "mb", 7, "#6E3B44")
    for j, r in enumerate(b["roles"]):
        yy = y + 16 + j * 31
        pg.draw_rect(pymupdf.Rect(cx, yy, cx + 24, yy + 24), color=rgb(ANTIQUE), fill=rgb(r["hex"]), width=0.4)
        text(pg, pymupdf.Rect(cx + 32, yy + 1, panel.x1 - 14, yy + 13), r.get("name") or r["role"], "mb", 8.5)
        text(pg, pymupdf.Rect(cx + 32, yy + 12, panel.x1 - 14, yy + 24), f"{r['role']} · {r['hex']}", "mr", 7.5, "#5E5157")
    y = hero.y1 + 14
    pg.draw_line((x0, y), (panel.x1 - 16, y), color=rgb(GOLD), width=0.6)
    y += 10
    row = [("flatlay", 148, "Material flat-lay")] + [(f"tile{k}", 104, None) for k in (1, 2, 3)]
    xx = x0
    caps = {i["slot"]: i.get("caption") for i in b.get("images", [])}
    for slot, w, cap in row:
        r = pymupdf.Rect(xx, y, xx + w, y + 104)
        if imgs.get(slot):
            box_image(pg, r, imgs[slot])
        else:
            pg.draw_rect(r, color=rgb(ANTIQUE), width=0.5)
        text(pg, pymupdf.Rect(xx, r.y1 + 3, xx + w, r.y1 + 14), cap or caps.get(slot) or "", "mr", 7, "#5E5157")
        xx += w + 10
    y += 132
    pg.draw_line((x0, y), (panel.x1 - 16, y), color=rgb(GOLD), width=0.6)
    y += 10
    colw = (panel.width - 32 - 20) / 3
    secs = [("MATERIALS & FINISHES", b["materials"]), ("FURNITURE DIRECTION", b["furniture"]), ("LIGHTING", b["lighting"]),
            ("FEATURE WALL", [b["feature_wall"]]), ("DECOR ACCENTS", b["decor"])]
    for k, (h, items) in enumerate(secs):
        cxx = x0 + (k % 3) * (colw + 10)
        yy = y + (k // 3) * 118
        text(pg, pymupdf.Rect(cxx, yy, cxx + colw, yy + 12), h, "mb", 7, "#6E3B44")
        text(pg, pymupdf.Rect(cxx, yy + 14, cxx + colw, yy + 112), "\n".join(f"· {x}" for x in items), "mr", 8.5)
    prods = [s for s in ("furn1", "furn2", "light1") if imgs.get(s)]
    px, yy = x0 + 2 * (colw + 10), y + 118
    text(pg, pymupdf.Rect(px, yy, px + colw, yy + 12), "PIECES", "mb", 7, "#6E3B44")
    pw = (colw - 8) / 3
    for k, s in enumerate(prods):
        box_image(pg, pymupdf.Rect(px + k * (pw + 4), yy + 16, px + k * (pw + 4) + pw, yy + 16 + pw * 1.1), imgs[s])
    text(pg, pymupdf.Rect(panel.x1 - 236, panel.y1 - 30, panel.x1 - 16, panel.y1 - 16), LABEL, "mr", 7, "#5E5157", 2)
    doc.set_metadata({"title": f"{b['name']} board card", "author": brand.get("studio_name"), "creator": "VV Interio", "producer": "VV Interio", "creationDate": "", "modDate": ""})
    return doc.tobytes(garbage=3, deflate=True)
