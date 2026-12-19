"""FIX1 PDF power-up fixture: a complex catalogue (scanned, collage, multi-column, rotated page, sideways scan, touching mosaic, tinted scan)
with an answer key of product boxes (fractions of the page as shown). `score` → products found (box IoU ≥ 0.4) for free vs AI."""
import io
import json
import random
import sys

import pymupdf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

A4 = (595, 842)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
KINDS = ["Lamp", "Vase", "Chair", "Stool", "Mirror", "Planter", "Rug", "Clock", "Side table", "Pendant", "Bench", "Cushion"]


def thing(seed, size):
    """A product shot: a coloured object on a light studio background."""
    r = random.Random(seed)
    w, h = size
    im = Image.new("RGB", size, (r.randint(236, 250),) * 3)
    d = ImageDraw.Draw(im)
    c = (r.randint(30, 190), r.randint(30, 170), r.randint(30, 150))
    d.ellipse([w * .18, h * .1, w * .82, h * .55], fill=c)
    d.rectangle([w * .4, h * .5, w * .6, h * .9], fill=tuple(max(0, v - 40) for v in c))
    d.rectangle([w * .25, h * .86, w * .75, h * .93], fill=(60, 50, 40))
    for _ in range(6):
        x, y = r.randint(0, w), r.randint(0, h)
        d.rectangle([x, y, x + w // 10, y + h // 14], fill=(r.randint(0, 255), r.randint(0, 255), r.randint(0, 255)))
    return Image.blend(im.filter(ImageFilter.GaussianBlur(1)), Image.effect_noise(size, 20).convert("RGB"), 0.06)


def jpg(im, q=82):
    b = io.BytesIO()
    im.convert("RGB").save(b, "JPEG", quality=q)
    return b.getvalue()


def item(n):
    r = random.Random(n)
    k = KINDS[n % len(KINDS)]
    code = f"{k[:2].upper()}-{300 + n}"
    w, d, h = r.choice([20, 30, 45, 60]), r.choice([20, 30, 40]), r.choice([35, 50, 75, 90])
    return {"name": f"{['Aria', 'Noor', 'Kesar', 'Tara', 'Leela', 'Mira', 'Saanj', 'Roshni', 'Megh', 'Asha'][n % 10]} {k.lower()}", "code": code,
            "size": {"w": float(w), "d": float(d), "h": float(h)}, "caption": f"{code}  W {w} x D {d} x H {h} cm"}


def scan_page(items, bg, cols, rotate=0, seed=0):
    """A scanned page: one raster with photos + printed captions (OCR needed). → (jpeg, boxes as page fractions)."""
    W, H = 1240, 1754
    im = Image.new("RGB", (W, H), bg)
    im = Image.blend(im, Image.effect_noise((W, H), 30).convert("RGB"), 0.08)
    d = ImageDraw.Draw(im)
    f, fb = ImageFont.truetype(FONT, 26 if cols < 3 else 17), ImageFont.truetype(FONT, 30 if cols < 3 else 22)
    d.text((80, 60), "Collection 2026 — scanned", font=fb, fill=(40, 40, 40))
    rows = (len(items) + cols - 1) // cols
    cw, ch = (W - 160) // cols, (H - 200) // rows
    boxes = []
    for k, it in enumerate(items):
        x, y = 80 + (k % cols) * cw, 150 + (k // cols) * ch
        pw, ph = cw - 60, ch - 140
        im.paste(thing(seed + k, (pw, ph)), (x, y))
        d.text((x, y + ph + 14), it["name"], font=fb, fill=(20, 20, 20))
        d.text((x, y + ph + 54), it["caption"], font=f, fill=(20, 20, 20))
        boxes.append((x / W, y / H, (x + pw) / W, (y + ph) / H))
    if rotate:
        im = im.rotate(rotate, expand=True)
        boxes = [(y0, 1 - x1, y1, 1 - x0) for x0, y0, x1, y1 in boxes] if rotate == 90 else boxes
    return jpg(im, 80), boxes


def caption(page, x, y, it, w=150):
    page.insert_text((x, y + 9), it["name"], fontsize=9)
    page.insert_text((x, y + 21), it["caption"], fontsize=7)


def build():
    doc, ans, n = pymupdf.open(), [], 0

    def key(page_no, its, boxes, kind):
        for it, b in zip(its, boxes):
            ans.append({**{k: it[k] for k in ("name", "code", "size")}, "page": page_no, "box": [round(v, 4) for v in b], "kind": kind})

    p = doc.new_page(width=A4[0], height=A4[1])  # 1 text only
    p.insert_text((60, 120), "Veena Home — Autumn catalogue", fontsize=24)
    p.insert_textbox(pymupdf.Rect(60, 160, 535, 500), "Hand-finished pieces for every room. " * 25, fontsize=11)

    its = [item(n + k) for k in range(4)]; n += 4  # 2 scan, grey paper
    data, boxes = scan_page(its, (226, 223, 215), 2, seed=200)
    p = doc.new_page(width=A4[0], height=A4[1]); p.insert_image(p.rect, stream=data); key(2, its, boxes, "scan")

    its = [item(n + k) for k in range(6)]; n += 6  # 3 collage: one picture of six cells with white gutters + a numbered caption list
    W, H, g = 1500, 1000, 24
    col = Image.new("RGB", (W, H), "white")
    cw, ch = (W - 2 * g) // 3, (H - g) // 2
    boxes = []
    for k in range(6):
        x, y = (k % 3) * (cw + g), (k // 3) * (ch + g)
        col.paste(Image.new("RGB", (cw, ch), (90 + 20 * k, 120, 150 - 10 * k)), (x, y))
        col.paste(thing(300 + k, (cw - 40, ch - 40)), (x + 20, y + 20))
        boxes.append((40 + 515 * x / W, 60 + 343 * y / H, 40 + 515 * (x + cw) / W, 60 + 343 * (y + ch) / H))
    p = doc.new_page(width=A4[0], height=A4[1]); p.insert_image(pymupdf.Rect(40, 60, 555, 403), stream=jpg(col))
    for k, it in enumerate(its):
        p.insert_text((60, 440 + 22 * k), f"{k + 1}. {it['name']} — {it['caption']}", fontsize=9)
    key(3, its, [(a / A4[0], b / A4[1], c / A4[0], d / A4[1]) for a, b, c, d in boxes], "collage")

    its = [item(n + k) for k in range(9)]; n += 9  # 4 multi-column
    p = doc.new_page(width=A4[0], height=A4[1]); p.insert_text((40, 50), "Lighting & accents", fontsize=20)
    boxes = []
    for k, it in enumerate(its):
        x, y = 40 + (k % 3) * 180, 80 + (k // 3) * 250
        r = pymupdf.Rect(x, y, x + 160, y + 190)
        p.insert_image(r, stream=jpg(thing(400 + k, (480, 570))))
        caption(p, x, y + 196, it)
        boxes.append((r.x0 / A4[0], r.y0 / A4[1], r.x1 / A4[0], r.y1 / A4[1]))
    key(4, its, boxes, "columns")

    its = [item(n + k) for k in range(4)]; n += 4  # 5 rotated page (landscape spread stored portrait + /Rotate 90)
    p = doc.new_page(width=A4[0], height=A4[1])
    raw = []
    for k, it in enumerate(its):
        x, y = 60 + (k % 2) * 260, 80 + (k // 2) * 370
        r = pymupdf.Rect(x, y, x + 220, y + 290)
        p.insert_image(r, stream=jpg(thing(500 + k, (440, 580))))
        caption(p, x, y + 296, it)
        raw.append(r)
    p.set_rotation(90)
    vw, vh = p.rect.width, p.rect.height
    key(5, its, [((r * p.rotation_matrix).x0 / vw, (r * p.rotation_matrix).y0 / vh, (r * p.rotation_matrix).x1 / vw, (r * p.rotation_matrix).y1 / vh) for r in raw], "rotated")

    its = [item(n + k) for k in range(3)]; n += 3  # 6 sideways scan
    data, boxes = scan_page(its, (230, 226, 216), 1, rotate=90, seed=600)
    im = Image.open(io.BytesIO(data))
    p = doc.new_page(width=A4[0], height=A4[1])
    p.insert_image(p.rect, stream=jpg(im.resize((1240, 1754))))
    key(6, its, boxes, "sideways scan")

    its = [item(n + k) for k in range(4)]; n += 4  # 7 mosaic: four products touching in one picture (no gutters)
    W, H = 1200, 1200
    mo = Image.new("RGB", (W, H))
    boxes = []
    for k in range(4):
        x, y = (k % 2) * 600, (k // 2) * 600
        mo.paste(thing(700 + k, (600, 600)).filter(ImageFilter.GaussianBlur(0)), (x, y))
        boxes.append(((60 + 475 * x / W) / A4[0], (120 + 475 * y / H) / A4[1], (60 + 475 * (x + 600) / W) / A4[0], (120 + 475 * (y + 600) / H) / A4[1]))
    p = doc.new_page(width=A4[0], height=A4[1]); p.insert_text((60, 90), "Moodboard", fontsize=20)
    p.insert_image(pymupdf.Rect(60, 120, 535, 595), stream=jpg(mo))
    key(7, its, boxes, "mosaic")

    its = [item(n + k) for k in range(3)]; n += 3  # 8 tinted scan with a logo
    data, boxes = scan_page(its, (205, 214, 222), 3, seed=800)
    p = doc.new_page(width=A4[0], height=A4[1]); p.insert_image(p.rect, stream=data); key(8, its, boxes, "tinted scan")
    return doc.tobytes(garbage=3, deflate=True), ans


def iou(a, b):
    ix, iy = max(0, min(a[2], b[2]) - max(a[0], b[0])), max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u else 0


def score(cands, ans, use_ai=False):
    """Products found: an open picture whose box overlaps the answer box (IoU ≥ 0.4), one-to-one; parsed = name/code/size right on found ones."""
    found = parsed = 0
    by = {}
    for c in cands:
        if c["kind"] == "embedded" and c["status"] in ("candidate", "added") and c.get("pbox") and (use_ai or c.get("source") != "ai"):
            by.setdefault(c["page"], []).append(c)
    for a in ans:
        pool = by.get(a["page"], [])
        best = max(pool, key=lambda c: iou(c["pbox"], a["box"]), default=None)
        if best and iou(best["pbox"], a["box"]) >= 0.4:
            pool.remove(best)
            found += 1
            s = {**(best.get("pdf2") or {}), **{k: v for k, v in ((best.get("pdf2_ai") or {}) if use_ai else {}).items() if v}}
            parsed += (s.get("code") == a["code"]) + (s.get("size") == a["size"]) + ((s.get("name") or "").lower() == a["name"].lower())
    return {"recall": round(found / len(ans), 3), "found": found, "products": len(ans), "parsed": round(parsed / (3 * max(found, 1)), 3)}


class _Col:
    def __init__(self):
        self.rows = []

    def find_one(self, q, *a):
        return next((r for r in self.rows if all(r.get(k) == v for k, v in q.items() if not isinstance(v, dict))), None)

    def delete_many(self, q):
        self.rows = [r for r in self.rows if any(r.get(k) != v for k, v in q.items())]

    def insert_many(self, rows):
        self.rows += rows

    def update_one(self, q, u):
        for r in self.rows:
            if all(r.get(k) == v for k, v in q.items()):
                r.update(u["$set"])


class FakeDb:
    def __init__(self, cands):
        self.pdf2_pages, self.pdf_candidates = _Col(), _Col()
        self.pdf_candidates.rows = cands


def free_run(data):
    """The free tier end to end without the file store: worker pages → filters → pdf2_text (OCR, captions, codes, sizes) → candidates."""
    import pdf1_filters
    import pdf1_worker
    import pdf2_text
    doc = pymupdf.open(stream=data, filetype="pdf")
    real, pdf1_worker.store = pdf1_worker.store, lambda pool, base, d, m, img: ({"original": base, "card": base, "thumb": base}, [])
    try:
        cands, seen = [], {}
        for i, page in enumerate(doc):
            cands += pdf1_worker.read_page(doc, i, page, "pdf-local", seen, None)[0]
    finally:
        pdf1_worker.store = real
    pdf1_worker.mark_scans(cands)
    pdf1_filters.classify(cands, doc.page_count)
    db = FakeDb(cands)
    pdf2_text.run(db, {"id": "pdf-local"}, doc, cands)
    return cands, db


if __name__ == "__main__":
    data, ans = build()
    open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/fix1_complex.pdf", "wb").write(data)
    print(json.dumps({"bytes": len(data), "products": len(ans), "by_kind": {k: sum(a["kind"] == k for a in ans) for k in {a["kind"] for a in ans}}}))
