"""BOOK1 PDF — A4 landscape, editorial: calm paper, serif titles (FreeSerif, with Devanagari), clean sans body, large pictures cropped to fill, page numbers. No prices."""
import io
import os

import requests
from PIL import Image
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from storage import get_object

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
for name, path in (("BkSerif", "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"), ("BkSerifIt", "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf"),
                   ("BkSans", os.path.join(FONTS, "DejaVuSans.ttf")), ("BkSansB", os.path.join(FONTS, "DejaVuSans-Bold.ttf"))):
    pdfmetrics.registerFont(TTFont(name, path))
W, H = landscape(A4)
M = 48
PAPER, INK, MUTED, LINE, CARD = (0.969, 0.953, 0.925), (0.12, 0.10, 0.08), (0.48, 0.44, 0.40), (0.79, 0.73, 0.65), (0.93, 0.91, 0.87)


def pic(ref, cache):
    """Print-quality bytes: the asset's original (or large) variant, or a linked photo at 1800 px."""
    key = ref.get("asset_id") or ref.get("img")
    if not key:
        return None
    if key not in cache:
        try:
            if ref.get("asset_id"):
                data, _ = get_object(cache["_paths"][ref["asset_id"]])
            else:
                data = requests.get(ref["img"].replace("w=2000", "w=1800"), timeout=20).content
            cache[key] = Image.open(io.BytesIO(data)).convert("RGB")
        except Exception:  # missing, broken or too large: skipped, listed, the page still renders
            cache[key] = None
            cache.setdefault("_skipped", []).append(key)
    return cache[key]


def cover_img(c, img, x, y, w, h, radius=0):
    """Fill the box, cropping (never stretching) — Q-1440."""
    r = w / h
    iw, ih = img.size
    if iw / ih > r:
        nw = int(ih * r)
        img = img.crop(((iw - nw) // 2, 0, (iw - nw) // 2 + nw, ih))
    else:
        nh = int(iw / r)
        img = img.crop((0, (ih - nh) // 2, iw, (ih - nh) // 2 + nh))
    if img.width > 2400:
        img = img.resize((2400, int(2400 / r)), Image.LANCZOS)
    c.saveState()
    if radius:
        p = c.beginPath()
        p.roundRect(x, y, w, h, radius)
        c.clipPath(p, stroke=0, fill=0)
    try:
        c.drawImage(jpeg(img), x, y, w, h)
    except Exception:  # noqa: BLE001 — GAL2 REQ-2352: an image that can't be drawn is skipped
        pass
    c.restoreState()


def contain_img(c, img, x, y, w, h, radius=8):
    """PRE5: a product / pattern shown whole inside its box (never stretched, never cropped) on a calm card."""
    c.setFillColorRGB(*CARD)
    c.roundRect(x, y, w, h, radius, stroke=0, fill=1)
    iw, ih = img.size
    pad = 8
    k = min((w - 2 * pad) / iw, (h - 2 * pad) / ih)
    dw, dh = iw * k, ih * k
    if img.width > 2400:
        img = img.resize((2400, int(2400 * ih / iw)), Image.LANCZOS)
    try:
        c.drawImage(jpeg(img), x + (w - dw) / 2, y + (h - dh) / 2, dw, dh)
    except Exception:  # noqa: BLE001 — GAL2 REQ-2352
        pass


def jpeg(img):
    b = io.BytesIO()
    img.save(b, "JPEG", quality=88, optimize=True)
    b.seek(0)
    return ImageReader(b)


def text(c, s, x, y, font="BkSans", size=10, color=INK, width=None, leading=None, max_lines=None):
    c.setFont(font, size)
    c.setFillColorRGB(*color)
    lines = simpleSplit(s or "", font, size, width) if width else [s or ""]
    if max_lines and len(lines) > max_lines:  # PRE5: captions never run into the next row
        lines = lines[:max_lines - 1] + [simpleSplit(" ".join(lines[max_lines - 1:]), font, size, width - 10)[0].rstrip(",;:·-") + "…"]
    for i, ln in enumerate(lines):
        c.drawString(x, y - i * (leading or size * 1.3), ln)
    return y - len(lines) * (leading or size * 1.3)


def frame(c, b, p):
    c.setFillColorRGB(*PAPER)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    mk = (b.get("_brand") or {}).get("mark")
    if p["kind"] != "cover":
        if mk:  # LIVE2: the VV Interio mark in every page footer (new PDFs only)
            c.drawImage(mk, M, 19, 18, 18, mask=None)
        text(c, b["title"].upper(), M + (24 if mk else 0), 26, "BkSans", 6.5, MUTED)
        c.setFont("BkSans", 7.5)
        c.setFillColorRGB(*MUTED)
        c.drawRightString(W - M, 26, f"{p['n']} / {b['total']}")
        if b.get("footer_note"):  # MEET3: an older version's PDF made from today's choices says so
            c.drawCentredString(W / 2, 26, b["footer_note"])


def swatches(c, sw, x, y, size=18, cols=3, colw=110):
    for i, s in enumerate(sw):
        cx, cy = x + (i % cols) * colw, y - (i // cols) * (size + 16)
        try:
            c.setFillColor(s["hex"])
        except Exception:
            continue
        c.setStrokeColorRGB(*LINE)
        c.circle(cx + size / 2, cy, size / 2, stroke=1, fill=1)
        text(c, s.get("name") or s["hex"], cx + size + 6, cy - 3, "BkSans", 7.5, MUTED, colw - size - 10)
    return y - ((len(sw) + cols - 1) // cols) * (size + 16)


GUT = 22  # NOTE1: the numeral gutter
ROOM_BLOCK = {"cols": 2, "lines": 7, "width": (W - 2 * M - 28) / 2 - GUT, "size": 8.5}  # the Notes block at the foot of a room page
PAGE_BLOCK = {"cols": 2, "lines": 24, "width": (W - 2 * M - 40) / 2 - GUT - 6, "size": 11}  # a "Notes · <Room>" / "Remarks" page
NOTES_H = 112  # height the room-page block takes (label + 7 lines)


def flow(points, cols, lines, width, size):
    """NOTE1: where each point goes — [(col, first line, its lines)] for the points that fit whole, in order (a point is never cut)."""
    out, col, used = [], 0, 0.0
    for pt in points:
        ls = simpleSplit(pt, "BkSans", size, width) or [""]
        if used and used + len(ls) > lines:
            col, used = col + 1, 0.0
        if col >= cols or len(ls) > lines:
            break
        out.append((col, used, ls))
        used += len(ls) + 0.45
    return out


def numbered(c, points, start, x, top, w, blk):
    """NOTE1: numbered points in columns — the numeral in a fixed right-aligned gutter, on the first text line's baseline."""
    lead, cw = blk["size"] * 1.35, (w - (blk["cols"] - 1) * 28) / blk["cols"]
    for i, (col, at, ls) in enumerate(flow(points, **blk)):
        cx, y = x + col * (cw + 28), top - at * lead
        c.setFont("BkSerif", blk["size"] * 1.6)
        c.setFillColorRGB(*INK)
        c.drawRightString(cx + GUT - 6, y, str(start + i))
        for j, ln in enumerate(ls):
            text(c, ln, cx + GUT, y - j * lead, "BkSans", blk["size"], INK)


def notes_block(c, p, y0):
    """NOTE1: the room page's Notes block (from y0 up); points that didn't fit are on the next "Notes · <Room>" page."""
    c.setStrokeColorRGB(*LINE)
    c.line(M, y0 + NOTES_H - 4, W - M, y0 + NOTES_H - 4)
    text(c, "NOTES", M, y0 + NOTES_H - 18, "BkSansB", 6.5, MUTED)
    if p.get("notes_more"):
        c.setFont("BkSerifIt", 8.5)
        c.setFillColorRGB(*MUTED)
        c.drawRightString(W - M, y0 + NOTES_H - 18, "continued on the next page")
    numbered(c, p["notes"], 1, M, y0 + NOTES_H - 34, W - 2 * M, ROOM_BLOCK)


def gentle(c, x, y, w, h, note):
    c.setStrokeColorRGB(*LINE)
    c.setDash(2, 4)
    c.roundRect(x, y, w, h, 18, stroke=1, fill=0)
    c.setDash()
    c.setFont("BkSerifIt", 22)
    c.setFillColorRGB(*MUTED)
    c.drawCentredString(x + w / 2, y + h / 2, note)


def page(c, b, p, cache):
    frame(c, b, p)
    k = p["kind"]
    if k == "cover":
        img = pic({"asset_id": p.get("hero")}, cache) if p.get("hero") else None
        tx = M
        if img:
            cover_img(c, img, W * 0.46, 0, W * 0.54, H)
        else:
            c.setFillColorRGB(*CARD)
            c.rect(W * 0.46, 0, W * 0.54, H, stroke=0, fill=1)
        text(c, (p.get("family") or "").upper(), tx, H - 92, "BkSansB", 8.5, MUTED)
        y = text(c, p["title"], tx, H - 160, "BkSerif", 40, INK, W * 0.46 - 2 * M, 44)
        y = text(c, p["title_hi"], tx, y - 10, "BkSerif", 18, MUTED, W * 0.46 - 2 * M)
        c.setStrokeColorRGB(*LINE)
        c.line(tx, y - 18, tx + 60, y - 18)
        y = text(c, p.get("place") or "", tx, y - 46, "BkSans", 10, INK, W * 0.46 - 2 * M)
        text(c, " · ".join(x for x in (p.get("style"), p.get("date")) if x), tx, y - 6, "BkSans", 9, MUTED, W * 0.46 - 2 * M)
        full = (b.get("_brand") or {}).get("full")
        if full:  # LIVE2: the full VV Interio logo on the cover, black background kept, never stretched (1599×1066)
            c.drawImage(full, tx, M, 108, 108 * 1066 / 1599, mask=None)
    elif k == "home":
        text(c, p["title"], M, H - 86, "BkSerif", 32)
        text(c, p.get("flat_type") or "", M, H - 108, "BkSans", 9, MUTED)
        img = pic({"asset_id": p.get("plan")}, cache) if p.get("plan") else None
        if img:
            iw, ih = img.size
            bw, bh = W * 0.52, H - 190
            s = min(bw / iw, bh / ih)
            c.drawImage(jpeg(img), M + (bw - iw * s) / 2, 70 + (bh - ih * s) / 2, iw * s, ih * s)
        else:
            gentle(c, M, 70, W * 0.52, H - 190, "Your plan appears here")
        x, y = W * 0.62, H - 150
        for r in p["rooms"]:
            text(c, r["name"], x, y, "BkSerif", 14)
            c.setFont("BkSans", 9)
            c.setFillColorRGB(*MUTED)
            c.drawRightString(W - M, y, r["size"])
            c.setStrokeColorRGB(*LINE)
            c.line(x, y - 9, W - M, y - 9)
            y -= 30
    elif k == "room":
        text(c, p["title"], M, H - 86, "BkSerif", 32)
        text(c, p.get("size") or "", M, H - 108, "BkSans", 9, MUTED)
        bot = 70 + NOTES_H if p.get("notes") else 70
        if p.get("notes"):
            notes_block(c, p, 58)
        if p.get("empty"):
            gentle(c, M, bot, W - 2 * M, H - 130 - bot, p["note"])
            return
        shown = p["hearts"] + p.get("pieces", [])  # the family's hearts first, then the chosen design's own pieces
        main = {"asset_id": p["design"]} if p.get("design") else (shown[0] if shown else None)
        rest = shown if p.get("design") else shown[1:]
        bw = W * 0.56
        img = pic(main, cache) if main else None
        if img and not p.get("design") and main.get("kind") == "poster":  # a board poster is shown whole, never cropped
            c.setFillColorRGB(*CARD)
            c.roundRect(M, bot, bw, H - 130 - bot, 10, stroke=0, fill=1)
            iw, ih = img.size
            sc = min((bw - 24) / iw, (H - 154 - bot) / ih)
            c.drawImage(jpeg(img), M + (bw - iw * sc) / 2, bot + (H - 130 - bot - ih * sc) / 2, iw * sc, ih * sc)
        elif img:
            cover_img(c, img, M, bot, bw, H - 130 - bot, 10)
        else:
            gentle(c, M, bot, bw, H - 130 - bot, "Your design picture")
        x, y, cw = M + bw + 28, H - 140, W - M - (M + bw + 28)
        if not p.get("design") and main and p["hearts"]:
            y = text(c, "YOU LOVED", x, y, "BkSansB", 6.5, MUTED) - 4
            y = text(c, main.get("title") or "", x, y, "BkSerif", 15, INK, cw, 19) - 16
        if rest:
            tw = (cw - 10) / 2
            for i, h in enumerate(rest[:4]):
                im = pic(h, cache)
                if im:
                    cover_img(c, im, x + (i % 2) * (tw + 10), y - 86 - (i // 2) * 96, tw, 86, 6)
            y -= 86 + ((min(len(rest), 4) - 1) // 2) * 96 + 24
        if p.get("board") or p.get("mood"):
            y = text(c, p.get("board") or "", x, y, "BkSerif", 13, INK, cw) - 2
            y = text(c, p.get("mood") or "", x, y, "BkSans", 8, MUTED, cw) - 8
        if p.get("swatches"):
            y = swatches(c, p["swatches"][:6], x, y - 6, 14, 2, cw / 2) - 4
        if p.get("materials"):
            y = text(c, p["materials"], x, y, "BkSans", 8, MUTED, cw) - 8
        if p.get("items"):
            y = text(c, "CHOSEN", x, y, "BkSansB", 6.5, MUTED) - 2
            for i, it in enumerate(p["items"]):
                if y < bot + 8 and i < len(p["items"]) - 1:
                    text(c, f"and {len(p['items']) - i} more", x, y, "BkSans", 8, MUTED, cw)
                    break
                y = text(c, it, x, y, "BkSans", 8.5, INK, cw)
    elif k == "palette":
        text(c, p["title"], M, H - 86, "BkSerif", 32)
        if p["swatches"]:
            swatches(c, p["swatches"], M, H - 170, 40, 4, (W - 2 * M) / 4)
        else:
            gentle(c, M, 150, W - 2 * M, H - 280, "Your colours appear here once rooms are designed")
        y = 120
        for m in p["materials"]:
            y = text(c, m, M, y, "BkSans", 9, MUTED, W - 2 * M) - 4
    elif k == "loved":
        text(c, p["title"], M, H - 86, "BkSerif", 32)
        hs = p["hearts"]
        if not hs:
            gentle(c, M, 70, W - 2 * M, H - 200, p["note"])
            return
        cols = 3 if len(hs) > 4 else max(len(hs), 2)
        gw = (W - 2 * M - (cols - 1) * 16) / cols
        rows = (len(hs) + cols - 1) // cols
        gh = (H - 210 - (rows - 1) * 30) / rows
        for i, h in enumerate(hs):
            x, y = M + (i % cols) * (gw + 16), H - 130 - (i // cols + 1) * gh - (i // cols) * 30
            im = pic(h, cache)
            if im:
                cover_img(c, im, x, y, gw, gh, 8)
            text(c, h.get("title") or "", x, y - 13, "BkSans", 7.5, MUTED, gw)
            if h.get("credit"):  # LIVE1 P38: Home Jewels carry their photo credit
                text(c, h["credit"], x, y - 23, "BkSans", 6, MUTED, gw)
            if h.get("note2"):  # NOTE2: the item's note under it (one line; the full text is in the step's Notes section)
                text(c, f"Note: {h['note2']}", x, y - (31 if h.get("credit") else 23), "BkSans", 6.5, INK, gw, 8, 1)
        if p.get("more"):
            c.setFont("BkSerifIt", 11)
            c.setFillColorRGB(*MUTED)
            c.drawRightString(W - M, H - 86, f"and {p['more']} more you loved")
    elif k == "selections":
        text(c, (p.get("eyebrow") or "").upper(), M, H - 62, "BkSansB", 7, MUTED)
        text(c, p["title"], M, H - 96, "BkSerif", 30, INK, W - 2 * M - 160)
        if p.get("size"):
            c.setFont("BkSans", 8.5)
            c.setFillColorRGB(*MUTED)
            c.drawRightString(W - M, H - 92, p["size"])
        its = p["items"]
        bottom = 92 if p.get("missing") else 64
        if p.get("notes"):  # NOTE1: the Notes block sits above "Still to choose"
            notes_block(c, p, bottom - 10)
            bottom += NOTES_H
        if not its:
            gentle(c, M, bottom, W - 2 * M, H - 140 - bottom, p.get("note") or "Still to choose")
        else:
            cols = min(3, len(its))
            rows = (len(its) + cols - 1) // cols
            gw = (W - 2 * M - (cols - 1) * 22) / cols
            cap = 46
            gh = (H - 130 - bottom - (rows - 1) * 18) / rows - cap
            for i, it in enumerate(its):
                x, top = M + (i % cols) * (gw + 22), H - 122 - (i // cols) * (gh + cap + 18)
                im = pic(it, cache)
                if im:
                    contain_img(c, im, x, top - gh, gw, gh)
                elif it.get("plan"):  # SEL1: a plan row with no picture gets a neutral tile
                    c.setFillColorRGB(*CARD)
                    c.roundRect(x, top - gh, gw, gh, 8, stroke=0, fill=1)
                yy = text(c, it.get("title") or "", x, top - gh - 13, "BkSansB", 8.5, INK, gw, 10.5, 2)
                if it.get("label"):
                    yy = text(c, it["label"], x, yy - 1, "BkSans", 7.5, MUTED, gw, 9.5, 1)
                if it.get("details"):
                    yy = text(c, it["details"], x, yy - 1, "BkSans", 7.5, MUTED, gw, 9.5, 1)
                if it.get("note2"):  # NOTE2: the item's note, under the item
                    text(c, f"Note: {it['note2']}", x, yy - 1, "BkSans", 7.5, INK, gw, 9.5, 2)
        if p.get("missing"):
            c.setFont("BkSerifIt", 11)
            c.setFillColorRGB(*MUTED)
            c.drawString(M, 52, "Still to choose: " + ", ".join(p["missing"]))
    elif k == "planpage":  # SEL1: a 2D / 3D plan page, shown whole
        text(c, p["title"], M, H - 86, "BkSerif", 28)
        img = pic({"asset_id": p.get("asset_id")}, cache) if p.get("asset_id") else None
        if img:
            contain_img(c, img, M, 60, W - 2 * M, H - 170)
        else:
            gentle(c, M, 60, W - 2 * M, H - 170, "Your plan appears here")
    elif k in ("notes", "remarks"):  # NOTE1: "Notes · <Room>" (overflow / Whole home) and the final numbered "Remarks"
        text(c, (p.get("eyebrow") or "").upper(), M, H - 62, "BkSansB", 7, MUTED)
        text(c, p["title"], M, H - 96, "BkSerif", 30, INK, W - 2 * M)
        c.setStrokeColorRGB(*LINE)
        c.line(M, H - 116, W - M, H - 116)
        numbered(c, p["points"], p.get("start") or 1, M, H - 146, W - 2 * M, PAGE_BLOCK)
    elif k == "pending":
        gentle(c, M, 90, W - 2 * M, H - 200, p["note"])
    elif k == "closing":
        c.setFont("BkSerif", 30)
        c.setFillColorRGB(*INK)
        c.drawCentredString(W / 2, H / 2 + 60, p["title"])
        c.setFont("BkSans", 9)
        c.setFillColorRGB(*MUTED)
        c.drawCentredString(W / 2, H / 2 + 32, p.get("contact") or "")
        c.setStrokeColorRGB(*LINE)
        for i, who in enumerate((p.get("family") or "Family", "VV Interio")):
            x = W / 2 - 250 + i * 290
            c.line(x, H / 2 - 70, x + 210, H / 2 - 70)
            text(c, who, x, H / 2 - 86, "BkSans", 8, MUTED)


def draft_mark(c, when, p):
    """BOOK2: a light diagonal 'Draft' + the eyebrow 'Draft · <date>' — drawn only for a draft book (never on a version or an older family's book)."""
    c.saveState()
    c.setFillColorRGB(*MUTED)
    c.setFillAlpha(0.10)
    c.setFont("BkSerif", 150)
    c.translate(W / 2, H / 2)
    c.rotate(28)
    c.drawCentredString(0, -50, "Draft")
    c.restoreState()
    if p["kind"] not in ("selections", "notes", "remarks"):  # these pages already carry "Draft · <date>" as their eyebrow
        text(c, f"DRAFT · {when}".upper(), M, H - 34, "BkSansB", 7, MUTED)


def brand_images():
    """LIVE2: (full logo, mark) as reportlab images when the VV Interio logo is the brand; else {} (older look)."""
    import brand
    from reportlab.lib.utils import ImageReader
    from storage import get_object
    b = brand._sync_db().brand.find_one({"id": "brand"}, {"_id": 0, "logo_dark": 1, "vv_logo": 1}) or {}
    if not ((b.get("logo_dark") or {}).get("vv") and b.get("vv_logo")):
        return {}
    try:
        return {"full": ImageReader(io.BytesIO(get_object(b["logo_dark"]["path"])[0])), "mark": ImageReader(io.BytesIO(get_object(b["vv_logo"]["mark"])[0]))}
    except Exception:  # noqa: BLE001 — a missing logo never stops a book
        return {}


def render(book, paths, skipped=None):
    buf, cache = io.BytesIO(), {"_paths": paths}
    book = {**book, "_brand": brand_images()}
    c = canvas.Canvas(buf, pagesize=(W, H))
    c.setTitle(f"{book['family']} — {book['title']}")
    for p in book["pages"]:
        page(c, book, p, cache)
        if book.get("draft"):
            draft_mark(c, book["draft"], p)
        c.showPage()
    c.save()
    if skipped is not None:
        skipped.extend(cache.get("_skipped") or [])
    return buf.getvalue()
