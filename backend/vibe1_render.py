"""VIBE1 renderer: a tall Home vibe poster drawn with Pillow (no browser, no AI). Paper, Cormorant titles, Manrope labels.
Returns the JPEG plus the measured gates: edge (every box inside the margins) and title fit (≤ 2 lines at ≥ 64 px)."""
import io
import os

from PIL import Image, ImageDraw, ImageFont, ImageOps

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
W, M, GAP = 1400, 88, 20
PAPER, INK, MUTED, LINE = (245, 240, 232), (31, 26, 20), (122, 112, 101), (201, 187, 166)


def font(name, size):
    return ImageFont.truetype(os.path.join(F, name), size)


SERIF, ITAL, SANS, SANSB = "Cormorant_Garamond_wght_500.ttf", "Cormorant_Garamond_ital_wght_1_500.ttf", "Manrope_wght_400.ttf", "Manrope_wght_600.ttf"


CJK = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"  # glyphs Manrope/Cormorant lack (e.g. a Chinese photographer name in a credit)


def runs(text, f):
    """Split text into (segment, font) runs; characters beyond Latin Extended use the CJK fallback when it exists."""
    out = []
    for ch in text:
        ff = ImageFont.truetype(CJK, f.size) if ord(ch) > 0x24F and os.path.exists(CJK) else f
        if out and out[-1][1].path == ff.path:
            out[-1][0] += ch
        else:
            out.append([ch, ff])
    return out


def tlen(d, text, f):
    return sum(d.textlength(t, font=ff) for t, ff in runs(text, f))


def draw_text(d, xy, text, f, fill):
    x, y = xy
    for t, ff in runs(text, f):
        d.text((x, y), t, font=ff, fill=fill)
        x += d.textlength(t, font=ff)


def wrap(d, text, f, width):
    lines, cur = [], ""
    for w in (text or "").split():
        t = f"{cur} {w}".strip()
        if tlen(d, t, f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def crop(img, w, h, focal=None):
    """Fill the box around the picture's focal point; never stretch."""
    fx, fy = ((focal or {}).get("x", 0.5), (focal or {}).get("y", 0.5))
    iw, ih = img.size
    r = w / h
    cw, ch = (int(ih * r), ih) if iw / ih > r else (iw, int(iw / r))
    x0 = min(max(int(fx * iw - cw / 2), 0), iw - cw)
    y0 = min(max(int(fy * ih - ch / 2), 0), ih - ch)
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.LANCZOS)


def credit_line(c):
    cr = c.get("credit") or {}
    who = cr.get("name") or cr.get("text") or ""
    who = "Pixabay contributor" if not who or who.isdigit() else who
    src = (c.get("licence") or {}).get("label") or c.get("source") or ""
    return f"{who} · {src}" if src else who


def plan(vb, measure):
    """Lay out every element top-down; returns (height, ops, boxes, title_ok)."""
    ops, boxes, y, inner = [], [], M, W - 2 * M
    eyebrow = f"HOME VIBE · {({'royal': 'LUXE'}).get(vb.get('level'), (vb.get('level') or '').upper())}"
    ops.append(("text", (M, y), eyebrow, font(SANSB, 22), MUTED))
    y += 50
    size, lines = 96, []
    while size >= 64:
        lines = wrap(measure, vb["title"], font(SERIF, size), inner)
        if len(lines) <= 2 and all(measure.textlength(ln, font=font(SERIF, size)) <= inner for ln in lines):
            break
        size -= 4
    title_ok = size >= 64 and len(lines) <= 2
    for ln in lines:
        ops.append(("text", (M, y), ln, font(SERIF, size), INK))
        boxes.append((M, y, M + measure.textlength(ln, font=font(SERIF, size)), y + size))
        y += int(size * 1.05)
    if vb.get("subtitle"):
        ops.append(("text", (M, y + 4), vb["subtitle"], font(ITAL, 40), MUTED))
        y += 60
    y += 36
    for r in vb["rows"]:
        ops.append(("text", (M, y), r["room"].upper(), font(SANSB, 22), INK))
        ops.append(("line", (M + measure.textlength(r["room"].upper(), font=font(SANSB, 22)) + 18, y + 13, W - M, y + 13)))
        y += 44
        ps = r["pictures"]
        if r.get("source"):
            h = int(inner * 2 / 3)
            ops.append(("pic", (M, y, inner, h), ps[0]))
            boxes.append((M, y, M + inner, y + h))
            y += h + GAP
            ps = ps[1:]
        if len(ps) == 2:
            w2 = (inner - GAP) // 2
            h = int(w2 * 2 / 3)
            for i, p in enumerate(ps):
                ops.append(("pic", (M + i * (w2 + GAP), y, w2, h), p))
                boxes.append((M + i * (w2 + GAP), y, M + i * (w2 + GAP) + w2, y + h))
            y += h + GAP
        elif len(ps) == 1:
            h = int(inner * 9 / 16)
            ops.append(("pic", (M, y, inner, h), ps[0]))
            boxes.append((M, y, M + inner, y + h))
            y += h + GAP
        y += 28
    if vb.get("material_kit") or vb.get("materials"):
        ops.append(("text", (M, y), "MATERIALS", font(SANSB, 22), INK))
        y += 44
        kit = vb.get("material_kit") or []
        if kit:
            n = min(len(kit), 6)
            s = (inner - (n - 1) * GAP) // n
            for i, a in enumerate(kit[:n]):
                ops.append(("asset", (M + i * (s + GAP), y, s, s), a))
                boxes.append((M + i * (s + GAP), y, M + i * (s + GAP) + s, y + s))
            y += s + 14
        mats = " · ".join(vb.get("materials") or [])
        for ln in wrap(measure, mats, font(SANS, 24), inner):
            ops.append(("text", (M, y), ln, font(SANS, 24), MUTED))
            y += 34
        y += 30
    pal = vb.get("palette") or []
    if pal:
        cw = inner // max(len(pal), 1)
        for i, c in enumerate(pal):
            x = M + i * cw
            ops.append(("dot", (x, y, 92), c["hex"]))
            ops.append(("text", (x, y + 104), c.get("name") or c["hex"], font(SANS, 22), MUTED))
            boxes.append((x, y, x + 92, y + 92))
        y += 160
    if vb.get("mood_words"):
        ops.append(("text", (M, y), "  ·  ".join(w.upper() for w in vb["mood_words"]), font(SANSB, 22), MUTED))
        y += 48
    for ln in wrap(measure, vb.get("story") or "", font(SERIF, 38), inner):
        ops.append(("text", (M, y), ln, font(SERIF, 38), INK))
        boxes.append((M, y, M + measure.textlength(ln, font=font(SERIF, 38)), y + 38))
        y += 50
    y += 30
    ops.append(("line", (M, y, W - M, y)))
    y += 22
    creds = "Photos: " + "; ".join(dict.fromkeys(credit_line(p) for r in vb["rows"] for p in r["pictures"]))
    for ln in wrap(measure, creds, font(SANS, 18), inner):
        ops.append(("text", (M, y), ln, font(SANS, 18), MUTED))
        y += 26
    ops.append(("text", (M, y + 10), "VV Interio · Home vibe", font(SANSB, 18), MUTED))
    return y + 40 + M, ops, boxes, title_ok


def render(vb, fetch):
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    H, ops, boxes, title_ok = plan(vb, probe)
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    small = []
    for op in ops:
        k = op[0]
        if k == "text":
            draw_text(d, op[1], op[2], op[3], op[4])
        elif k == "line":
            d.line(op[1], fill=LINE, width=2)
        elif k == "dot":
            x, y, s = op[1]
            d.ellipse((x, y, x + s, y + s), fill=op[2], outline=LINE, width=2)
        elif k in ("pic", "asset"):
            x, y, w, h = op[1]
            src = fetch(op[2]["asset_id"] if k == "pic" else op[2])
            if src is None:
                continue
            src = ImageOps.exif_transpose(src).convert("RGB")
            if k == "pic" and min(src.size[0] / w, src.size[1] / h) < 0.75:
                small.append(op[2]["picture_id"])
            im.paste(crop(src, w, h, op[2].get("focal") if k == "pic" else None), (x, y))
    edge = all(M - 1 <= b[0] and b[2] <= W - M + 1 and b[1] >= 0 and b[3] <= H for b in boxes)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90, optimize=True, progressive=True)
    return buf.getvalue(), {"edge": edge, "title_fit": title_ok, "sharp": not small}, {"w": W, "h": H, "upscaled": small}
