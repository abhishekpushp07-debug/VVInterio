"""PDF2 UI fixture: (re)creates the 'uitest PDF2' Veena Vatika test project and the generated test catalogues (never the real project).
  cd /app/backend && python e1_tests/uitest_pdf2_fixture.py           → resets it, writes /tmp/pdf2_fixture/vv_test_catalogue.pdf (100 pages: index, names, sizes,
                                                                         a ₹ price on p.13, repeated logo) + vv_scanned.pdf (6 no-text pages), queues the 100-page PDF on
                                                                         Living room · Sort into categories and waits until it is read; prints the ids / review URL
  cd /app/backend && python e1_tests/uitest_pdf2_fixture.py --no-upload → same without queuing (testers drop the PDFs themselves)
  cd /app/backend && python e1_tests/uitest_pdf2_fixture.py --drop      → removes it
Model 101 (8 spaces): Living room has Sofa and TV cabinet; other categories (Centre table, False ceiling, Wardrobe, Dining table) get created on Add."""
import json
import os
import sys
import time

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from conftest import client_for  # noqa: E402
from pdf2_catalogue import catalogue, scanned  # noqa: E402

NAME, OUT = "uitest PDF2", "/tmp/pdf2_fixture"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def drop():
    for s in db.sites.find({"vv1": True, "test_only": True, "name": NAME}):
        sid = s["id"]
        client_for("owner@vvinterio.test").post(f"/storage/supabase/trial/drop-site/{sid}")  # PRE4: only this fixture's Supabase files + records
        jids = [j["id"] for j in db.pdf_jobs.find({"site_id": sid})]
        aids = [x["asset_id"] for x in db.vv_items.find({"site_id": sid}, {"asset_id": 1}) if x.get("asset_id")]
        db.assets.delete_many({"id": {"$in": aids}, "source": {"$in": ["pat1", "prod1"]}})
        db.pdf_candidates.delete_many({"job_id": {"$in": jids}})
        db.pdf2_pages.delete_many({"job_id": {"$in": jids}})
        for c in ("pdf_jobs", "vv_items", "vv_categories", "units", "floors", "towers", "vv1_log", "models"):
            db[c].delete_many({"site_id": sid})
        db.sites.delete_one({"id": sid})


def make(upload=True):
    os.makedirs(OUT, exist_ok=True)
    cat, scan = catalogue(f"{OUT}/vv_test_catalogue.pdf", 100), scanned(f"{OUT}/vv_scanned.pdf", 6)
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": NAME}).json()
    aq = next(t["id"] for t in p["towers"] if t["name"] == "Aqua")
    o.post(f"/vv/towers/{aq}/paste", json={"text": "101\n102"})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{aq}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{aq}/models", json={"ref_unit_id": fl["101"]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n} for n in m["suggestions"]]}).json()
    sp = {s["name"]: s["id"] for s in m["spaces"]}
    cats = {c["name"]: c["id"] for c in o.post(f"/vv/models/{m['id']}/spaces/{sp['Living room']}/categories", json={"names": ["Sofa", "TV cabinet"]}).json()["categories"]}
    out = {"project": p["project"]["id"], "model": m["id"], "model_page": f"/vv/models/{m['id']}", "spaces": sp, "categories": cats, "pdfs": {"catalogue": cat, "scanned": scan}}
    if upload:
        with open(cat, "rb") as f:
            j = o.post(f"/vv/models/{m['id']}/pdfs", data={"target": "sort", "space_id": sp["Living room"]}, files={"file": ("vv_test_catalogue.pdf", f, "application/pdf")}).json()
        t = time.time()
        while o.get(f"/vv/pdfs/{j['id']}").json()["job"]["status"] not in ("done", "failed") and time.time() - t < 280:
            time.sleep(2)
        r = o.get(f"/vv/pdfs/{j['id']}").json()
        out.update(job=j["id"], review_page=f"/vv/pdfs/{j['id']}", read_seconds=round(time.time() - t), status=r["job"]["status"], counts=r["job"]["counts"],
                   by_category=r.get("by_category"))
    return out


if __name__ == "__main__":
    drop()
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make("--no-upload" not in sys.argv), indent=1))
