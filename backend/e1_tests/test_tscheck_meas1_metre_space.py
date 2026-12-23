"""MEAS1 JRN-1991: a space stored in metres stays in metres until edited; after an edit it is stored as ft with unit 'ft'."""
import os
import time

import httpx
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")

B = "http://localhost:8001/api"


def _client():
    t = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30).json()["token"]
    return httpx.Client(base_url=B, headers={"Authorization": f"Bearer {t}"}, timeout=60)


def _purge():  # this test's own project (and any left by an interrupted run): test-flagged sites only
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    for s in d.sites.find({"name": {"$regex": "^tscheck meas1 metre "}, "test_only": True}, {"id": 1}):
        for k in ("models", "units", "floors", "towers"):
            d[k].delete_many({"site_id": s["id"]})
        d.sites.delete_one({"id": s["id"]})


def test_metre_space_preserved_then_converted_on_edit():
    _purge()
    try:
        _run(_client())
    finally:
        _purge()


def _run(c):
    p = c.post("/vv/projects", json={"name": f"tscheck meas1 metre {int(time.time())}"})
    assert p.status_code == 200, p.text
    tid = p.json()["towers"][0]["id"]
    u = c.post(f"/vv/towers/{tid}/flats", json={"code": "101"})
    assert u.status_code == 200, u.text
    m = c.post(f"/vv/towers/{tid}/models", json={"name": "tscheck metre model", "ref_unit_id": u.json()["id"]})
    assert m.status_code == 200, m.text
    mid = m.json()["id"]
    r = c.put(f"/vv/models/{mid}/spaces", json={"spaces": [{"name": "tscheck Bedroom", "size_l": 4.2, "size_w": 3.6, "unit": "m"}]})
    assert r.status_code == 200, r.text
    sp = c.get(f"/vv/models/{mid}").json()["spaces"][0]
    assert (sp["size_l"], sp["size_w"], sp["unit"]) == (4.2, 3.6, "m")
    # what the editor sends after an edit (13' 10" × converted width) — stored as ft
    r = c.put(f"/vv/models/{mid}/spaces", json={"spaces": [{"id": sp["id"], "name": sp["name"], "size_l": 13 + 10 / 12, "size_w": 3.6 / 0.3048, "unit": "ft"}]})
    assert r.status_code == 200, r.text
    sp2 = c.get(f"/vv/models/{mid}").json()["spaces"][0]
    assert sp2["unit"] == "ft" and abs(sp2["size_l"] - 13.8333) < 0.01 and abs(sp2["size_w"] - 11.811) < 0.01
