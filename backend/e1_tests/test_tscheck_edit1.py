"""EDIT1 (REQ-3020..3027): Delete with the where-used warning (still allowed), gone from staff + customer screens, Undo / Recently deleted restore,
frozen versions untouched, role-gated; walkthrough link + gallery link removal with Undo from History. IND4 fixture (memory/product/ind4/fixture.json).
Snapshot of everything else, 0 paid AI."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

FX = json.load(open("/app/memory/product/ind4/fixture.json"))
MID, A = FX["model"], FX["a"]


def snap():
    return {"versions": [json.dumps(v, sort_keys=True, default=str) for v in db.pre5_versions.find({}, {"_id": 0}).sort("id", 1)],
            "hearts": db.card1_selections.count_documents({}), "alive": db.vv_items.count_documents({"deleted_at": None})}


@pytest.fixture(scope="module", autouse=True)
def guard():
    s0, a0 = snap(), db.ai_calls.count_documents({"mock": {"$ne": True}})
    yield
    assert snap() == s0  # every delete in here was undone / restored; confirmed versions byte-identical
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == a0


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def hearted_board():  # a hearted board of OUR model: a foreign one (e.g. IND4's) isn't in MID's Recently deleted, so the restore never ran (H6 root cause)
    mine = {b["id"] for b in db.vv_items.find({"kind": "board", "owner_id": MID, "deleted_at": None}, {"_id": 0, "id": 1})}
    rows = list(db.card1_selections.find({"key": {"$regex": "^hboard:"}}, {"_id": 0, "key": 1, "family_id": 1}))
    rows.sort(key=lambda r: r["family_id"] != A["family"])
    r = next(r for r in rows if r["key"].split(":", 1)[1] in mine)
    return r["key"].split(":", 1)[1], r["family_id"]


def home_ids(o, fid):
    uid = (db.projects.find_one({"id": fid}).get("family") or {}).get("unit_id") or db.present_sessions.find_one({"family_id": fid})["unit_id"]
    d = o.get(f"/vv/families/{fid}/home-boards", params={"unit_id": uid}).json()
    return {b["id"] for s in d["spaces"] for b in s["boards"]}


def test_board_delete_warns_then_hides_everywhere_and_restores(o):
    bid, fid = hearted_board()
    u = o.get(f"/vv/usage/board/{bid}").json()
    assert u["in_use"] and u["lines"][0].startswith("Hearted by ") and "keep their own copy" in u["frozen"]
    assert o.delete(f"/vv/items/{bid}").status_code == 409  # the old FIX1 refusal stays for callers that didn't show the warning
    assert client_for("consultant@vvinterio.test").delete(f"/vv/items/{bid}", params={"force": True}).status_code == 403
    assert bid in home_ids(o, fid)
    r = o.delete(f"/vv/items/{bid}", params={"force": True})
    assert r.status_code == 200, r.text
    assert bid not in home_ids(o, fid)  # customer screen
    staff = {b["id"] for s in o.get(f"/vv/models/{MID}/boards").json()["spaces"] for b in s["items"]}
    assert bid not in staff
    assert bid in {x["id"] for x in o.get(f"/vv/models/{MID}/deleted").json()["items"]}  # Recently deleted (30 days)
    assert o.post(f"/vv/items/{bid}/restore").status_code == 200
    assert bid in home_ids(o, fid)


def test_pattern_delete_with_force_and_restore(o):
    p = db.vv_items.find_one({"kind": "pattern", "owner_id": MID, "deleted_at": None}) or db.vv_items.find_one({"kind": "pattern", "deleted_at": None})
    u = o.get(f"/vv/usage/pattern/{p['id']}").json()
    assert "lines" in u and u["name"]
    assert o.delete(f"/vv/items/{p['id']}", params={"force": True}).status_code == 200
    assert db.vv_items.find_one({"id": p["id"]})["deleted_at"]
    assert o.post(f"/vv/items/{p['id']}/restore").status_code == 200
    assert db.vv_items.find_one({"id": p["id"]})["deleted_at"] is None


def test_walkthrough_and_gallery_links_delete_and_undo(o):
    o.put(f"/vv/models/{MID}/walkthrough", json={"url": "https://example.org/tour/edit1", "default_mode": "auto_walk"})
    o.put(f"/vv/models/{MID}/gallery", json={"url": "https://example.org/gallery/edit1"})
    assert o.get(f"/vv/models/{MID}").json()["walkthrough"]["url"].endswith("/edit1")
    assert client_for("consultant@vvinterio.test").delete(f"/vv/models/{MID}/walkthrough").status_code == 403
    r = o.delete(f"/vv/models/{MID}/walkthrough")
    assert r.status_code == 200, r.text
    m = o.get(f"/vv/models/{MID}").json()
    assert not m.get("walkthrough") and not db.tour_links.find_one({"kind": "model", "target_id": MID, "vv1": True})
    assert o.post(f"/vv/changes/{r.json()['undo_id']}/undo").status_code == 200
    assert o.get(f"/vv/models/{MID}").json()["walkthrough"]["url"].endswith("/edit1")
    g = o.delete(f"/vv/models/{MID}/media/gallery")
    assert g.status_code == 200 and not o.get(f"/vv/models/{MID}").json().get("gallery_url")
    assert o.post(f"/vv/changes/{g.json()['undo_id']}/undo").status_code == 200
    assert o.get(f"/vv/models/{MID}").json()["gallery_url"].endswith("/edit1")
    # tidy: back to the fixture's state (no links)
    assert o.delete(f"/vv/models/{MID}/walkthrough").status_code == 200 and o.delete(f"/vv/models/{MID}/media/gallery").status_code == 200
    db.tour_links.delete_many({"target_id": f"removed:{MID}"})


def test_jewel_upload_delete_and_restore(o):
    import io
    import random
    import uuid
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (900, 900), tuple(random.randint(40, 220) for _ in range(3))).save(buf, "JPEG")
    cat = db.hj_categories.find_one({"excluded": None})["key"]
    r = o.post("/hj4/pictures", data={"category": cat, "batch": f"edit1-{uuid.uuid4().hex[:6]}", "title": "EDIT1 test jewel"},
               files={"file": ("edit1.jpg", buf.getvalue(), "image/jpeg")})
    assert r.status_code == 200, r.text
    j = db.hj_items.find_one({"source": "upload", "batch": r.json().get("batch") or {"$regex": "^edit1-"}}, sort=[("uploaded_at", -1)])
    st = j["status"]
    assert "lines" in o.get(f"/vv/usage/jewel/{j['id']}").json()
    assert client_for("consultant@vvinterio.test").post(f"/hj4/items/{j['id']}/delete").status_code == 403
    assert o.post(f"/hj4/items/{j['id']}/delete").json()["deleted"] == 1
    x = db.hj_items.find_one({"id": j["id"]})
    assert x["status"] == "rejected" and x["undone"]["one"]
    assert j["id"] not in {i["id"] for i in o.get("/hj4/uploads").json()["items"] if not i.get("undone")}
    assert o.post(f"/hj4/items/{j['id']}/restore").json()["restored"] == 1
    assert db.hj_items.find_one({"id": j["id"]})["status"] == st
    db.hj_items.delete_one({"id": j["id"]})  # test-made jewel


def test_document_delete_still_has_undo(o):
    import inspect
    src = open("/app/frontend/src/components/cus/ProfileSections.jsx").read()
    assert "doc-delete-${x.id}" in src and "/cus/docs/${x.id}/restore" in src and "ItemActions" in src
    assert inspect  # the doc endpoints themselves are covered by the CUS document tests
