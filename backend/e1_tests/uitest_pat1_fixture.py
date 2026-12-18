"""PAT1 UI fixture: (re)creates the 'uitest PAT1' Veena Vatika test project for browser testers (never the real project; never swept by archive_residue).
  cd /app/backend && python e1_tests/uitest_pat1_fixture.py          → resets it and prints the ids as JSON
  cd /app/backend && python e1_tests/uitest_pat1_fixture.py --drop   → removes it"""
import io
import json
import os
import sys

from dotenv import load_dotenv
from PIL import Image
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from conftest import client_for  # noqa: E402

NAME = "uitest PAT1"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def drop():
    for s in db.sites.find({"vv1": True, "test_only": True, "name": NAME}):
        sid = s["id"]
        client_for("owner@vvinterio.test").post(f"/storage/supabase/trial/drop-site/{sid}")  # SUPA2: only this fixture's Supabase files + records
        ids = [t["id"] for t in db.towers.find({"site_id": sid})] + [m["id"] for m in db.models.find({"site_id": sid})] + [u["id"] for u in db.units.find({"site_id": sid})] + [sid]
        for ln in db.tour_links.find({"target_id": {"$in": ids}, "vv1": True}):
            db.tours.delete_one({"id": ln["tour_id"], "vv1": True})
        db.tour_links.delete_many({"target_id": {"$in": ids}, "vv1": True})
        aids = [a for x in db.vv_items.find({"site_id": sid}, {"asset_id": 1, "replaced_from": 1}) for a in (x.get("asset_id"), x.get("replaced_from")) if a]
        db.assets.delete_many({"id": {"$in": aids}, "source": "pat1"})
        for c in ("vv_items", "units", "floors", "towers", "vv1_log", "models"):
            db[c].delete_many({"site_id": sid})
        db.sites.delete_one({"id": sid})


def jpg(c):
    b = io.BytesIO()
    Image.new("RGB", (800, 600), c).save(b, "JPEG")
    return b.getvalue()


def make():
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": NAME}).json()
    aq = next(t["id"] for t in p["towers"] if t["name"] == "Aqua")
    o.post(f"/vv/towers/{aq}/paste", json={"text": "101\n102\n103\n104"})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{aq}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{aq}/models", json={"ref_unit_id": fl["101"]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n, "size_l": 14, "size_w": 11} for n in m["suggestions"]]}).json()
    o.post(f"/vv/towers/{aq}/apply-model", json={"ids": [fl["102"], fl["103"]], "model_id": m["id"]})
    liv = next(s["id"] for s in m["spaces"] if s["name"] == "Living room")
    cols = [(196, 164, 132), (120, 140, 160), (210, 200, 180), (90, 110, 90)]
    o.post(f"/vv/models/{m['id']}/spaces/{liv}/patterns", files=[("files", (f"l{i}.jpg", jpg(c), "image/jpeg")) for i, c in enumerate(cols)])
    return {"project": p["project"]["id"], "open": f"/vv?project={p['project']['id']}", "towers": {t["name"]: t["id"] for t in p["towers"]}, "model": m["id"],
            "model_page": f"/vv/models/{m['id']}", "flats": fl, "seeded": "Model 101 (8 spaces 14×11 ft, used by 101–103), Living room 4 patterns"}


if __name__ == "__main__":
    drop()
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
