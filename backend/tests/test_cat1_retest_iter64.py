# CAT1 retest of root iteration_64 failures: gallery category filter/live list, Move to… category assign, fit-room 409 text, usage counts, ignored design ids
import json
import os
import time
import uuid

import pytest
import requests
from pymongo import MongoClient
from dotenv import dotenv_values
SERIAL = "cat1"  # REL3: shares the tag order / history with other modules (conftest.serial_shared_state)

FE = dotenv_values("/app/frontend/.env")
BE = dotenv_values("/app/backend/.env")
BASE_URL = FE["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = BE["SEED_STAFF_PASSWORD"]
DB = MongoClient(BE["MONGO_URL"])[BE["DB_NAME"]]
FIT_MSG = "This room is used for fitting designs. Rename it instead."


def client(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    return s


@pytest.fixture(scope="module")
def o():
    return client("owner@vvinterio.test")


@pytest.fixture(scope="module")
def c():
    return client("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def tag(o):
    """One tscheck category for the module; archived (untag) afterwards."""
    run = uuid.uuid4().hex[:6]
    rooms = [t["id"] for t in o.get(f"{BASE_URL}/tags?group=rooms").json()["groups"][0]["tags"]]
    r = o.post(f"{BASE_URL}/tags", json={"group": "categories", "name": f"tscheck-Bar unit {run}", "rooms": rooms[:2]})
    assert r.status_code == 200, r.text
    t = r.json()
    t["run"] = run
    yield t
    o.post(f"{BASE_URL}/tags/{t['id']}/delete", json={"untag": True})


def gal(o, q=""):
    r = o.get(f"{BASE_URL}/inspiration/boards?per=120{q}", timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


# Part 1: gallery category facet + live list
class TestGalleryCategory:
    def test_rows_have_categories_and_facet(self, o):
        g = gal(o)
        assert all(isinstance(b["categories"], list) for b in g["boards"])
        assert "category" in g["counts"] and isinstance(g["counts"]["category"], dict)
        tagged = sum(1 for b in g["boards"] if b["categories"])
        print("boards", g["total"], "with categories", tagged, "facet", g["counts"]["category"])

    def test_live_category_is_every_live_category_in_owner_order(self, o):
        g = gal(o, "&per=1")
        cats = o.get(f"{BASE_URL}/tags?group=categories").json()["groups"][0]["tags"]
        assert [x["value"] for x in g["live"]["category"]] == [t["id"] for t in cats]
        assert [x["name"] for x in g["live"]["category"]] == [t["name"] for t in cats]

    def test_new_and_renamed_category_shows_in_live(self, o, tag):
        t0 = time.time()
        g = gal(o, "&per=1")
        assert time.time() - t0 < 5
        assert any(x["value"] == tag["id"] and x["name"] == tag["name"] for x in g["live"]["category"])
        new = f"tscheck-Home bar {tag['run']}"
        assert o.patch(f"{BASE_URL}/tags/{tag['id']}", json={"name": new}).json()["name"] == new
        g = gal(o, "&per=1")
        assert next(x for x in g["live"]["category"] if x["value"] == tag["id"])["name"] == new
        tag["name"] = new

    def test_category_filter_with_unknown_id_is_empty(self, o):
        g = gal(o, "&category=tg-cat-tscheck-nope")
        assert g["total"] == 0 and g["boards"] == []


# Part 2: Move to… category assign
class TestAssign:
    def test_assign_filter_undo_clear(self, o, c, tag):
        b = next(b for b in DB.boards.find({"mb23": True, "mb23_status": "approved"}, {"code": 1, "mb23_credits": 1})
                 if any(x.get("picture_id") and DB.pictures.find_one({"id": x["picture_id"]}, {"_id": 1}) for x in b.get("mb23_credits") or []))
        pid = next(x["picture_id"] for x in b["mb23_credits"] if x.get("picture_id") and DB.pictures.find_one({"id": x["picture_id"]}, {"_id": 1}))
        key = {"kind": "picture", "ref_id": pid, "field": "category", "value": "manual", "tag_id_seed": "manual"}
        prior = DB.tag_usage.find_one(key, {"_id": 0})
        pic_before = DB.pictures.find_one({"id": pid}, {"_id": 0})
        assert prior is None, f"picture {pid} already has a manual category; not touching it"
        r = c.post(f"{BASE_URL}/tags/assign", json={"kind": "picture", "ref_id": pid, "tag_id": tag["id"]})
        assert r.status_code == 403
        try:
            r = o.post(f"{BASE_URL}/tags/assign", json={"kind": "picture", "ref_id": pid, "tag_id": tag["id"]})
            assert r.status_code == 200 and r.json()["categories"] == [tag["id"]]
            assert DB.pictures.find_one({"id": pid}, {"_id": 0}) == pic_before
            assert DB.tag_usage.find_one(key)["tag_id"] == tag["id"]
            g = gal(o, f"&category={tag['id']}")
            assert b["code"] in g["order"] and all(tag["id"] in x["categories"] for x in g["boards"])
            assert g["counts"]["category"].get(tag["id"], 0) >= 1
            h = next(h for h in o.get(f"{BASE_URL}/tags/history?tag_id={tag['id']}").json() if h["action"] == "assign")
            assert h["can_undo"] and h["after"]["ref_id"] == pid
            u = o.post(f"{BASE_URL}/tags/history/{h['id']}/undo")
            assert u.status_code == 200 and u.json()["action"] == "assign"
            assert DB.tag_usage.find_one(key) is None
            assert b["code"] not in gal(o, f"&category={tag['id']}")["order"]
            # assign again, then clear with null
            o.post(f"{BASE_URL}/tags/assign", json={"kind": "picture", "ref_id": pid, "tag_id": tag["id"]})
            r = o.post(f"{BASE_URL}/tags/assign", json={"kind": "picture", "ref_id": pid, "tag_id": None})
            assert r.status_code == 200 and tag["id"] not in r.json()["categories"]
            assert DB.tag_usage.find_one(key) is None
        finally:
            if DB.tag_usage.find_one(key):
                o.post(f"{BASE_URL}/tags/assign", json={"kind": "picture", "ref_id": pid, "tag_id": None})
        assert DB.pictures.find_one({"id": pid}, {"_id": 0}) == pic_before

    def test_assign_rejects_non_category_and_missing_picture(self, o):
        pid = DB.pictures.find_one({}, {"id": 1})["id"]
        room = o.get(f"{BASE_URL}/tags?group=rooms").json()["groups"][0]["tags"][0]["id"]
        assert o.post(f"{BASE_URL}/tags/assign", json={"kind": "picture", "ref_id": pid, "tag_id": room}).status_code == 400
        assert o.post(f"{BASE_URL}/tags/assign", json={"kind": "picture", "ref_id": "tscheck-none", "tag_id": None}).status_code == 404


# JRN-946 fit room
class TestFitRoom:
    def test_fit_room_delete_409_exact(self, o):
        for tid in ("tg-roo-kitchen", "tg-roo-living"):
            r = o.post(f"{BASE_URL}/tags/{tid}/delete", json={"untag": True})
            assert r.status_code == 409 and r.json()["error"]["message"] == FIT_MSG
        assert DB.tags.find_one({"id": "tg-roo-kitchen"})["archived_at"] is None


# JRN-940 counts + usage pictures; ignored design ids
class TestCountsIgnored:
    def test_counts_match_usage(self, o):
        cnt = o.get(f"{BASE_URL}/tags/counts").json()
        for tid in ("tg-cat-bed", "tg-cat-wardrobe", "tg-roo-kitchen"):
            u = o.get(f"{BASE_URL}/tags/{tid}/usage?limit=60").json()
            assert u["count"] == cnt.get(tid, 0)
        for tid in ("tg-cat-wardrobe", "tg-cat-tv-unit", "tg-cat-false-ceiling"):
            u = o.get(f"{BASE_URL}/tags/{tid}/usage?limit=60").json()
            pics = [x for x in u["examples"] if x.get("thumb_url")]
            print(tid, "uses", u["count"], "pics with thumbs", len(pics))
            assert pics and all(x["kind"] == "picture" for x in pics)

    def test_bed_usage_has_picture_thumbnails(self, o):
        # Bed's picture uses are eng0_pictures (no asset_id / display.thumb) → no thumbnails in the usage panel
        u = o.get(f"{BASE_URL}/tags/tg-cat-bed/usage?limit=60").json()
        assert [x for x in u["examples"] if x.get("thumb_url")], f"Bed: {u['count']} uses, 0 thumbnails"

    def test_unmapped_empty_ignored_21(self, o):
        assert all(set(u["fields"]) <= {"items.family", "asset_cards.card.kind"} for u in o.get(f"{BASE_URL}/tags/unmapped").json())  # C1.17
        ig = o.get(f"{BASE_URL}/tags/ignored").json()
        assert len(ig) == 22 and sum(x["reason"] == "Ignored: internal design ids" for x in ig) == 15  # C1.19: + 7 media types
        rep = json.load(open("/app/memory/product/cat1/migration_report.json"))
        assert rep["ignored"]["list"] == "Ignored: internal design ids" and rep["guard"]["changed"] == []
