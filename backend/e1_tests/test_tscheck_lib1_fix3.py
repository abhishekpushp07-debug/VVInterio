"""LIB1 retest fixes (iteration_140): board flag + seen_products on /lib1/boards/{code}/items, hidden kinds propagated to near-duplicates, crop chips."""
from pymongo import MongoClient
from conftest import client_for

_E = __import__("dotenv").dotenv_values("/app/backend/.env")
db = MongoClient(_E["MONGO_URL"])[_E["DB_NAME"]]
HIDE = ["technical", "off_topic", "test"]


def test_board_flag_pictures_and_seen_products():
    o = client_for("designer@vvinterio.test")
    d = o.get("/lib1/boards/MB-062/items").json()
    assert d["flag"] == "item list doesn't match picture" and all(p["flag"] for p in d["pictures"])
    d = o.get("/lib1/boards/MB-444/items").json()
    assert "flag" in d and d["flag"] is None and len(d["pictures"]) == 2  # poster flagged, vibe-board picture not → board not flagged
    crops = [i for i in d["items"] if i["thumb"]["how"] == "board crop"]
    assert crops and all(i["thumb"]["key"].startswith("crop:") and i["thumb"]["asset_id"] for i in crops)
    assert d["seen_products"]
    for s in d["seen_products"]:
        assert s["key"].startswith("crop:") and s["title"] and s["category"] and s["rooms"] and s["thumb"]["asset_id"] and "low_res" in s["thumb"] and "confidence" in s
    assert o.get("/lib1/boards/NO-SUCH/items").status_code == 404


def test_hidden_kinds_propagated_and_never_in_woa():
    prop = list(db.lib1_inventory.find({"meta.method": {"$regex": "^hidden like"}}, {"_id": 0, "id": 1, "kind": 1}))
    assert prop and all(r["kind"] in HIDE for r in prop)
    hidden = [r["id"] for r in db.lib1_inventory.find({"kind": {"$in": HIDE}}, {"_id": 0, "id": 1})]
    assert db.woa_lib1.count_documents({"inv_id": {"$in": hidden}}) == 0
    tech = {r["title"] for r in db.lib1_inventory.find({"kind": "technical", "title": {"$nin": [None, ""]}}, {"_id": 0, "title": 1})}
    assert db.woa_lib1.count_documents({"title": {"$in": list(tech)}, "family": {"$regex": "^lib1:storage"}}) == 0  # e.g. 'Perimeter Cubby Base' never as Storage
    r = db.lib1_inventory.find_one({"id": {"$regex": "^774cf"}}, {"_id": 0, "category": 1})
    assert r["category"] == "bed"  # it is a product render of a cubby bed base (not the drawing): filed as Bed


def test_meeting_crop_cards_show_the_board_credit_chip():
    o = client_for("owner@vvinterio.test")
    s = db.present_sessions.find_one({"family_id": "74e1d986fb5a"}, {"_id": 0, "id": 1}, sort=[("started_at", -1)])
    d = o.get(f"/card1/{s['id']}/woa", params={"category": "c:coffee table", "group": "c:coffee table"}).json()
    cs = [c for g in d["groups"] for c in g["cards"]]
    crops = [c for c in cs if c["key"].startswith("item:crop:")]
    assert crops and all(c["chip"].startswith("From the ") and c["chip"].split(" vibe")[0] and len(c["chip"]) <= 40 for c in crops)
    assert all("chip" not in c for c in cs if not c["key"].startswith(("item:crop:", "item:lib:")))
    assert {c["source"] for c in cs} == {"World of Aesthetics"}
