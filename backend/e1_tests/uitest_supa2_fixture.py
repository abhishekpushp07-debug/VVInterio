"""SUPA2 UI fixture: 'uitest SUPA2' — uploads through the PREVIEW URL (like a real Owner) so files land in the real preview trial under preview/.
  cd /app/backend && python e1_tests/uitest_supa2_fixture.py        → resets; uploads 1 pattern (+ 5 MB timing x5), 1 product, 1 plan; prints timings
  cd /app/backend && python e1_tests/uitest_supa2_fixture.py --drop → deletes only this fixture's Supabase files + records, then its project"""
import io
import json
import os
import random
import sys
import time

import httpx
from dotenv import dotenv_values
from PIL import Image
from pymongo import MongoClient

ENV = dotenv_values("/app/backend/.env")
URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
NAME = "uitest SUPA2"
db = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]


def owner():
    t = httpx.post(f"{URL}/auth/login", json={"email": "owner@vvinterio.test", "password": ENV["SEED_STAFF_PASSWORD"]}, timeout=30).json()["token"]
    return httpx.Client(base_url=URL, headers={"Authorization": f"Bearer {t}"}, timeout=120)


def jpg(i, size=(640, 480), noise=False):
    b = io.BytesIO()
    if noise:
        Image.frombytes("RGB", size, os.urandom(size[0] * size[1] * 3)).save(b, "JPEG", quality=95)
    else:
        random.seed(i)
        Image.new("RGB", size, (random.randint(40, 230), random.randint(40, 230), random.randint(40, 230))).save(b, "JPEG")
    return b.getvalue()


def drop(o):
    for s in db.sites.find({"vv1": True, "test_only": True, "name": NAME}):
        print(json.dumps(o.post(f"/storage/supabase/trial/drop-site/{s['id']}").json()))
        for c in ("vv_items", "vv_categories", "units", "floors", "towers", "vv1_log", "models", "plan_files"):
            db[c].delete_many({"site_id": s["id"]})
        db.sites.delete_one({"id": s["id"]})


def make(o):
    p = o.post("/vv/projects", json={"name": NAME}).json()
    aq = next(t["id"] for t in p["towers"] if t["name"] == "Aqua")
    o.post(f"/vv/towers/{aq}/paste", json={"text": "101"})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{aq}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{aq}/models", json={"ref_unit_id": fl["101"]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": "Living room", "size_l": 14, "size_w": 11}, {"name": "Master bedroom", "size_l": 12, "size_w": 10}]}).json()
    sp = m["spaces"][0]["id"]
    o.post(f"/vv/models/{m['id']}/spaces/{sp}/patterns", files=[("files", ("marble.jpg", jpg(1), "image/jpeg"))])
    times = []
    for i in range(5):  # Q-1828: 5 MB picture, tap → stored (server round trip incl. Supabase + Emergent backup)
        big = jpg(0, (2400, 1800), noise=True)
        t = time.perf_counter()
        r = o.post(f"/vv/models/{m['id']}/spaces/{m['spaces'][1]['id']}/patterns", files=[("files", (f"big{i}.jpg", big, "image/jpeg"))])
        times.append(round(time.perf_counter() - t, 2))
        assert r.status_code == 200, r.text
    cat = o.post(f"/vv/models/{m['id']}/spaces/{sp}/categories", json={"names": ["Sofa"]}).json()["categories"][0]["id"]
    o.post(f"/vv/categories/{cat}/products", files=[("files", ("sofa.jpg", jpg(2), "image/jpeg"))])
    b = io.BytesIO()
    Image.new("RGB", (900, 600), (235, 232, 225)).save(b, "PNG")
    o.post(f"/vv/models/{m['id']}/plans/2d", files={"file": ("plan-2d.png", b.getvalue(), "image/png")})
    return {"project": p["project"]["id"], "model": m["id"], "upload_5mb_seconds": times, "bytes_5mb": len(big)}


if __name__ == "__main__":
    o = owner()
    drop(o)
    if "--drop" not in sys.argv:
        print(json.dumps(make(o), indent=1))
