"""BOOK1 fixture unchanged after VIBE2 (read-only)."""
import json
import re

import httpx
import pymongo
from dotenv import dotenv_values

from conftest import client_for

E = dotenv_values("/app/backend/.env")
DB = pymongo.MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
F, UNIT, T = "efa12c7b5c58", "5c8e99951de3", "iUFCyTjSnL9tFYaOJQ6uLMTIKDFyiPBk"
BASE_PUB = "http://localhost:8001/api/public/share/"
PUB = BASE_PUB + T


def test_book1_book_hearts_share():
    c = client_for("consultant@vvinterio.test")
    assert c.get(f"/book/families/{F}").status_code == 200
    keys = c.get(f"/insp2/families/{F}/hearts", params={"unit_id": UNIT}).json()["keys"]
    for k in ("picture:pic:2476d44d6cfe", "poster:MB-206", "specific:sp-5d1b1a20c659"):
        assert k in keys, keys
    pub = PUB if httpx.get(PUB).status_code != 410 else BASE_PUB + c.post(f"/families/{F}/shares", json={"unit_id": UNIT}).json()["token"]  # TST1: links expire after 7 days
    s, b = httpx.get(pub), httpx.get(pub + "/book")
    assert s.status_code == 200 and b.status_code == 200
    txt = s.text + b.text
    assert not re.search(r"₹|\bprice\b|\bmrp\b", txt, re.I)
    assets = set(re.findall(r'"asset_id": ?"([^"]+)"', txt))
    assert assets
    bad = [a for a in assets if httpx.get(f"{pub}/media/{a}").status_code != 200]
    assert not bad, bad


def test_frozen_selection_pdfs_unchanged():
    ref = json.load(open("/app/memory/product/vibe1/guard_v2_end.json"))["selection_pdfs"]
    now = {}
    for p in DB.projects.find({"kind": "family", "name": {"$not": {"$regex": "tscheck", "$options": "i"}}}, {"_id": 0, "id": 1, "sels": 1}):
        for s in (p.get("sels") or {}).values():
            for v in s.get("versions") or []:
                now[f"{p['id']}:{v.get('ref')}"] = v.get("pdf_hash")
    assert now == ref
