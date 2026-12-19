"""FIX1 PDF power-up, free tier: page boxes as fractions of the page as shown, local Tesseract OCR (eng+hin) for scanned / image-only
pages — sideways scans are turned upright first (Tesseract OSD) — keyword category guess, material words and a free confidence score."""
import io
import re
import shutil
import subprocess
import tempfile

import pymupdf as fitz
from PIL import Image

OCR_DPI = 200
LANGS = "eng+hin"
MATERIALS = ["solid wood", "mango wood", "sheesham", "teak", "oak", "walnut", "ash", "beech", "rosewood", "acacia", "bamboo", "rattan", "cane", "wicker", "jute",
             "marble", "granite", "terrazzo", "travertine", "stone", "brass", "copper", "bronze", "iron", "steel", "stainless steel", "aluminium", "chrome", "gold",
             "glass", "ceramic", "porcelain", "terracotta", "concrete", "velvet", "linen", "cotton", "wool", "silk", "leather", "boucle", "suede", "fabric",
             "mdf", "plywood", "veneer", "laminate", "lacquer", "resin", "acrylic", "marble finish", "matte", "gloss"]
MAT_RX = re.compile(r"\b(" + "|".join(sorted(map(re.escape, MATERIALS), key=len, reverse=True)) + r")\b", re.I)
CATEGORIES = {"Sofa": ["sofa", "couch", "sectional", "loveseat", "settee"], "Armchair": ["armchair", "lounge chair", "accent chair", "recliner"],
              "Chair": ["chair"], "Dining table": ["dining table"], "Coffee table": ["coffee table", "centre table", "center table"],
              "Side table": ["side table", "end table", "nightstand", "bedside"], "Console": ["console"], "Table": ["table", "desk"], "Bed": ["bed"],
              "Wardrobe": ["wardrobe", "almirah"], "TV unit": ["tv unit", "tv cabinet", "media unit"], "Sideboard": ["sideboard", "buffet", "credenza"],
              "Cabinet": ["cabinet", "chest", "dresser"], "Shelf": ["shelf", "bookcase", "rack"], "Stool": ["stool", "pouf", "ottoman"], "Bench": ["bench"],
              "Pendant": ["pendant", "chandelier", "hanging light"], "Lamp": ["lamp", "sconce", "light"], "Rug": ["rug", "carpet", "dhurrie", "kilim"],
              "Curtain": ["curtain", "drape", "blind"], "Cushion": ["cushion", "pillow", "throw"], "Vase": ["vase", "urn"], "Planter": ["planter", "pot"],
              "Mirror": ["mirror"], "Clock": ["clock"], "Wall art": ["art", "painting", "print", "frame"], "Tile": ["tile"], "Wallpaper": ["wallpaper"]}


def frac(page, rect):
    """A rect in PDF (unrotated) coordinates → [x0, y0, x1, y1] as fractions of the page as shown."""
    r = fitz.Rect(rect) * page.rotation_matrix
    w, h = page.rect.width, page.rect.height
    return [round(max(0, min(1, v)), 4) for v in (r.x0 / w, r.y0 / h, r.x1 / w, r.y1 / h)]


def material_of(text):
    m = MAT_RX.search(text or "")
    return m.group(1).lower() if m else None


def category_of(text):
    t = f" {(text or '').lower()} "
    for cat, words in CATEGORIES.items():
        if any(re.search(rf"\b{re.escape(w)}s?\b", t) for w in words):
            return cat
    return None


def confidence(s):
    """Free confidence 0..1 from what the page told us about a picture; < 0.6 shows as 'Needs review'."""
    return round(min(0.95, 0.35 + 0.2 * bool(s.get("name")) + 0.15 * bool(s.get("category")) + 0.15 * bool(s.get("size"))
                     + 0.1 * bool(s.get("code")) + 0.05 * bool(s.get("material"))), 2)


def available():
    return bool(shutil.which("tesseract"))


def tsv(img, psm=3):
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        img.save(f.name)
        out = subprocess.run(["tesseract", f.name, "stdout", "-l", LANGS, "--psm", str(psm), "tsv"], capture_output=True, text=True, timeout=120)
    rows = [r.split("\t") for r in out.stdout.splitlines()[1:]]
    return [r for r in rows if len(r) == 12 and r[11].strip() and float(r[10] or -1) > 30]


def osd_angle(img):
    """Degrees to turn the page clockwise so its text reads upright (0 when Tesseract can't tell)."""
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        img.save(f.name)
        out = subprocess.run(["tesseract", f.name, "stdout", "--psm", "0"], capture_output=True, text=True, timeout=60)
    m = re.search(r"Rotate:\s*(\d+)", out.stdout)
    return int(m.group(1)) if m else 0


def ocr_page(page):
    """→ (lines [(text, bbox, size)] in the upright frame, to_frame(rect) mapping PDF rects into that frame) or None when OCR is unavailable."""
    if not available():
        return None
    pix = page.get_pixmap(dpi=OCR_DPI)
    img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L")
    angle = osd_angle(img)
    words = tsv(img.rotate(-angle, expand=True) if angle else img)
    k = 72 / OCR_DPI
    lines = {}
    for r in sorted(words, key=lambda r: (r[2], r[3], r[4], int(r[6]))):
        x, y, w, h = (int(v) for v in r[6:10])
        segs = lines.setdefault((r[2], r[3], r[4]), [])
        last = segs[-1] if segs else None
        if last and x - last["box"][2] < 2.5 * max(h, last["box"][3] - last["box"][1]):  # a wide gap = the next column's caption
            last["words"].append(r[11])
            b = last["box"]
            last["box"] = [b[0], min(b[1], y), x + w, max(b[3], y + h)]
        else:
            segs.append({"words": [r[11]], "box": [x, y, x + w, y + h]})
    out = [(" ".join(v["words"]), tuple(c * k for c in v["box"]), (v["box"][3] - v["box"][1]) * k / 0.72) for segs in lines.values() for v in segs
           if (v["box"][3] - v["box"][1]) * k < 40]  # a 'line' taller than 40 pt is a photo read as text
    return out, frame_fn(page, angle), angle


def frame_fn(page, angle):
    vw, vh = page.rect.width, page.rect.height  # the page as shown, in points

    def to_frame(rect):
        r = fitz.Rect(rect) * page.rotation_matrix
        pts = [(r.x0, r.y0), (r.x1, r.y1)]
        if angle == 90:
            pts = [(vh - y, x) for x, y in pts]
        elif angle == 180:
            pts = [(vw - x, vh - y) for x, y in pts]
        elif angle == 270:
            pts = [(y, vw - x) for x, y in pts]
        (a, b), (c, d) = pts
        return (min(a, c), min(b, d), max(a, c), max(b, d))
    return to_frame
