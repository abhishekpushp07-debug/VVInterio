"""PDF1 worker — a separate, niced process (started by pdf1.spawn) so page rendering never touches the API event loop.
Claims queued PDF jobs one at a time; per page: every embedded picture at original quality + a 150 dpi page image, with thumb/card copies;
then pdf1_filters.classify marks small, near-duplicate and repeated (logo/header) pictures as filtered. Exits when nothing is queued."""
import io
import os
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


def process(j):
    jid = j["id"]
    data, _ = get_object(j["pdf_path"])
    doc = fitz.open(stream=data, filetype="pdf")
    db.pdf_candidates.delete_many({"job_id": jid})  # a resumed job starts again cleanly
    seen, cands = {}, []
    with ThreadPoolExecutor(8) as pool:
        for i, page in enumerate(doc):
            futs, order = [], 0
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
                              "status": "candidate", "reason": None, "crop": None, "item_id": None})
            pix = page.get_pixmap(dpi=150)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples) if pix.n == 3 else Image.frombytes("RGB", (pix.width, pix.height), fitz.Pixmap(fitz.csRGB, pix).samples)
            b = io.BytesIO()
            img.save(b, "JPEG", quality=88)
            paths, f = store(pool, f"{APP_NAME}/spec1/pdf/{jid}/p{i + 1}", b.getvalue(), "image/jpeg", img)
            futs += f
            cands.append({"id": f"pc-{uuid.uuid4().hex[:12]}", "job_id": jid, "page": i + 1, "kind": "page", "order": 0, "w": img.width, "h": img.height, "phash": phash(img),
                          "paths": paths, "status": "candidate", "reason": None, "crop": None, "item_id": None})
            for x in futs:
                x.result()
            db.pdf_jobs.update_one({"id": jid}, {"$set": {"page": i + 1, "heartbeat": now()}})
            time.sleep(PAUSE)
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
    while (j := claim() or (time.sleep(3) or claim())):  # one late look, so a job queued as we finish isn't left waiting
        try:
            process(j)
        except Exception as e:  # the job shows a plain failure; the worker goes on to the next one
            db.pdf_jobs.update_one({"id": j["id"]}, {"$set": {"status": "failed", "error": f"Processing stopped: {type(e).__name__}. Tap Run again.", "heartbeat": now()}})
            print(f"{now()} {j['id']} failed: {e!r}", flush=True)


if __name__ == "__main__":
    main()
