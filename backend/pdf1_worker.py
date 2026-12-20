"""PDF1 worker — a separate, niced process (started by pdf1.spawn) so page rendering never touches the API event loop.
Claims queued PDF jobs one at a time; per page: every embedded picture at original quality + a 150 dpi page image, with thumb/card copies;
then pdf1_filters.classify marks small, near-duplicate and repeated (logo/header) pictures as filtered. Exits when nothing is queued."""
import io
import os
import json
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(HERE, ".env"))
import pymupdf as fitz  # noqa: E402
from PIL import Image  # noqa: E402
from pymongo import MongoClient, ReturnDocument  # noqa: E402

from pdf1_filters import classify, phash  # noqa: E402
from storage import APP_NAME, get_object, put_object  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
NATIVE = {"jpeg": "image/jpeg", "jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
STALE_S = 120
PAUSE = 0.02  # yield the CPU between pages (Q-1383)


def now():
    return datetime.now(timezone.utc).isoformat()


def webp(img, side, q):
    d = img.copy()
    d.thumbnail((side, side), Image.LANCZOS)
    if d.mode not in ("RGB", "RGBA"):
        d = d.convert("RGBA" if "A" in d.mode or d.mode == "P" else "RGB")
    b = io.BytesIO()
    d.save(b, "WEBP", quality=q, method=4)
    return b.getvalue()


def picture(doc, xref):
    """Embedded picture bytes at original quality (native JPEG/PNG/WebP kept as is; other codecs → lossless PNG) and a PIL image."""
    d = doc.extract_image(xref)
    data, mime = d["image"], NATIVE.get(d["ext"].lower())
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception:
        img = None
    if not mime or img is None:
        pix = fitz.Pixmap(doc, xref)
        if pix.n - pix.alpha >= 4:
            pix = fitz.Pixmap(fitz.csRGB, pix)
        data, mime = pix.tobytes("png"), "image/png"
        img = Image.open(io.BytesIO(data))
        img.load()
    return data, mime, img


def put(path, data, mime):
    """The object store sometimes answers 500 under load — retry any failure a few times before the job stops."""
    for attempt in range(5):
        try:
            return put_object(path, data, mime)
        except Exception:
            if attempt == 4:
                raise
            time.sleep(1.5 * (attempt + 1))


def store(pool, base, data, mime, img):
    ext = mime.split("/")[1]
    paths = {"original": f"{base}/original.{ext}", "card": f"{base}/card.webp", "thumb": f"{base}/thumb.webp"}
    futs = [pool.submit(put, paths["original"], data, mime), pool.submit(put, paths["card"], webp(img, 1024, 78), "image/webp"),
            pool.submit(put, paths["thumb"], webp(img, 320, 66), "image/webp")]
    return paths, futs


def jpeg(img):
    b = io.BytesIO()
    img.convert("RGB").save(b, "JPEG", quality=88)
    return b.getvalue()


def bands(profile, gap, minlen):
    """Runs of 'ink' in a 1-D profile separated by ≥ gap blank cells → [(start, end)]."""
    out, start, blank = [], None, 0
    for i, v in enumerate(list(profile) + [0] * gap):
        if v:
            start, blank = (i if start is None else start), 0
        elif start is not None:
            blank += 1
            if blank >= gap:
                if i - blank + 1 - start >= minlen:
                    out.append((start, i - blank + 1))
                start, blank = None, 0
    return out


def trim(sub):
    """Shrink a block to its dense rows / columns, so the caption printed under a photo stays outside the photo's box."""
    import numpy as np
    rows, cols = np.where(sub.mean(1) > 0.8)[0], np.where(sub.mean(0) > 0.8)[0]
    if not len(rows) or not len(cols):
        return None
    return rows[0], rows[-1] + 1, cols[0], cols[-1] + 1


def cut(small):
    H, W = small.shape
    out = []
    for y0, y1 in bands(small.sum(1) > 0.01 * W, max(3, H // 60), max(4, H // 12)):
        for x0, x1 in bands(small[y0:y1].sum(0) > 0.02 * (y1 - y0), max(3, W // 80), max(4, W // 10)):
            sub = small[y0:y1, x0:x1]
            t = trim(sub) if sub.mean() > 0.25 else None  # photos are dense; paragraphs of text are not
            if t and (t[1] - t[0]) * (t[3] - t[2]) >= 0.03 * W * H:
                out.append((x0 + t[2], y0 + t[0], x0 + t[3], y0 + t[1]))
    return out


def boxes_of(img):
    """FIX1 XY-cut on a scanned page / collage: blank rows split bands, blank columns split each band; thin text lines are dropped.
    'Blank' is the paper colour (white, grey or tinted) — or pure white, for a collage whose gutters are white."""
    import numpy as np
    g = img.convert("L")
    sc = 300 / max(g.size)
    a = np.asarray(g.resize((max(1, int(g.width * sc)), max(1, int(g.height * sc))))).astype(int)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    best = []
    for paper in (int(np.percentile(edge, 90)), 252):
        got = cut(np.abs(a - paper) > 10)
        if len(got) > len(best):
            best = got
    return [tuple(int(v / sc) for v in b) for b in best]


def split_scan(doc, page):
    """A scanned page (one raster ≥ 80 % of the page, almost no live text) or a collage (any picture ≥ 30 % of the page) with ≥ 2 product
    blocks → [(xref, page bbox, crop image)]."""
    infos = [x for x in page.get_image_info(xrefs=True) if x.get("xref")]
    pw, ph = page.mediabox.width, page.mediabox.height
    scan = len(infos) == 1 and len(page.get_text("words")) <= 15
    out = []
    for info in infos:
        x0, y0, x1, y1 = info["bbox"]
        if (x1 - x0) * (y1 - y0) < (0.8 if scan else 0.3) * pw * ph:
            continue
        _, _, img = picture(doc, info["xref"])
        found = boxes_of(img)
        if len(found) < 2:
            continue
        fx, fy = (x1 - x0) / img.width, (y1 - y0) / img.height
        out += [(info["xref"], (x0 + a * fx, y0 + b * fy, x0 + c * fx, y0 + d * fy), img.crop((a, b, c, d))) for a, b, c, d in found]
    return out


def read_page(doc, i, page, jid, seen, pool):
    """One page → its candidates (embedded pictures, scanned-page crops, the whole-page render unless the page is text only)."""
    import pdf3_free
    futs, order, cands = [], 0, []
    rects = {}
    for x in page.get_image_info(xrefs=True):
        if x.get("xref"):
            rects.setdefault(x["xref"], x["bbox"])
    for info in page.get_images(full=True):
        xref = info[0]
        if xref not in seen:
            try:
                raw, mime, img = picture(doc, xref)
            except Exception:
                continue
            paths, f = store(pool, f"{APP_NAME}/spec1/pdf/{jid}/x{xref}", raw, mime, img)
            futs += f
            seen[xref] = {"w": img.width, "h": img.height, "phash": phash(img), "paths": paths}
        order += 1
        cands.append({"id": f"pc-{uuid.uuid4().hex[:12]}", "job_id": jid, "page": i + 1, "kind": "embedded", "xref": xref, "order": order, **seen[xref],
                      "status": "candidate", "reason": None, "crop": None, "item_id": None,
                      **({"pbox": pdf3_free.frac(page, rects[xref])} if xref in rects else {})})
    text = len(page.get_text("words"))
    if not page.get_images(full=True) and text >= 5:  # FIX1: a text-only page adds no whole-page picture
        return cands, futs
    for k, (src, box, crop) in enumerate(split_scan(doc, page) or []):  # FIX1: a scanned page / collage → one picture per product
        paths, f = store(pool, f"{APP_NAME}/spec1/pdf/{jid}/p{i + 1}c{k}", jpeg(crop), "image/jpeg", crop)
        futs += f
        cands.append({"id": f"pc-{uuid.uuid4().hex[:12]}", "job_id": jid, "page": i + 1, "kind": "embedded", "xref": None, "order": 100 + k, "w": crop.width, "h": crop.height,
                      "phash": phash(crop), "paths": paths, "status": "candidate", "reason": None, "crop": None, "item_id": None, "bbox": box, "split": True, "split_of": src, "pbox": pdf3_free.frac(page, box)})
    pix = page.get_pixmap(dpi=150)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples) if pix.n == 3 else Image.frombytes("RGB", (pix.width, pix.height), fitz.Pixmap(fitz.csRGB, pix).samples)
    b = io.BytesIO()
    img.save(b, "JPEG", quality=88)
    paths, f = store(pool, f"{APP_NAME}/spec1/pdf/{jid}/p{i + 1}", b.getvalue(), "image/jpeg", img)
    futs += f
    cands.append({"id": f"pc-{uuid.uuid4().hex[:12]}", "job_id": jid, "page": i + 1, "kind": "page", "order": 0, "w": img.width, "h": img.height, "phash": phash(img),
                  "paths": paths, "status": "candidate", "reason": None, "crop": None, "item_id": None})
    return cands, futs


def mark_scans(cands):
    for c in cands:  # the whole scan a page was split from stays visible but out of the way
        if c["kind"] == "embedded" and not c.get("split") and any(x.get("split") and x["page"] == c["page"] and x.get("split_of", c.get("xref")) == c.get("xref") for x in cands):
            c.update(status="filtered", reason="Scanned page — split into separate products")


def reread(jid, n):
    """FIX1 'Re-read page': rebuild one page's candidates (ones already added stay), then refresh the free suggestions."""
    j = db.pdf_jobs.find_one({"id": jid}, {"_id": 0})
    data, _ = get_object(j["pdf_path"])
    doc = fitz.open(stream=data, filetype="pdf")
    with ThreadPoolExecutor(4) as pool:
        got, futs = read_page(doc, n - 1, doc[n - 1], jid, {}, pool)
        for x in futs:
            x.result()
    mark_scans(got)
    classify(got, doc.page_count)
    db.pdf_candidates.delete_many({"job_id": jid, "page": n, "status": {"$ne": "added"}})
    if got:
        db.pdf_candidates.insert_many(got)
    if j.get("pdf2"):
        import pdf2_text
        pdf2_text.run(db, j, doc, list(db.pdf_candidates.find({"job_id": jid}, {"_id": 0})), fresh=n)
    return len([c for c in got if c["kind"] == "embedded" and c["status"] == "candidate"])


def process(j):
    jid = j["id"]
    data, _ = get_object(j["pdf_path"])
    doc = fitz.open(stream=data, filetype="pdf")
    db.pdf_candidates.delete_many({"job_id": jid})  # a resumed job starts again cleanly
    seen, cands = {}, []
    with ThreadPoolExecutor(8) as pool:
        for i, page in enumerate(doc):
            got, futs = read_page(doc, i, page, jid, seen, pool)
            cands += got
            for x in futs:
                x.result()
            db.pdf_jobs.update_one({"id": jid}, {"$set": {"page": i + 1, "heartbeat": now()}})
            time.sleep(PAUSE)
    mark_scans(cands)
    classify(cands, doc.page_count)
    if cands:
        db.pdf_candidates.insert_many(cands)
    if j.get("pdf2"):  # PDF2 hook: page words → suggestions (pdf2_text.py)
        import pdf2_text
        pdf2_text.run(db, j, doc, cands)
    counts = {"candidates": sum(c["status"] == "candidate" and c["kind"] == "embedded" for c in cands), "pages": sum(c["kind"] == "page" for c in cands),
              "filtered": sum(c["status"] == "filtered" for c in cands)}
    db.pdf_jobs.update_one({"id": jid}, {"$set": {"status": "done", "counts": counts, "finished_at": now(), "heartbeat": now()}})


def claim():
    stale = (datetime.now(timezone.utc) - timedelta(seconds=STALE_S)).isoformat()
    return db.pdf_jobs.find_one_and_update({"archived_at": None, "$or": [{"status": "queued"}, {"status": "running", "heartbeat": {"$lt": stale}}]},
                                           {"$set": {"status": "running", "heartbeat": now(), "started_at": now(), "worker": os.getpid()}},
                                           sort=[("created_at", 1)], return_document=ReturnDocument.AFTER)


def main():
    try:  # REL2: if memory ever runs out, the kernel stops this worker — never the API
        open("/proc/self/oom_score_adj", "w").write("1000")
    except OSError:
        pass
    if sys.argv[1:2] == ["--reread"]:  # FIX1 Re-read page, run here so the API process never loads OCR
        print(json.dumps({"photos": reread(sys.argv[2], int(sys.argv[3]))}), flush=True)
        return
    while (j := claim() or (time.sleep(3) or claim())):  # one late look, so a job queued as we finish isn't left waiting
        try:
            process(j)
        except Exception as e:  # the job shows a plain failure; the worker goes on to the next one
            db.pdf_jobs.update_one({"id": j["id"]}, {"$set": {"status": "failed", "error": f"Processing stopped: {type(e).__name__}. Tap Run again.", "heartbeat": now()}})
            print(f"{now()} {j['id']} failed: {e!r}", flush=True)


if __name__ == "__main__":
    main()
