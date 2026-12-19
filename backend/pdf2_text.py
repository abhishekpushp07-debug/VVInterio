"""PDF2 free processor (pure + one worker hook): page words → suggested category / name / size per picture; never prices (REQ-1751/1757).
Called from pdf1_worker.process for jobs with a `pdf2` block, after the PDF1 candidates are stored."""
import re

PRICE = re.compile(r"\b(?:mrp|price|offer|deal)\b\s*[:.\-]?\s*(?:₹|rs\.?|inr)?\s*\d[\d,]*(?:\.\d+)?(?:\s*/-)?"
                   r"|(?:₹|\brs\.?|\binr\b|\$|€|£)\s*[:.\-]?\s*\d[\d,]*(?:\.\d+)?(?:\s*/-)?"
                   r"|\b\d[\d,]*(?:\.\d+)?\s*(?:/-|\b(?:rupees|inr)\b)"
                   r"|\b\d{1,3}(?:,\d{2,3})+(?:\.\d+)?\b(?!\s*(?:mm|cm|x|×))", re.I)  # last: Indian-grouped amounts whose ₹ didn't survive
NUM = r"(\d+(?:\.\d+)?)"
UNIT = r"\s*(mm|cm|m|in|inch|inches|ft|\"|”)?"
LABELLED = re.compile(rf"\bW\s*[:.]?\s*{NUM}{UNIT}\s*[x×*,/]?\s*D\s*[:.]?\s*{NUM}{UNIT}(?:\s*[x×*,/]?\s*H\s*[:.]?\s*{NUM}{UNIT})?", re.I)
ROUND = re.compile(rf"[Øø⌀]\s*{NUM}{UNIT}\s*[x×*,/]?\s*H\s*[:.]?\s*{NUM}{UNIT}", re.I)  # FIX1: Ø18 × H32 cm (round items: w = d = Ø)
CODE = re.compile(r"\b([A-Z]{1,4}[-/ ]?\d{2,5}[A-Z]?)\b")  # FIX1: product codes — MD-104, VS 204, TR310A
PLAIN = re.compile(rf"(?<![\d.]){NUM}\s*[x×*]\s*{NUM}(?:\s*[x×*]\s*{NUM})?{UNIT}", re.I)
INDEX_LINE = re.compile(r"^\s*([A-Za-z][A-Za-z &/'’-]{2,40}?)\s*(?:\.{2,}|…+|·+|-{2,}|\s)\s*(?:p\.?|pages?)?\s*(\d{1,3})\s*(?:(?:[–—\-·~]|to)\s*(\d{1,3}))?\s*$")
SKIP_NAME = re.compile(r"^(page|p\.)\s*\d+$|^\d+$|www\.|@|\.com\b|catalog|catalogue|collection\s*\d{4}", re.I)
FACTOR = {"mm": 0.1, "cm": 1, "m": 100, "in": 2.54, "inch": 2.54, "inches": 2.54, "\"": 2.54, "”": 2.54, "ft": 30.48}


def no_prices(text):
    return PRICE.sub("", text or "")


def to_cm(vals, unit):
    vals = [float(v) for v in vals if v]
    u = (unit or "").lower()
    f = FACTOR.get(u) if u else (0.1 if max(vals) > 400 else 1)
    return [round(v * f, 1) for v in vals]


def size_of(text):
    """{'w','d','h'} in cm from 'W 2100 × D 900 × H 850 mm', '210×90×85 cm', '210 x 90 cm' … or None."""
    t = no_prices(text)
    r = ROUND.search(t)
    m = LABELLED.search(t)
    if r and not m:
        unit = r.group(4) or r.group(2)
        vals = to_cm([r.group(1), r.group(1), r.group(3)], unit)
    elif m:
        g = m.groups()
        unit = next((u for u in (g[5], g[3], g[1]) if u), None)
        vals = to_cm([g[0], g[2], g[4]], unit)
    else:
        m = PLAIN.search(t)
        if not m:
            return None
        vals = to_cm([m.group(1), m.group(2), m.group(3)], m.group(4))
    if not vals or not all(5 <= v <= 1000 for v in vals):
        return None
    return dict(zip(("w", "d", "h"), vals))


def singular(name):
    words = name.strip().split()
    if not words:
        return name
    w = words[-1]
    lw = w.lower()
    if lw.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif lw.endswith(("ches", "shes", "xes", "sses")):
        w = w[:-2]
    elif lw.endswith("s") and not lw.endswith(("ss", "us", "is")) and len(w) > 3:
        w = w[:-1]
    return " ".join(words[:-1] + [w])


def index_map(pages):
    """pages: {n: [line text]} → {page n: category} from index / contents pages ('Sofas …… 12–18', 'TV cabinets 21')."""
    out = {}
    for n, lines in pages.items():
        hits = [m for m in (INDEX_LINE.match(x) for x in lines) if m]
        titled = any(re.search(r"\b(index|contents)\b", x, re.I) for x in lines[:6])
        if len(hits) < (2 if titled else 4):
            continue
        rows = sorted(((int(m.group(2)), int(m.group(3)) if m.group(3) else None, singular(m.group(1).strip(" .-"))) for m in hits), key=lambda r: r[0])
        for i, (a, b, name) in enumerate(rows):
            end = b or (rows[i + 1][0] - 1 if i + 1 < len(rows) else a)
            for p in range(a, min(end, a + 60) + 1):
                out.setdefault(p, name)
    return out


def lines_of(page):
    """[(text, bbox, font size)] of a page (prices removed)."""
    out = []
    for b in page.get_text("dict").get("blocks", []):
        for ln in b.get("lines", []):
            t = no_prices(" ".join(s["text"] for s in ln.get("spans", []))).strip(" |•·-–")
            if t:
                out.append((" ".join(t.split()), ln["bbox"], max((s.get("size", 0) for s in ln["spans"]), default=0)))
    return out


def near_name(lines, box, heading):
    """The caption closest to the picture (below, then above), skipping sizes, page numbers and the heading."""
    if not box:
        return None
    x0, y0, x1, y1 = box
    best = None
    for t, (a, b, c, d), _ in lines:
        if t == heading or size_of(t) or SKIP_NAME.search(t) or len(t) < 3 or len(t) > 70 or not re.search(r"[A-Za-z]{3}", t):
            continue
        if min(c, x1) - max(a, x0) < 0.25 * min(c - a, x1 - x0):
            continue
        gap = b - y1 if b >= y1 - 2 else (y0 - d) * 1.6 if d <= y0 + 2 else None
        if gap is not None and gap < 140 and (best is None or gap < best[0]):
            best = (gap, t)
    return best and best[1]


def code_of(text):
    t = PLAIN.sub(" ", LABELLED.sub(" ", ROUND.sub(" ", no_prices(text))))  # sizes out first, so W 48 / H 600 never read as codes
    m = CODE.search(t)
    return m.group(1).replace(" ", "-") if m and not re.fullmatch(r"[A-Z]?\d+", m.group(1)) else None


def near_code(lines, box):
    """FIX1: the product code on the caption lines right under / beside the picture."""
    if not box:
        return None
    x0, y0, x1, y1 = box
    best = None
    for t, (a, b, c, d), _ in lines:
        k = code_of(t)
        if k and min(c, x1) - max(a, x0) > 0 and -40 < b - y1 < 200 and (best is None or b - y1 < best[0]):
            best = (b - y1, k)
    return best and best[1]


def near_size(lines, box):
    if not box:
        return None
    x0, y0, x1, y1 = box
    best = None
    for t, (a, b, c, d), _ in lines:
        s = size_of(t)
        if s and min(c, x1) - max(a, x0) > 0 and -40 < b - y1 < 200 and (best is None or b - y1 < best[0]):
            best = (b - y1, s)
    return best and best[1]


def run(db, j, doc, cands):
    """Worker hook: store page words + index, then each candidate's free suggestion (category from index page / heading, name, size)."""
    pages, info = {}, {}
    for i, page in enumerate(doc):
        n = i + 1
        lines = lines_of(page)
        pages[n] = [t for t, _, _ in lines]
        boxes = {}
        for im in page.get_image_info(xrefs=True):
            if im.get("xref"):
                boxes.setdefault(im["xref"], im["bbox"])
        big = max((s for _, _, s in lines), default=0)
        heading = next((t for t, _, s in lines if s >= big - 0.5 and big >= 14 and not size_of(t) and not SKIP_NAME.search(t)), None)
        info[n] = {"lines": lines, "boxes": boxes, "heading": heading}
    idx = index_map(pages)
    rows = []
    for n, lines in pages.items():
        words = " ".join(lines)
        rows.append({"job_id": j["id"], "page": n, "words": words[:2000], "has_text": len(re.findall(r"[A-Za-z]{3,}", words)) >= 5, "heading": info[n]["heading"],
                     "index": n not in idx and len([x for x in lines if INDEX_LINE.match(x)]) >= 2 and any(re.search(r"\b(index|contents)\b", x, re.I) for x in lines[:6]),
                     "category": idx.get(n)})
    db.pdf2_pages.delete_many({"job_id": j["id"]})
    if rows:
        db.pdf2_pages.insert_many(rows)
    for c in cands:
        p = info.get(c["page"], {})
        box = (c.get("bbox") or p.get("boxes", {}).get(c.get("xref"))) if c["kind"] == "embedded" else None  # FIX1: crops of scanned pages carry their own box
        cat = idx.get(c["page"]) or (singular(p["heading"]) if p.get("heading") else None)
        s = {"category": cat, "name": near_name(p.get("lines", []), box, p.get("heading")) if box else None, "size": near_size(p.get("lines", []), box),
             "code": near_code(p.get("lines", []), box),
             "from": "index" if idx.get(c["page"]) else "heading" if cat else None}
        db.pdf_candidates.update_one({"id": c["id"]}, {"$set": {"pdf2": s}})
