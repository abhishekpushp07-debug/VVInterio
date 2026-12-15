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


def layout_opt(c, lid, oid):
    st = c.get(f"/fit/layouts/{lid}").json()
    return next((o for r in st["rooms"] for cat in r["categories"] for o in cat["options"] if o["id"] == oid), None)


def undo(c, oid, n=1):
    for _ in range(n):
        r = c.post(f"/fm2/options/{oid}/undo")
        assert r.status_code == 200, r.text


def ai_calls():
    return DB.ai_calls.count_documents({})
