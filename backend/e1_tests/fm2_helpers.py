import io
from PIL import Image
from dotenv import dotenv_values
from pymongo import MongoClient

ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
OWNER_L = "34cc6ad467dd"   # OWNER-3BHK fit layout (seeded, read + reverted curation only)
P101_FAM = "64591245f038"  # FIT1 Proof — Owner plan family (read only)


def jpg(c="white"):
    b = io.BytesIO()
    Image.new("RGB", (640, 480), c).save(b, "JPEG")
    return b.getvalue()


def meet(c, theme="minimal", fid=P101_FAM):
    r = c.get(f"/families/{fid}/fit", params={"theme": theme})
    assert r.status_code == 200, r.text
    return r.json()


def mopt(d, oid):
    return next((o for r in d["rooms"] for c in r["categories"] for o in c["options"] if o["id"] == oid), None)


def get_layout(c, lid, tries=20):
    """FIX1: a flat type whose fitted options aren't built yet answers 404 "Layout not ready yet" — wait for it, never a 500."""
    import time
    for _ in range(tries):
        r = c.get(f"/fit/layouts/{lid}")
        assert r.status_code != 500, r.text
        if not (r.status_code == 404 and "not ready" in r.text):
            return r
        time.sleep(1)
    return r


def layout_opt(c, lid, oid):
    st = get_layout(c, lid).json()
    return next((o for r in st["rooms"] for cat in r["categories"] for o in cat["options"] if o["id"] == oid), None)


def undo(c, oid, n=1):
    for _ in range(n):
        r = c.post(f"/fm2/options/{oid}/undo")
        assert r.status_code == 200, r.text


def ai_calls():
    return DB.ai_calls.count_documents({})


def approved():
    """TST1: the live approved library-board count (the gallery and meeting library follow it; MBR6 held 141 of 423)."""
    return DB.boards.count_documents({"mb23": True, "mb23_status": "approved", "archived": {"$ne": True}})
