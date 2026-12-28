"""PDFX REQ-3001 — every font the books use ships with the code (backend/fonts, open licences: see fonts/FONTS.md). A font that can't be
loaded falls back to the bundled DejaVu, then to ReportLab's built-in Helvetica / Times, so a book never fails on a missing font.
STATUS records what each name resolved to (Book health)."""
import os

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
STATUS = {}  # name → {"file": <file> | None, "fallback": bool, "error": str | None}
FALLBACK = {"serif": ("DejaVuSerif.ttf", "Times-Roman"), "sans": ("DejaVuSans.ttf", "Helvetica"), "sansb": ("DejaVuSans-Bold.ttf", "Helvetica-Bold")}


def register(name, file, kind="sans"):
    """Register `name` from backend/fonts/<file>; on failure the bundled fallback (or a built-in face) under the same name. → the face name to use."""
    if name in STATUS:
        return STATUS[name]["face"]
    err = None
    for i, f in enumerate((file, FALLBACK[kind][0])):
        try:
            pdfmetrics.registerFont(TTFont(name, os.path.join(DIR, f)))
            STATUS[name] = {"file": f, "fallback": i > 0, "error": err, "face": name}
            return name
        except Exception as e:  # noqa: BLE001
            err = err or f"{f}: {type(e).__name__}"
    pdfmetrics.registerFont(pdfmetrics.Font(name, FALLBACK[kind][1], "WinAnsiEncoding"))  # the same name on a built-in face
    STATUS[name] = {"file": None, "fallback": True, "error": err, "face": name}
    return name


def pil(file, size):
    """PIL font from backend/fonts (DejaVuSans*.ttf / FreeSerif*.ttf…); Pillow's built-in font when it can't be loaded — a picture never fails on a font."""
    from PIL import ImageFont
    try:
        return ImageFont.truetype(os.path.join(DIR, file), size)
    except OSError:
        return ImageFont.load_default(size)


CJK = next((p for p in (os.path.join(DIR, "wqy-zenhei.ttc"),) if os.path.exists(p)), None)  # optional: drop a CJK font here to draw such names
