import io
import random

import pymupdf as fitz
import numpy as np
from PIL import Image


def photo(seed, w=800, h=600):
    """A textured 'product photo' (distinct perceptual hash per seed)."""
    rnd = np.random.default_rng(seed)
    small = rnd.integers(0, 255, (6, 8, 3), dtype=np.uint8)
    img = Image.fromarray(small).resize((w, h), Image.BICUBIC)
    b = io.BytesIO()
    img.save(b, "JPEG", quality=90)
    return b.getvalue()


def make_pdf(pages=10, per_page=2, logo=True, icons=True, seed=1):
    """tscheck catalogue: per page `per_page` photos, a repeated 1200×300 header banner and a 64 px icon."""
    doc = fitz.open()
    banner = photo(999_999, 1200, 300)
    for i in range(pages):
        pg = doc.new_page(width=595, height=842)
        pg.insert_text((40, 40), f"tscheck catalogue page {i + 1}", fontsize=14)
        if logo:
            pg.insert_image(fitz.Rect(40, 50, 555, 180), stream=banner)
        for k in range(per_page):
            pg.insert_image(fitz.Rect(40, 200 + k * 300, 555, 480 + k * 300), stream=photo(seed * 10_000 + i * 10 + k))
        if icons:
            pg.insert_image(fitz.Rect(500, 790, 540, 830), stream=photo(seed * 77_777 + i, 64, 64))
    return doc.tobytes()


def encrypted_pdf():
    doc = fitz.open()
    doc.new_page().insert_text((50, 50), "tscheck secret")
    return doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="tscheck", owner_pw="tscheck-owner")


def broken_pdf():
    return b"%PDF-1.7\n" + bytes(random.Random(3).getrandbits(8) for _ in range(5000))
