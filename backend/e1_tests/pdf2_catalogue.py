"""PDF2 test catalogues (generated, no real vendor content):
- catalogue(path, pages=100): cover + 'Contents' index page (Sofas 3–22 …), product pages with a big heading, two pictures each with a name and a size
  ('W 2100 × D 900 × H 850 mm' or '210 × 90 × 85 cm'), a repeated logo on every page, a footer, one '₹ 45,000' price on p.13 and 'About us' pages at the end.
- scanned(path, pages=6): pages that are only one picture (no text layer) — for Improve with AI's thumbnail path.
  python e1_tests/pdf2_catalogue.py /tmp/pdf2_fixture   → writes vv_test_catalogue.pdf (100 pages) + vv_scanned.pdf"""
import io
import os
import random
import sys

import pymupdf as fitz
from PIL import Image, ImageDraw

SECTIONS = [("Sofas", "Sofa", ["Aria 3-seater", "Bela L-shaped", "Cora 2-seater", "Dina recliner"]), ("TV cabinets", "TV cabinet", ["Lumo wall unit", "Nara low console"]),
            ("Centre tables", "Centre table", ["Orbit round table", "Slate coffee table"]), ("False ceilings", "False ceiling", ["Cove gypsum", "Wood batten ceiling"]),
            ("Wardrobes", "Wardrobe", ["Sliding 3-door", "Hinged 4-door"]), ("Dining tables", "Dining table", ["Teak 6-seater", "Marble 4-seater"])]
SIZES = {"Sofa": (210, 90, 85), "TV cabinet": (180, 40, 45), "Centre table": (100, 60, 42), "False ceiling": (300, 240, 15), "Wardrobe": (180, 60, 210), "Dining table": (180, 90, 75)}


FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts", "DejaVuSans.ttf")  # has ₹ and –


def text(pg, at, t, size):
    pg.insert_text(at, t, fontsize=size, fontname="dejavu", fontfile=FONT)


def jpg(seed, w=600, h=450, scan_text=None):
    r = random.Random(seed)
    im = Image.new("RGB", (w, h), tuple(r.randint(40, 230) for _ in range(3)))
    d = ImageDraw.Draw(im)
    for _ in range(14):
        x, y = r.randint(0, w - 40), r.randint(0, h - 40)
        d.rectangle([x, y, x + r.randint(30, w // 2), y + r.randint(30, h // 2)], fill=tuple(r.randint(0, 255) for _ in range(3)))
    if scan_text:
        d.rectangle([0, h - 60, w, h], fill=(250, 250, 250))
        d.text((20, h - 45), scan_text, fill=(20, 20, 20))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=80)
    return b.getvalue()


def plan(pages):
    body = pages - 2 - 3  # cover, index, 3 about pages
    each = body // len(SECTIONS)
    out, p = [], 3
    for i, (plural, one, names) in enumerate(SECTIONS):
        n = each + (body - each * len(SECTIONS) if i == len(SECTIONS) - 1 else 0)
        out.append((plural, one, names, p, p + n - 1))
        p += n
    return out


def catalogue(path, pages=100):
    doc = fitz.open()
    logo = jpg(9999, 360, 120)
    secs = plan(pages)
    W, H = 595, 842

    def page_with_logo():
        pg = doc.new_page(width=W, height=H)
        pg.insert_image(fitz.Rect(40, 24, 160, 64), stream=logo)
        return pg

    pg = page_with_logo()
    text(pg, (60, 300), "VV Test Furniture", 34)
    text(pg, (60, 340), "Catalogue 2026 — generated for testing", 14)
    pg = page_with_logo()
    text(pg, (60, 120), "Contents", 26)
    for k, (plural, _, _, a, b) in enumerate(secs):
        text(pg, (60, 170 + 30 * k), f"{plural} .......... {a}–{b}", 14)
    pg.insert_text((60, 170 + 30 * len(secs)), f"About us .......... {pages - 2}–{pages}", fontsize=14)
    seed = 0
    for plural, one, names, a, b in secs:
        for n in range(a, b + 1):
            pg = page_with_logo()
            text(pg, (200, 52), plural, 24)
            for slot in range(2):
                seed += 1
                top = 100 + slot * 350
                pg.insert_image(fitz.Rect(60, top, 460, top + 300), stream=jpg(seed))
                name = f"{names[(n + slot) % len(names)]} {n}{'ab'[slot]}"
                w, d, h = SIZES[one]
                size = f"W {w * 10} × D {d * 10} × H {h * 10} mm" if slot == 0 else f"{w} × {d} × {h} cm"
                text(pg, (60, top + 318), name, 12)
                text(pg, (60, top + 334), size, 10)
                if n == 13 and slot == 0:
                    text(pg, (330, top + 318), "₹ 45,000", 12)
                    text(pg, (330, top + 334), "MRP Rs. 52,000/-", 10)
            text(pg, (60, 820), f"www.vvtest.example · p. {n}", 8)
    for n in range(pages - 2, pages + 1):
        pg = page_with_logo()
        text(pg, (60, 120), "About us", 24)
        text(pg, (60, 160), "A generated test catalogue. Designed and made for testing only.", 11)
        text(pg, (60, 820), f"www.vvtest.example · p. {n}", 8)
    doc.save(path)
    return path


def scanned(path, pages=6):
    doc = fitz.open()
    for n in range(pages):
        pg = doc.new_page(width=595, height=842)
        pg.insert_image(fitz.Rect(0, 0, 595, 842), stream=jpg(5000 + n, 900, 1270, scan_text=f"Scanned sofa page {n + 1} — Aria 3-seater 210 x 90 x 85 cm"))
    doc.save(path)
    return path


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/pdf2_fixture"
    os.makedirs(out, exist_ok=True)
    print(catalogue(os.path.join(out, "vv_test_catalogue.pdf")), scanned(os.path.join(out, "vv_scanned.pdf")))
