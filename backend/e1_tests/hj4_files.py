"""HJ4 fixture files → /app/memory/product/hj4/files (exact, reproducible; no network, no AI).
Pictures (distinct pHash each), one near copy, a too-small one, a non-picture, a HEIC, a 2-page catalogue PDF (page 1 embedded photos with captions,
page 2 a scanned page — one raster with photos and printed captions, so the free reader must OCR it) and a broken PDF."""
import io
import os

import fitz
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

D = "/app/memory/product/hj4/files"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def pic(seed, w, h):
    """A smooth, colourful, object-like picture; every seed gives a clearly different pHash."""
    r = np.random.default_rng(seed)
    base = r.integers(40, 220, (6, 6, 3)).astype(np.uint8)
    im = Image.fromarray(base).resize((w, h), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    for _ in range(5):
        x, y = int(r.integers(0, w * 0.7)), int(r.integers(0, h * 0.7))
        s = int(r.integers(min(w, h) // 6, min(w, h) // 2))
        c = tuple(int(v) for v in r.integers(0, 255, 3))
        (d.ellipse if r.random() < 0.5 else d.rectangle)([x, y, x + s, y + s], fill=c)
    return im.filter(ImageFilter.GaussianBlur(2))


def jpg(im, q=90):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q)
    return b.getvalue()


def main():
    os.makedirs(D, exist_ok=True)
    lamp = pic(41, 1200, 900)
    lamp.save(f"{D}/brass-table-lamp.jpg", quality=90)
    lamp.resize((1180, 885)).save(f"{D}/near-brass-table-lamp.jpg", quality=80)  # same picture, re-saved smaller → near duplicate
    pic(42, 900, 900).save(f"{D}/ceramic-vase.png")
    pic(43, 720, 650).save(f"{D}/wall-mirror-small.jpg", quality=90)  # short side 650 → accepted with "small picture"
    pic(44, 520, 400).save(f"{D}/tiny-tray.jpg", quality=90)  # short side 400 → refused
    pic(45, 1000, 800).save(f"{D}/IMG_2041.jpg", quality=90)  # camera name → no guess, no title
    open(f"{D}/not-a-picture.jpg", "wb").write(b"this is not a picture\n" * 50)
    import pillow_heif
    pillow_heif.register_heif_opener()
    pic(46, 1000, 1000).save(f"{D}/wall-sconce.heic")
    doc = fitz.open()
    p = doc.new_page(width=595, height=842)
    p.insert_text((40, 60), "VV Decor Catalogue 2026", fontsize=20)
    for n, (seed, cap) in enumerate([(51, "Brass table lamp"), (52, "Ceramic vase"), (53, "Wall mirror round")]):
        y = 90 + n * 240
        p.insert_image(fitz.Rect(40, y, 340, y + 210), stream=jpg(pic(seed, 900, 630)))
        p.insert_text((360, y + 100), cap, fontsize=16)
    scan = Image.new("RGB", (1240, 1754), (246, 244, 238))  # A4 at 150 dpi, like a phone scan
    d = ImageDraw.Draw(scan)
    f = ImageFont.truetype(FONT, 44)
    for n, (seed, cap) in enumerate([(61, "Brass urli bowl"), (62, "Wall clock wooden")]):
        y = 120 + n * 800
        scan.paste(pic(seed, 900, 600), (170, y))
        d.text((170, y + 630), cap, fill=(30, 30, 30), font=f)
    p2 = doc.new_page(width=595, height=842)
    p2.insert_image(p2.rect, stream=jpg(scan.rotate(0.6, fillcolor=(246, 244, 238)), 85))
    doc.save(f"{D}/decor-catalogue.pdf")
    open(f"{D}/broken.pdf", "wb").write(b"%PDF-1.4\n%broken\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<<>>\n%%EOF")
    print(sorted(os.listdir(D)))


if __name__ == "__main__":
    main()
