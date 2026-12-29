"""BOOK3 PDF — the New design book: A4 landscape, warm paper, Cormorant Garamond display + Manrope text, brass hairlines, full-bleed room heroes,
pictures fetched in parallel and sized for print (crop-to-fill only when sharp enough, otherwise shown whole), calm name tiles for missing pictures."""
import io
import math
import os
from concurrent.futures import ThreadPoolExecutor

import requests
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from storage import get_object

import bookfonts  # noqa: E402 — PDFX: bundled fonts (backend/fonts) with built-in fallbacks; no system font paths
FONTS = bookfonts.DIR
for _n, _f, _k in (("D3Serif", "Cormorant_Garamond_wght_500.ttf", "serif"), ("D3SerifIt", "Cormorant_Garamond_ital_wght_1_500.ttf", "serif"),
                   ("D3Sans", "Manrope_wght_400.ttf", "sans"), ("D3SansB", "Manrope_wght_600.ttf", "sansb"), ("D3Hindi", "FreeSerif.ttf", "serif")):
    bookfonts.register(_n, _f, _k)
W, H = landscape(A4)
M = 54
PAPER, INK, MUTED, LINE = (0.976, 0.965, 0.945), (0.14, 0.13, 0.12), (0.47, 0.44, 0.40), (0.84, 0.80, 0.74)
CARD, BRASS, DEEP = (0.937, 0.922, 0.894), (0.66, 0.53, 0.33), (0.17, 0.22, 0.19)
SAID_COLW = (W - 2 * M - 44) / 2
SAID_H = H - 150 - 72


def sx(s):
    return (s or "").replace("′", "’").replace("″", "”")  # Manrope has no prime marks


def txt(c, s, x, y, font="D3Sans", size=9, color=INK, width=None, leading=None, max_lines=None, align="left"):
    s = sx(s) if font.startswith("D3Sans") else (s or "")
    c.setFont(font, size)
    c.setFillColorRGB(*color)
    lines = simpleSplit(s, font, size, width) if width else [s]
    if max_lines and len(lines) > max_lines:
        last = " ".join(lines[max_lines - 1:])
        while last and pdfmetrics.stringWidth(last + "…", font, size) > width:
            last = last[:-1]
        lines = lines[:max_lines - 1] + [last.rstrip(" ,;:·-") + "…"]
    lead = leading or size * 1.32
    for i, ln in enumerate(lines):
        if align == "center":
            c.drawCentredString(x, y - i * lead, ln)
        elif align == "right":
            c.drawRightString(x, y - i * lead, ln)
        else:
            c.drawString(x, y - i * lead, ln)
    return y - len(lines) * lead


def eyebrow(c, s, x, y, color=MUTED, size=6.8, align="left"):
    s = sx(s).upper()
    t = c.beginText()
    t.setFont("D3SansB", size)
    t.setCharSpace(1.4)
    t.setFillColorRGB(*color)
    w = pdfmetrics.stringWidth(s, "D3SansB", size) + 1.4 * len(s)
    t.setTextOrigin(x - (w / 2 if align == "center" else w if align == "right" else 0), y)
    t.textLine(s)
    t.setCharSpace(0)  # Tc lives in the graphics state — never leak tracking into the next text
    c.drawText(t)


def rule(c, x, y, w=40, color=BRASS, width=0.8):
    c.setStrokeColorRGB(*color)
    c.setLineWidth(width)
    c.line(x, y, x + w, y)


class Pics:
    """Every picture of the book fetched once, in parallel; big = heroes / plans (≤2200 px), small = item cards (≤900 px)."""

    def __init__(self, paths):
        self.paths, self.im, self.bad = paths, {}, set()

    def want(self, book):
        need = set()
        for p in book["pages"]:
            for k in ("plan", "asset_id"):
                if p.get(k):
                    need.add((p[k], "big"))
            need |= {(a, "small") for a in p.get("heroes") or []}
            need |= {(f["swatch"], "small") for f in (p.get("home") or {}).get("finishes") or [] if f.get("swatch")}  # HOME H3
            for i in p.get("items") or []:
                if i.get("asset_id") or i.get("img"):
                    need.add((i.get("asset_id") or i["img"], "small"))
        self.fetch(need)
        heroes(book, self)
        self.fetch({(p["hero"], "big") for p in book["pages"] if p.get("hero")})

    def fetch(self, need):
        need = {k for k in need if k not in self.im}
        with ThreadPoolExecutor(10) as ex:
            for key, im in zip(need, ex.map(self._load, need)):
                self.im[key] = im
                if im is None:
                    self.bad.add(key[0])

    def _load(self, key):
        ref, which = key
        try:
            if str(ref).startswith("http"):
                data = requests.get(ref, timeout=20).content
            else:
                data, _ = get_object(self.paths[ref][which])
            im = Image.open(io.BytesIO(data))
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, (255, 255, 255))
                bg.paste(im, mask=im.split()[-1])
                im = bg
            im = im.convert("RGB")
            cap = 2200 if which == "big" else 900
            if max(im.size) > cap:
                im.thumbnail((cap, cap), Image.LANCZOS)
            return im
        except Exception:  # noqa: BLE001 — missing / unreadable: a calm tile, listed for staff
            return None

    def get(self, ref, which="small"):
        return self.im.get((ref, which)) if ref else None


def flat(im):
    """A colour / finish swatch picture (one flat colour), not a photograph."""
    from PIL import ImageStat
    return sum(ImageStat.Stat(im.resize((48, 48))).stddev) / 3 < 10


def dhash(im):
    g = im.convert("L").resize((9, 8), Image.LANCZOS)
    px = list(g.getdata())
    return sum(1 << i for i in range(64) if px[(i // 8) * 9 + i % 8] > px[(i // 8) * 9 + i % 8 + 1])


def heroes(book, pics):
    """Each hero once in the whole book: the cover first, then every room in order takes its first own picture that no earlier page used
    (same picture = near-identical dHash, so a re-uploaded copy counts too); flat colour swatches never become heroes."""
    used = []
    for p in book["pages"]:
        if "heroes" not in p:
            continue
        p["hero"] = None
        hh = p.get("home_hero")  # HOME H3 REQ-3087/3088: the latest Home design is this room's hero; unreadable → "Picture to follow"
        if hh:
            im = pics.get(hh, "small")
            if im is None:
                p["to_follow"] = True
            else:
                used.append(dhash(im))
                p["hero"] = hh
            continue
        for a in p["heroes"]:
            im = pics.get(a, "small")
            if im is None or flat(im):
                continue
            h = dhash(im)
            if any(bin(h ^ u).count("1") <= 10 for u in used):
                continue
            used.append(h)
            p["hero"] = a
            break


def jpeg(im, q=80):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q, optimize=True, progressive=True)
    b.seek(0)
    return ImageReader(b)


def clip_round(c, x, y, w, h, r):
    p = c.beginPath()
    p.roundRect(x, y, w, h, r)
    c.clipPath(p, stroke=0, fill=0)


def contain(c, im, x, y, w, h, radius=6, bg=CARD, pad=10):
    c.setFillColorRGB(*bg)
    c.roundRect(x, y, w, h, radius, stroke=0, fill=1)
    k = min((w - 2 * pad) / im.width, (h - 2 * pad) / im.height)
    dw, dh = im.width * k, im.height * k
    px = min(im.width, int(dw * 2.6) or 1)
    sm = im.resize((px, max(1, int(px * im.height / im.width))), Image.LANCZOS) if px < im.width else im
    c.drawImage(jpeg(sm), x + (w - dw) / 2, y + (h - dh) / 2, dw, dh)


def fill(c, im, x, y, w, h, radius=0):
    """Crop to fill (never stretched) — only when the picture is sharp enough for the box; else shown whole on a calm card."""
    if im.width < w * 1.15 or im.height < h * 1.15:
        return contain(c, im, x, y, w, h, radius or 0.1, pad=0 if radius == 0 else 8)
    r = w / h
    if im.width / im.height > r:
        nw = int(im.height * r)
        im = im.crop(((im.width - nw) // 2, 0, (im.width - nw) // 2 + nw, im.height))
    else:
        nh = int(im.width / r)
        im = im.crop((0, (im.height - nh) // 2, im.width, (im.height - nh) // 2 + nh))
    px = min(im.width, int(w * 2.6))
    if px < im.width:
        im = im.resize((px, int(px / r)), Image.LANCZOS)
    c.saveState()
    if radius:
        clip_round(c, x, y, w, h, radius)
    c.drawImage(jpeg(im), x, y, w, h)
    c.restoreState()


def tile(c, title, x, y, w, h, radius=6):
    c.setFillColorRGB(*CARD)
    c.roundRect(x, y, w, h, radius, stroke=0, fill=1)
    c.setStrokeColorRGB(*LINE)
    c.setLineWidth(0.6)
    c.roundRect(x + 6, y + 6, w - 12, h - 12, max(radius - 2, 1), stroke=1, fill=0)
    lines = simpleSplit(title or "", "D3SerifIt", 12, w - 30)[:3]
    y0 = y + h / 2 + (len(lines) - 1) * 7
    for i, ln in enumerate(lines):
        c.setFont("D3SerifIt", 12)
        c.setFillColorRGB(*MUTED)
        c.drawCentredString(x + w / 2, y0 - i * 14, ln)
    eyebrow(c, "Picture to follow", x + w / 2, y + 16, LINE, 5.8, "center")


def hexrgb(hx):
    return tuple(int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5))


def swatches(c, sw, x, y, r=11, step=46, names=True, maxw=None):
    for i, s in enumerate(sw):
        cx = x + r + i * step
        c.setFillColorRGB(*hexrgb(s["hex"]))
        c.setStrokeColorRGB(*LINE)
        c.setLineWidth(0.6)
        c.circle(cx, y, r, stroke=1, fill=1)
        if names:
            txt(c, s.get("name") or s["hex"], cx, y - r - 10, "D3Sans", 6, MUTED, step - 4, 7.4, 2, "center")


def dominant(im, n=5):
    q = im.resize((80, 80)).quantize(n, method=Image.Quantize.MEDIANCUT)
    pal, counts = q.getpalette(), sorted(q.getcolors(), reverse=True)
    return [{"hex": "#{:02X}{:02X}{:02X}".format(*pal[i * 3:i * 3 + 3]), "name": None} for _, i in counts[:n]]


def footer(c, b, p, x0=M):
    mk = (b.get("_brand") or {}).get("mark")
    if mk:
        c.drawImage(mk, x0, 20, 13, 13, mask=None)
    s, room_w = f"VV Interio  ·  {b.get('family') or ''}  ·  {b.get('eyebrow') or ''}", W - M - 40 - x0 - (20 if mk else 0)
    if pdfmetrics.stringWidth(s.upper(), "D3SansB", 5.8) + 1.4 * len(s) > room_w:
        s = f"VV Interio  ·  {b.get('eyebrow') or ''}"
    while len(s) > 10 and pdfmetrics.stringWidth(s.upper(), "D3SansB", 5.8) + 1.4 * len(s) > room_w:
        s = s[:-2]
    eyebrow(c, s, x0 + (20 if mk else 0), 24, MUTED, 5.8)
    c.setFont("D3Serif", 11)
    c.setFillColorRGB(*INK)
    c.drawRightString(W - M, 23, f"{p['n']:02d}")
    if b.get("footer_note"):
        txt(c, b["footer_note"], (x0 + W - M) / 2 + 40, 23, "D3SerifIt", 9, BRASS, None, None, None, "center")


def paper(c):
    c.setFillColorRGB(*PAPER)
    c.rect(0, 0, W, H, stroke=0, fill=1)


def head(c, p, eb, title_size=28):
    eyebrow(c, eb, M, H - 58)
    txt(c, p["title"], M, H - 92, "D3Serif", title_size, INK, W - 2 * M - 120, title_size + 2, 1)
    rule(c, M, H - 106)


def cover(c, b, p, pics):
    im = pics.get(p.get("hero"), "big")
    x0 = W * 0.44
    if im:
        fill(c, im, x0, 0, W - x0, H)
    else:
        c.setFillColorRGB(*DEEP)
        c.rect(x0, 0, W - x0, H, stroke=0, fill=1)
        c.setFont("D3SerifIt", 120)
        c.setFillColorRGB(*BRASS)
        c.drawCentredString((x0 + W) / 2, H / 2 - 40, (p.get("family") or "V")[:1])
    full = (b.get("_brand") or {}).get("full")
    if full:
        c.drawImage(full, M, H - M - 72, 108, 108 * 1066 / 1599, mask=None)
    cw = x0 - 2 * M
    eyebrow(c, "Your design book", M, H - 182, BRASS)
    y = txt(c, p["title"], M, H - 222, "D3Serif", 36, INK, cw, 37)
    y = txt(c, p["title_hi"], M, y - 4, "D3Hindi", 13, MUTED, cw)
    rule(c, M, y - 14, 46)
    y = txt(c, p.get("family") or "", M, y - 46, "D3Serif", 24, INK, cw, 26, 2)
    y = txt(c, p.get("place") or "", M, y - 4, "D3Sans", 9.5, INK, cw, 13, 2)
    if p.get("flat_type"):
        y = txt(c, p["flat_type"], M, y - 2, "D3Sans", 9, MUTED, cw)
    eyebrow(c, f"{p['version']}  ·  {p['date']}", M, M, MUTED)


def contents(c, b, p, pics):
    eyebrow(c, "Contents", M, H - 58)
    txt(c, p["title"], M, H - 100, "D3Serif", 38, INK)
    rule(c, M, H - 118, 46)
    es = p["entries"]
    per = max(1, math.ceil(len(es) / 2)) if len(es) > 9 else len(es)
    cw = (W - 2 * M - 60) / 2
    rh = min(34, (H - 190) / max(per, 1))
    for i, e in enumerate(es):
        col, row = divmod(i, per) if per else (0, i)
        x, y = M + col * (cw + 60), H - 160 - row * rh
        c.setFont("D3Serif", 13)
        c.setFillColorRGB(*BRASS)
        c.drawString(x, y, f"{i + 1:02d}")
        t = simpleSplit(e["title"], "D3Serif", 15, cw - 90)[0]
        txt(c, t, x + 30, y, "D3Serif", 15, INK)
        tw = pdfmetrics.stringWidth(t, "D3Serif", 15)
        c.setStrokeColorRGB(*LINE)
        c.setDash(1, 3)
        c.line(x + 36 + tw, y + 2, x + cw - 24, y + 2)
        c.setDash()
        c.setFont("D3Sans", 9)
        c.setFillColorRGB(*MUTED)
        c.drawRightString(x + cw, y, str(e["n"]))


def home(c, b, p, pics):
    head(c, p, "Your home", 30)
    tw = pdfmetrics.stringWidth(p["title"], "D3Serif", 30)
    txt(c, p.get("flat") or "", M + tw + 20, H - 88, "D3Sans", 9, MUTED, W - 2 * M - tw - 20, None, 1)
    bw, bh = W * 0.50, H - 120 - 64
    im = pics.get(p.get("plan"), "big")
    if im:
        contain(c, im, M, 64, bw, bh, 6, (1, 1, 1), 14)
    else:
        tile(c, "Your plan appears here", M, 64, bw, bh)
    x, cw = M + bw + 34, W - M - (M + bw + 34)
    y = H - 140
    eyebrow(c, "Room", x, y)
    eyebrow(c, "Ft-in", x + cw * 0.70, y, MUTED, 6.8, "right")
    eyebrow(c, "Metres", x + cw, y, MUTED, 6.8, "right")
    rows = p["rooms"]
    rh = min(28, (y - 80) / max(len(rows), 1))
    y -= 12
    for r in rows:
        y -= rh
        txt(c, r["name"], x, y + 6, "D3Serif", 12.5 if rh >= 22 else 11, INK, cw * 0.70 - 64 if r["ftin"] else cw, None, 1)
        c.setFont("D3Sans", 8)
        c.setFillColorRGB(*INK)
        c.drawRightString(x + cw * 0.70, y + 6, sx(r["ftin"]))
        c.setFillColorRGB(*MUTED)
        c.drawRightString(x + cw, y + 6, r["metres"].replace(" m", ""))
        c.setStrokeColorRGB(*LINE)
        c.setLineWidth(0.5)
        c.line(x, y - 2, x + cw, y - 2)


def plan(c, b, p, pics):
    head(c, p, "Your home", 26)
    im = pics.get(p.get("asset_id"), "big")
    if im:
        contain(c, im, M, 60, W - 2 * M, H - 120 - 60, 6, (1, 1, 1), 14)
    else:
        tile(c, "Your plan appears here", M, 60, W - 2 * M, H - 180)


def numbered(c, pts, x, y, w, bottom, size=8.6):
    lead = size * 1.4
    for i, pt in enumerate(pts):
        ls = simpleSplit(sx(pt), "D3Sans", size, w - 20)
        if y - len(ls) * lead < bottom:
            return i
        c.setFont("D3Serif", 12)
        c.setFillColorRGB(*BRASS)
        c.drawRightString(x + 12, y - 1, str(i + 1))
        for j, ln in enumerate(ls):
            txt(c, ln, x + 20, y - j * lead, "D3Sans", size, INK)
        y -= len(ls) * lead + 5
    return len(pts)


def room(c, b, p, pics, fallback):
    x0 = W * 0.56
    im = pics.get(p.get("hero"), "big")
    if im and p.get("home_hero") == p.get("hero"):  # HOME H3 Q-3036: a Home design is a whole composition — shown whole, never cropped or stretched
        c.setFillColorRGB(*CARD)
        c.rect(0, 0, x0, H, stroke=0, fill=1)
        contain(c, im, 0, 0, x0, H, 0, CARD, 26)
    elif im:
        fill(c, im, 0, 0, x0, H)
    else:
        c.setFillColorRGB(*CARD)
        c.rect(0, 0, x0, H, stroke=0, fill=1)
        txt(c, "Picture to follow" if p.get("to_follow") else p["title"], x0 / 2, H / 2, "D3SerifIt", 30, MUTED, x0 - 80, 32, 2, "center")
    x, cw = x0 + 40, W - M - (x0 + 40)
    eyebrow(c, p["eyebrow"], x, H - 66, BRASS)
    y = txt(c, p["title"], x, H - 104, "D3Serif", 30, INK, cw, 31, 2)
    if p.get("ftin"):
        y = txt(c, f"{p['ftin']}   ·   {p['metres']}", x, y - 2, "D3Sans", 9, MUTED, cw)
    rule(c, x, y - 8, 40)
    y -= 34
    if p.get("look"):
        eyebrow(c, "The look", x, y)
        y = txt(c, p["look"], x, y - 15, "D3SerifIt", 13.5, INK, cw, 15, 2) - 12
    hm = p.get("home") or {}
    if hm.get("story"):
        y = txt(c, hm["story"], x, y + 4, "D3Sans", 8.2, MUTED, cw, 11, 3) - 12
    sw = p.get("swatches") or (dominant(im) if im else [])
    fallback[p["title"]] = sw
    if sw:
        eyebrow(c, "Palette", x, y)
        swatches(c, sw[:6], x, y - 22, 11, cw / 6)
        y -= 70
    if hm.get("finishes"):
        eyebrow(c, "Finishes", x, y)
        y -= 14
        for f in hm["finishes"][:8]:
            si = pics.get(f["swatch"], "small") if f.get("swatch") else None
            if si:
                c.saveState()
                clip_round(c, x, y - 11, 22, 15, 3)
                fill(c, si, x, y - 11, 22, 15)
                c.restoreState()
            else:
                c.setFillColor(HexColor(f.get("hex") or "#DDD5C8"))
                c.roundRect(x, y - 11, 22, 15, 3, stroke=0, fill=1)
            txt(c, " · ".join(z for z in (f.get("where"), f.get("finish")) if z), x + 30, y - 7, "D3Sans", 8, INK, cw - 30, 10, 1)
            y -= 20
        if len(hm["finishes"]) > 8:
            y = txt(c, f"+{len(hm['finishes']) - 8} more", x + 30, y - 7, "D3Sans", 7.6, MUTED, cw - 30, 10, 1) - 6
        y -= 6
    if p.get("materials"):
        eyebrow(c, "Materials", x, y)
        y = txt(c, " · ".join(p["materials"]), x, y - 14, "D3Sans", 8.5, INK, cw, 12, 3) - 12
    if p.get("notes"):
        eyebrow(c, "Notes", x, y)
        k = numbered(c, p["notes"], x - 4, y - 16, cw + 4, 78)
        if k < len(p["notes"]):
            txt(c, "More in “What the family said”", x, 62, "D3SerifIt", 10, MUTED)
    if p.get("count"):
        eyebrow(c, f"{p['count']} piece{'s' if p['count'] != 1 else ''} on the next pages", x, 44, MUTED, 6)


def caption(c, it, x, y, w, extra=None):
    y = txt(c, it["title"], x, y, "D3SansB", 8.4, INK, w, 10.6, 2)
    meta = " · ".join(z for z in (it.get("category"), it.get("label"), extra) if z)
    if meta:
        y = txt(c, meta, x, y - 1, "D3Sans", 7, MUTED, w, 9, 1)
    if it.get("details"):
        y = txt(c, it["details"], x, y - 1, "D3Sans", 7, MUTED, w, 9, 1)
    if it.get("credit"):
        y = txt(c, it["credit"], x, y - 1, "D3Sans", 6, MUTED, w, 8, 1)
    if it.get("note"):
        txt(c, f"“{it['note']}”", x, y - 3, "D3SerifIt", 9.5, INK, w, 10.5, 2)


def grid(c, its, pics, missing, cap=62, jewel=False, bottom=58):
    n = len(its)
    if not n:
        return
    cols = 4 if n > 4 else max(n, 3)
    if jewel:
        cols = 3
    elif any(i.get("category") == "Home design" for i in its):  # HOME H3: Home designs 2–3 per row
        cols = 2 if n in (1, 2, 4) else 3
    rows = math.ceil(n / cols)
    gx, gy = 18, 16
    gw = (W - 2 * M - (cols - 1) * gx) / cols
    top = H - 124
    ih = min((top - bottom - rows * cap - (rows - 1) * gy) / rows, gw * (1.25 if rows == 1 else 1.05))
    for i, it in enumerate(its):
        x, y = M + (i % cols) * (gw + gx), top - (i // cols) * (ih + cap + gy) - ih
        im = pics.get(it.get("asset_id") or it.get("img"), "small")
        if im:
            (fill if it.get("category") in ("Look", "Inspiration") else contain)(c, im, x, y, gw, ih, 6)
        else:
            tile(c, it["title"], x, y, gw, ih)
            if it.get("asset_id") or it.get("img"):
                missing.append(f"{it.get('room') or ''} · {it['title']}".strip(" ·"))
        caption(c, it, x, y - 13, gw, it.get("room") if jewel else None)


def chips(c, its, pics, top):
    """'Chosen colours & finishes': colour / pattern-only items as small labelled swatches (never big flat blocks)."""
    rule(c, M, top - 2, W - 2 * M, LINE, 0.5)
    eyebrow(c, "Chosen colours & finishes", M, top - 16)
    cw = (W - 2 * M) / 5
    for i, it in enumerate(its):
        x, yy = M + (i % 5) * cw, top - 56 - (i // 5) * 42
        im = pics.get(it.get("asset_id") or it.get("img"), "small")
        col = tuple(v / 255 for v in im.resize((1, 1)).getpixel((0, 0))) if im else CARD
        c.setFillColorRGB(*col)
        c.setStrokeColorRGB(*LINE)
        c.setLineWidth(0.6)
        c.roundRect(x, yy, 28, 28, 6, stroke=1, fill=1)
        txt(c, it["title"], x + 36, yy + 17, "D3SansB", 7.6, INK, cw - 44, 9, 1)
        txt(c, " · ".join(z for z in (it.get("category"), it.get("label")) if z), x + 36, yy + 7, "D3Sans", 6.6, MUTED, cw - 44, 8, 1)
        if it.get("note"):
            txt(c, f"“{it['note']}”", x + 36, yy - 3, "D3SerifIt", 8, INK, cw - 44, 9, 1)


def items(c, b, p, pics, missing):
    head(c, p, p["eyebrow"], 26)
    k = len(p["items"])
    eyebrow(c, f"{k} piece{'s' if k != 1 else ''}", W - M, H - 88, MUTED, 6.5, "right")
    sw = [i for i in p["items"] if i.get("category") != "Home design" and (im := pics.get(i.get("asset_id") or i.get("img"), "small")) is not None and flat(im)]  # a Home design is always a picture card
    photos = [i for i in p["items"] if i not in sw]
    rows = math.ceil(len(sw) / 5)
    strip = rows * 42 + 30 if sw else 0
    grid(c, photos, pics, missing, bottom=58 + strip)
    if sw:
        chips(c, sw, pics, 50 + strip if photos else H - 124)


def jewels(c, b, p, pics, missing):
    head(c, p, "Home Jewels", 26)
    grid(c, p["items"], pics, missing, 66, True)


def colours(c, b, p, pics, fallback):
    head(c, p, "Colours & materials", 28)
    rows = p["rows"]
    rh = min(70, (H - 150 - 60) / max(len(rows), 1))
    y = H - 140
    for r in rows:
        sw = r["swatches"] or fallback.get(r["name"]) or []
        txt(c, r["name"], M, y - 22, "D3Serif", 15, INK, 200, 16, 2)
        swatches(c, sw[:6], M + 230, y - 20, 13, 50)
        if r.get("materials"):
            txt(c, " · ".join(r["materials"]), M + 230 + 6 * 50 + 16, y - 14, "D3Sans", 8.2, INK, W - M - (M + 230 + 316), 11.5, 4)
        y -= rh
        c.setStrokeColorRGB(*LINE)
        c.setLineWidth(0.5)
        c.line(M, y + 6, W - M, y + 6)


def said_pages(entries):
    """'What the family said' laid out in two columns: [[col0 entries], [col1 entries]] per page; a heading never ends a column."""
    def hgt(k, t):
        return 24 if k == "h" else len(simpleSplit(sx(t), "D3Sans", 9, SAID_COLW - 16)) * 12.6 + 6
    pages, cols, used = [], [[]], 0.0
    for i, (k, t) in enumerate(entries):
        need = hgt(k, t) + (hgt(*entries[i + 1]) if k == "h" and i + 1 < len(entries) else 0)
        if used and used + need > SAID_H:
            if len(cols) == 2:
                pages.append(cols)
                cols = [[]]
            else:
                cols.append([])
            used = 0.0
        cols[-1].append((k, t))
        used += hgt(k, t)
    pages.append(cols)
    return pages


def said(c, b, p, pics):
    head(c, p, "In your words", 28)
    for ci, col in enumerate(p["cols"]):
        x, y = M + ci * (SAID_COLW + 44), H - 146
        for k, t in col:
            if k == "h":
                eyebrow(c, t, x, y - 6, BRASS, 6.8)
                y -= 24
            else:
                c.setFillColorRGB(*BRASS)
                c.circle(x + 3, y + 3, 1.6, stroke=0, fill=1)
                y = txt(c, t, x + 14, y, "D3Sans", 9, INK, SAID_COLW - 16, 12.6) - 6


def closing(c, b, p, pics):
    full = (b.get("_brand") or {}).get("full")
    if full:
        c.drawImage(full, W / 2 - 60, H - 150, 120, 120 * 1066 / 1599, mask=None)
    txt(c, p["title"], W / 2, H / 2 + 34, "D3Serif", 32, INK, None, None, None, "center")
    txt(c, f"Thank you, {p.get('family') or 'dear family'}", W / 2, H / 2 + 6, "D3SerifIt", 15, MUTED, None, None, None, "center")
    rule(c, W / 2 - 23, H / 2 - 10, 46)
    y = H / 2 - 34
    for ln in p.get("contact") or []:
        y = txt(c, ln, W / 2, y, "D3Sans", 9.5, INK, W - 4 * M, 13, 2, "center") - 3
    c.setStrokeColorRGB(*LINE)
    c.setLineWidth(0.6)
    for i, who in enumerate((p.get("family") or "Family", p.get("studio") or "VV Interio")):
        x = W / 2 - 250 + i * 290
        c.line(x, 92, x + 210, 92)
        eyebrow(c, who, x, 78, MUTED, 6.2)


def render(book, paths):
    """→ (PDF bytes, missing pictures for staff)."""
    import book1_pdf
    b = {**book, "_brand": book1_pdf.brand_images()}
    pics = Pics(paths)
    pics.want(b)
    missing, fallback = list(book.get("missing_pictures") or []), {}
    missing += [f"{p['title']} · {(p.get('home') or {}).get('title') or 'Home design'} (Home design picture)" for p in b["pages"] if p.get("to_follow")]
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(W, H))
    c.setTitle(f"{book['family']} — {book['title']}")
    c.setAuthor("VV Interio")
    for p in b["pages"]:
        paper(c)
        k = p["kind"]
        if k == "d3_cover":
            cover(c, b, p, pics)
        elif k == "d3_room":
            room(c, b, p, pics, fallback)
        elif k == "d3_items":
            items(c, b, p, pics, missing)
        elif k == "d3_jewels":
            jewels(c, b, p, pics, missing)
        elif k == "d3_colours":
            colours(c, b, p, pics, fallback)
        else:
            {"d3_contents": contents, "d3_home": home, "d3_plan": plan, "d3_said": said, "d3_closing": closing}[k](c, b, p, pics)
        if k != "d3_cover":
            footer(c, b, p, W * 0.56 + 40 if k == "d3_room" else M)
        c.showPage()
    c.save()
    seen = set()
    return buf.getvalue(), [m for m in missing if not (m in seen or seen.add(m))]
