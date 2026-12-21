"""uitest DRM1 — standing fixture (exact IDs, no new families): the VB1 Moonlight family (VV, meeting 2a030eed3feb) and the older audit family.
A plain run RESTORES the clean state with the same IDs: no dream uploads for them, their upload choices, Meeting-upload boards, library rows that only
they made (+ their WoA cards), PDF jobs, undo rows. Tiny local files are written to /app/memory/product/drm1/files/. → drm1/fixture.json"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uitest_card1_fixture import db  # noqa: E402

FILE = "/app/memory/product/drm1/fixture.json"
DIR = "/app/memory/product/drm1/files"


def files():
    from PIL import Image, ImageDraw
    os.makedirs(DIR, exist_ok=True)
    for name, col in (("sofa-grey.jpg", (128, 128, 132)), ("bed-ref.jpg", (176, 150, 120)), ("calm-bedroom-mood.jpg", (210, 200, 185)), ("lamp.png", (230, 200, 120))):
        im = Image.new("RGB", (320, 240), col)
        ImageDraw.Draw(im).rectangle((60, 60, 260, 180), outline=(40, 40, 40), width=6)
        im.save(os.path.join(DIR, name), "PNG" if name.endswith(".png") else "JPEG", quality=85)
    import fitz
    doc = fitz.open()
    pg = doc.new_page(width=595, height=842)
    pg.insert_text((60, 80), "Living collection", fontsize=22)
    for i, (t, col) in enumerate((("Linen sofa 3 seater", (120, 120, 130)), ("Oak coffee table", (150, 110, 70)))):
        b = io.BytesIO()
        Image.new("RGB", (400, 300), col).save(b, "JPEG")
        r = fitz.Rect(60, 120 + i * 330, 460, 420 + i * 330)
        pg.insert_image(r, stream=b.getvalue())
        pg.insert_text((60, r.y1 + 18), t, fontsize=12)
    doc.save(os.path.join(DIR, "living-catalogue.pdf"))
    open(os.path.join(DIR, "broken.pdf"), "wb").write(b"%PDF-1.4 not really a pdf")
    if not os.path.exists(os.path.join(DIR, "fix1-complex.pdf")):  # the FIX1 complex catalogue (scanned, collage, multi-column, rotated)
        import fix1_complex
        open(os.path.join(DIR, "fix1-complex.pdf"), "wb").write(fix1_complex.build()[0])


def restore(fams):
    ups = [u["id"] for u in db.drm1_uploads.find({"family_id": {"$in": fams}}, {"_id": 0, "id": 1})]
    db.card1_selections.delete_many({"family_id": {"$in": fams}, "drm1": {"$exists": True}})
    db.boards.delete_many({"drm1.family_id": {"$in": fams}})
    for r in db.lib1_inventory.find({"sources": "Meeting upload"}, {"_id": 0, "id": 1, "drm1": 1, "sources": 1}):
        links = {k: v for k, v in (r.get("drm1") or {}).items() if v.get("family_id") not in fams}
        if links == (r.get("drm1") or {}):
            continue
        if not links and r["sources"] == ["Meeting upload"]:
            db.lib1_inventory.delete_one({"id": r["id"]})
            db.woa_lib1.delete_many({"inv_id": r["id"]})
            db.woa_lib1_waiting.delete_many({"inv_id": r["id"]})
        else:
            db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"drm1": links}})
    jobs = [j["id"] for j in db.pdf_jobs.find({"place_kind": "drm1", "place_id": {"$in": ups}}, {"_id": 0, "id": 1})]
    db.pdf_candidates.delete_many({"job_id": {"$in": jobs}})
    db.pdf2_pages.delete_many({"job_id": {"$in": jobs}})
    db.pdf_jobs.delete_many({"id": {"$in": jobs}})
    db.drm1_undo.delete_many({"family_id": {"$in": fams}})
    db.drm1_uploads.delete_many({"family_id": {"$in": fams}})
    return len(ups)


LOCK = "/tmp/vv_drm1_fixture.lock"


def lock():
    """One user of the DRM1 fixture at a time across processes: the pytest module holds it for its whole run, a browser restore waits for it."""
    import fcntl
    fh = open(LOCK, "w")
    fcntl.flock(fh, fcntl.LOCK_EX)
    return fh


def standing():
    n = json.load(open("/app/memory/product/note1/fixture.json"))
    fx = {"vb1": n["vb1"], "older": n["older"], "files": DIR}
    for k in ("vb1", "older"):
        db.present_sessions.update_one({"id": fx[k]["session"]}, {"$unset": {"ended_at": "", "ended_by": ""}})
    fx["removed"] = restore([fx["vb1"]["family"], fx["older"]["family"]])
    files()
    json.dump(fx, open(FILE, "w"), indent=1)
    return fx


if __name__ == "__main__":
    _held = lock()
    print(json.dumps(standing(), indent=1))
