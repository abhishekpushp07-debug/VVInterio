# COST1 SDET supplement: consultant makes, v1 pdf after v2, PDF has no internal text, no side effects.
import hashlib
import json
import os

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import client_for
from cost1_helpers import new_family, retain_and_switch_off

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def own():
    return client_for("owner@vvinterio.test")


def snap():
    out = {}
    for col in ("deals", "payments", "agreements", "estimates", "rate_book", "rates"):
        if col not in DB.list_collection_names():
            continue
        out[col] = {str(d.get("id") or d.get("_id")): hashlib.sha1(json.dumps({k: v for k, v in d.items() if k != "_id"}, sort_keys=True, default=str).encode()).hexdigest()
                    for d in DB[col].find({}) if "tscheck" not in json.dumps(d, default=str)}
    return out


def unchanged(before, now):  # REL3: every earlier record is identical; rows the other xdist worker adds meanwhile are not ours to judge
    return {c: [k for k, h in b.items() if now.get(c, {}).get(k) != h] for c, b in before.items() if any(now.get(c, {}).get(k) != h for k, h in b.items())}


def test_consultant_makes_and_pdf_versions_clean(own):
    before = snap()
    fid = new_family(own, "sdet")
    retain_and_switch_off(own, fid)
    cons = client_for("consultant@vvinterio.test")
    r = cons.post(f"/families/{fid}/quotations", json={})
    assert r.status_code == 200, r.text
    q = r.json()
    ward = next(x for x in q["lines"] if x["room_id"] == "MBR01" and x["category"].startswith("Wardrobes"))
    assert ward["qty"] == 112.5
    pdf1 = cons.get(f"/quotations/{q['id']}/pdf")
    assert pdf1.status_code == 200
    import pymupdf
    txt = " ".join(p.get_text() for p in pymupdf.open(stream=pdf1.content, filetype="pdf")).lower()
    for bad in ("band", "confidence", "override", "reason"):
        assert bad not in txt, bad
    assert cons.post(f"/quotations/{q['id']}/send").status_code == 200
    v1 = DB.quotations.find_one({"id": q["id"]}, {"_id": 0})
    x = next(l for l in q["lines"] if l["basis"] == "nos" and l["rate"] > 0)
    v2 = cons.patch(f"/quotations/{q['id']}/lines/{x['id']}", json={"qty": x["qty"] + 2}).json()
    assert v2["version"] == 2
    assert DB.quotations.find_one({"id": q["id"]}, {"_id": 0}) == v1
    again = cons.get(f"/quotations/{q['id']}/pdf")
    assert again.status_code == 200 and again.content[:4] == b"%PDF"
    # owner rate change with reason: reason must not leak into PDF
    v2b = own.patch(f"/quotations/{v2['id']}/lines/{x['id']}", json={"rate": 5000, "reason": "tscheckSecretWhy"}).json()
    t2 = " ".join(p.get_text() for p in pymupdf.open(stream=own.get(f"/quotations/{v2b['id']}/pdf").content, filetype="pdf"))
    assert "tscheckSecretWhy" not in t2
    assert unchanged(before, snap()) == {}  # non-tscheck deals/receipts/agreements/estimates/rate book unchanged
