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


def near_text(lines, box):
    """PDF power-up: the caption lines under / inside a picture (for material words and the keyword category)."""
    x0, y0, x1, y1 = box
    return " ".join(t for t, (a, b, c, d), _ in lines if min(c, x1) - max(a, x0) > 0.25 * min(c - a, x1 - x0) and y0 - 4 < b < y1 + 90)


def page_lines(db, j, page, n, fresh):
    """Live text, or OCR for a scanned / image-only page (kept in pdf2_pages so a Re-read of another page doesn't OCR again)."""
    import pdf3_free
    lines = lines_of(page)
    if len(lines) >= 4 or not page.get_images(full=True):
        return lines, None, None
    old = None if n == fresh else db.pdf2_pages.find_one({"job_id": j["id"], "page": n, "ocr": {"$exists": True}}, {"_id": 0, "ocr": 1, "angle": 1})
    if old:
        return [(t, tuple(b), z) for t, b, z in old["ocr"]], pdf3_free.frame_fn(page, old.get("angle") or 0), old.get("angle") or 0
    got = pdf3_free.ocr_page(page)
    return got if got else (lines, None, None)


NUMBERED = re.compile(r"^\s*(\d{1,2})[.)]\s+(.+)$")


def numbered(cands, lines):
    """PDF power-up: a collage cut into N pictures + a numbered caption list of N lines → {candidate id: caption}, in reading order."""
    rows = [(int(m.group(1)), m.group(2)) for m in (NUMBERED.match(t) for t, _, _ in lines) if m]
    out = {}
    groups = {}
    for c in cands:
        if c.get("split") and c.get("pbox"):
            groups.setdefault(c.get("split_of"), []).append(c)
    for g in groups.values():
        if len(g) == len(rows) and [n for n, _ in rows] == list(range(1, len(rows) + 1)):
            h = min(c["pbox"][3] - c["pbox"][1] for c in g) / 2
            g = sorted(g, key=lambda c: (round(c["pbox"][1] / h), c["pbox"][0]))
            out.update({c["id"]: t for c, (_, t) in zip(g, rows)})
    return out


def from_caption(t):
    cut = min([m.start() for m in (CODE.search(t), ROUND.search(t), LABELLED.search(t), PLAIN.search(t)) if m] + [len(t)])
    name = t[:cut].strip(" -—–·:|?")
    return {"name": name[:70] if re.search(r"[A-Za-z]{3}", name) else None, "size": size_of(t), "code": code_of(t)}


def run(db, j, doc, cands, fresh=None):
    """Worker hook: store page words + index, then each candidate's free suggestion (category from index page / heading / keywords, name, size,
    code, material, confidence). Scanned pages are read with OCR first."""
    import pdf3_free
    pages, info = {}, {}
    for i, page in enumerate(doc):
        n = i + 1
        lines, frame, angle = page_lines(db, j, page, n, fresh)
        pages[n] = [t for t, _, _ in lines]
        boxes = {}
        for im in page.get_image_info(xrefs=True):
            if im.get("xref"):
                boxes.setdefault(im["xref"], im["bbox"])
        big = max((s for _, _, s in lines), default=0)
        heading = None if frame else next((t for t, _, s in lines if s >= big - 0.5 and big >= 14 and not size_of(t) and not SKIP_NAME.search(t)), None)
        info[n] = {"lines": lines, "boxes": boxes, "heading": heading, "frame": frame, "angle": angle, "w": page.rect.width, "h": page.rect.height}
    idx = index_map(pages)
    rows = []
    for n, lines in pages.items():
        words = " ".join(lines)
        rows.append({"job_id": j["id"], "page": n, "words": words[:2000], "has_text": len(re.findall(r"[A-Za-z]{3,}", words)) >= 5, "heading": info[n]["heading"],
                     "index": n not in idx and len([x for x in lines if INDEX_LINE.match(x)]) >= 2 and any(re.search(r"\b(index|contents)\b", x, re.I) for x in lines[:6]),
                     "category": idx.get(n), "w": info[n]["w"], "h": info[n]["h"],
                     **({"ocr": [[t, list(b), z] for t, b, z in info[n]["lines"]], "angle": info[n]["angle"]} if info[n]["frame"] else {})})
    db.pdf2_pages.delete_many({"job_id": j["id"]})
    if rows:
        db.pdf2_pages.insert_many(rows)
    listed = {}
    for n, p in info.items():
        listed.update(numbered([c for c in cands if c["page"] == n], p["lines"]))
    for c in cands:
        p = info.get(c["page"], {})
        box = (c.get("bbox") or p.get("boxes", {}).get(c.get("xref"))) if c["kind"] == "embedded" else None  # FIX1: crops of scanned pages carry their own box
        if box and p.get("frame"):
            box = p["frame"](box)  # OCR lines are in the upright frame of the scan
        ls = p.get("lines", [])
        name = near_name(ls, box, p.get("heading")) if box else None
        around = f"{name or ''} {near_text(ls, box) if box else ''}"
        by_name = pdf3_free.category_of(name)  # the picture's own name beats the page heading (a cushion on a 'Lighting' page is a Cushion)
        cat = idx.get(c["page"]) or by_name or (singular(p["heading"]) if p.get("heading") else None)
        guess = None if cat else pdf3_free.category_of(around)
        s = {"category": cat or guess, "name": name, "size": near_size(ls, box), "code": near_code(ls, box), "material": pdf3_free.material_of(around),
             "from": "index" if idx.get(c["page"]) else "name" if by_name else "heading" if cat else "keywords" if guess else None, "ocr": bool(p.get("frame"))}
        if c["id"] in listed:
            s.update({k: v for k, v in from_caption(listed[c["id"]]).items() if v})
            s["category"] = idx.get(c["page"]) or pdf3_free.category_of(s.get("name")) or s["category"]
            s["material"] = s["material"] or pdf3_free.material_of(listed[c["id"]])
        s["confidence"] = pdf3_free.confidence(s)
        db.pdf_candidates.update_one({"id": c["id"]}, {"$set": {"pdf2": s}})
