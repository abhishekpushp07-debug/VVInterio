"""PROD1 UI fixture: (re)creates the 'uitest PROD1' Veena Vatika test project for browser testers (never the real project; never swept by archive_residue).
  cd /app/backend && python e1_tests/uitest_prod1_fixture.py          → resets it and prints the ids as JSON
  cd /app/backend && python e1_tests/uitest_prod1_fixture.py --drop   → removes it
Seeds Model 101 (8 spaces, 3 patterns each, used by 101–104): Living room · Sofa 12 (one picture uploaded twice → 11 + "Already in Sofa"), TV cabinet 7,
False ceiling 12, Trophy cabinet 0; Master bedroom · Wardrobe 0; tower-shared Living room · Sofa 5; Study with 5 categories × 100 products (speed check)."""
import io
import json
import os
import random
import sys
import uuid

from dotenv import load_dotenv
from PIL import Image
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from conftest import client_for  # noqa: E402

NAME = "uitest PROD1"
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
        db.assets.delete_many({"id": {"$in": aids}, "source": {"$in": ["pat1", "prod1"]}})
        for c in ("vv_items", "vv_categories", "units", "floors", "towers", "vv1_log", "models"):
            db[c].delete_many({"site_id": sid})
        db.sites.delete_one({"id": sid})


def jpg(i):
    random.seed(i)
    b = io.BytesIO()
    Image.new("RGB", (640, 480), (random.randint(60, 230), random.randint(60, 230), random.randint(60, 230))).save(b, "JPEG")
    return b.getvalue()


def pics(n, start):
    return [("files", (f"p{start + i}.jpg", jpg(start + i), "image/jpeg")) for i in range(n)]


def make():
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": NAME}).json()
    aq = next(t["id"] for t in p["towers"] if t["name"] == "Aqua")
    o.post(f"/vv/towers/{aq}/paste", json={"text": "101\n102\n103\n104"})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{aq}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{aq}/models", json={"ref_unit_id": fl["101"]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n, "size_l": 14, "size_w": 11} for n in m["suggestions"]]}).json()
    o.post(f"/vv/towers/{aq}/apply-model", json={"ids": [fl["102"], fl["103"], fl["104"]], "model_id": m["id"]})
    sp = {s["name"]: s["id"] for s in m["spaces"]}
    for i, sid in enumerate(sp.values()):
        o.post(f"/vv/models/{m['id']}/spaces/{sid}/patterns", files=pics(3, 1000 + i * 3))
    url = lambda s: f"/vv/models/{m['id']}/spaces/{sp[s]}/categories"  # noqa: E731
    cats = {c["name"]: c["id"] for c in o.post(url("Living room"), json={"names": ["Sofa", "TV cabinet", "False ceiling", "Trophy cabinet"]}).json()["categories"]}
    sofa = pics(11, 0)
    o.post(f"/vv/categories/{cats['Sofa']}/products", files=sofa + [("files", ("again.jpg", sofa[3][1][1], "image/jpeg"))])
    o.post(f"/vv/categories/{cats['TV cabinet']}/products", files=pics(7, 100))
    o.post(f"/vv/categories/{cats['False ceiling']}/products", files=pics(12, 200))
    wardrobe = next(c["id"] for c in o.post(url("Master bedroom"), json={"names": ["Wardrobe"]}).json()["categories"])
    sh = o.post(f"/vv/shared/tower/{aq}/categories", json={"space": "Living room", "names": ["Sofa"]}).json()
    shc = next(c["id"] for s in sh["spaces"] if s["name"] == "Living room" for c in s["categories"] if c["name"] == "Sofa")
    o.post(f"/vv/categories/{shc}/products", files=pics(5, 300))
    study = o.post(url("Study"), json={"names": [f"Study set {i}" for i in range(1, 6)]}).json()["categories"]
    o.post(f"/vv/categories/{study[0]['id']}/products", files=pics(20, 400))
    seed = list(db.vv_items.find({"cat_id": study[0]["id"]}, {"_id": 0}))
    for c in study:  # fill each to 100 reusing the 20 stored pictures (fast, test only)
        raw = db.vv_categories.find_one({"id": c["id"]}, {"_id": 0})
        have = db.vv_items.count_documents({"cat_id": c["id"]})
        db.vv_items.insert_many([{**seed[i % len(seed)], "id": uuid.uuid4().hex, "cat_id": c["id"], "cat_key": raw["cat_key"], "sha": uuid.uuid4().hex, "order": have + i}
                                 for i in range(100 - have)])
    return {"project": p["project"]["id"], "open": f"/vv?project={p['project']['id']}", "tower_page": f"/vv/towers/{aq}", "model": m["id"], "model_page": f"/vv/models/{m['id']}",
            "flats": fl, "categories": {**cats, "Wardrobe": wardrobe, "shared Sofa (tower)": shc}, "seeded": __doc__.split("Seeds ")[1].strip()}


if __name__ == "__main__":
    drop()
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
