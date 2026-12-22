# POOL1 Inspirational pool: coverage (Q-1420 DB set difference), leaks (Q-1421 sweep), hidden → pool, Private on/off, labels/privacy, hearts → Summary, Unused → Add to a place
import json
import uuid
import os

import pytest
from conftest import client_for
from insp2_helpers import world
from pdf1_helpers import photo
from dotenv import load_dotenv
from pymongo import MongoClient
from spec1_helpers import cat, society, up

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
SHOWN = ["Approved", "Pre-approved"]


def all_pool(c, fid, **kw):
    out, page = [], 0
    while True:
        d = c.get(f"/pool/flats/{fid}", params={"per": 96, "page": page, **kw}).json()
        out += d["items"]
        if len(out) >= d["total"]:
            return out, d
        page += 1


def dist(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


@pytest.fixture(scope="module")
def W(owner):
    w = world(owner)
    other = society(owner, f"pool-other-{uuid.uuid4().hex[:6]}", towers="T1", flats=("101",))  # unique name: no leftover can clash
    w["other_item"] = up(owner, "tower", other["towers"]["T1"], cat(owner, "Sofa")["id"], [("o.jpg", photo(4242, 1200, 800), "image/jpeg")], caption="tscheck other home sofa")["items"][0]["id"]
    w["other"] = other
    yield w
    for sid in (w.get("sid"), other["sid"]):  # exact-ID cleanup of this run's societies
        if sid:
            for col in ("towers", "units", "floors", "spec_items"):  # REL3: its SPEC1 pictures too — they leaked into real pools
                DB[col].delete_many({"site_id": sid})
            DB.sites.delete_one({"id": sid})


def test_coverage_set_difference(owner, W):
    items, d = all_pool(owner, W["unit"])
    keys = [x["key"] for x in items]
    assert len(keys) == len(set(keys)) == d["total"]  # each picture once
    hid = DB.lib1_inventory.distinct("assets", {"kind": {"$in": ["technical", "off_topic"]}})  # LIB1: technical / off-topic pictures are staff-only
    want = {f"pic:{p['id']}": p.get("phash") for p in DB.pictures.find({"status": {"$in": SHOWN}, "reuse_blocked": {"$exists": False}, "test_only": {"$ne": True}, "asset_id": {"$nin": hid},
                                                                      "credit": {"$nin": [None, {}]}}, {"_id": 0, "id": 1, "phash": 1})}
    want.update({f"item:{i['id']}": None for i in DB.items.find({"status": "approved", "hero_asset": {"$nin": [None, ""]}}, {"_id": 0, "id": 1})})
    shown = {i for g in owner.get(f"/spec/flats/{W['unit']}/resolved").json()["groups"] for r in g["rooms"] for i in [x["id"] for x in r["items"]]}
    want.update({f"spec:{s['id']}": s.get("phash") for s in DB.spec_items.find({"archived_at": None, "private": {"$ne": True}}, {"_id": 0, "id": 1, "phash": 1}) if s["id"] not in shown})  # REL1: home pictures dedupe by pHash too (repeat test uploads of one photo)
    boards = owner.get("/inspiration/boards", params={"per": 1}).json()["all"]
    assert sum(k.startswith("board:") for k in keys) == boards
    have = set(keys)
    present_h = [want[k] for k in have if want.get(k)]
    missing = [k for k in want if k not in have and not (want[k] and any(dist(want[k], h) <= 4 for h in present_h))]  # pHash twins are deduped on purpose
    assert missing == [], missing[:10]  # Q-1420 = 0
    assert not set(W["tower_items"] + W["project_items"]) & {x["id"] for x in items if x["source"] == "home"}  # this flat's Specific stays out
    assert "₹" not in json.dumps(d)


def test_leak_sweep_five_flats(owner, W):
    bad = {f"pic:{p['id']}" for p in DB.pictures.find({"$or": [{"status": {"$nin": SHOWN}}, {"reuse_blocked": {"$exists": True}}, {"test_only": True}]}, {"_id": 0, "id": 1})}
    bad |= {f"card:{a['id']}" for a in DB.asset_cards.find({"status": "draft"}, {"_id": 0, "id": 1})}
    bad |= {f"board:{b['code']}" for b in DB.boards.find({"mb23_status": {"$ne": "approved"}}, {"_id": 0, "code": 1})}
    bad |= {f"item:{i['id']}" for i in DB.items.find({"status": {"$ne": "approved"}}, {"_id": 0, "id": 1})}
    assert "board:MB-512" in bad or not DB.boards.find_one({"code": "MB-512"})
    flats = [W["unit"], W["other"]["flats"]["T1"]["101"]] + [u["id"] for u in DB.units.find({"site_id": {"$nin": ["personal-homes"]}, "archived": {"$ne": True}}, {"_id": 0, "id": 1}).limit(3)]
    leaks = 0
    for f in flats[:5]:
        keys = {x["key"] for x in all_pool(owner, f)[0]}
        leaks += len(keys & bad)
    assert leaks == 0  # Q-1421


def test_other_home_label_and_staff_only_place(owner, W):
    items, _ = all_pool(owner, W["unit"], source="home")
    x = next((i for i in items if i["id"] == W["other_item"]), None)
    assert x["label"] == "From another VV home" and "tscheck-spec1-pool-other" in x["staff"]["place"]
    family_text = json.dumps({k: v for k, v in x.items() if k != "staff"})
    assert "tscheck-spec1" not in family_text  # Q-1422: no society name outside staff meta


def test_private_on_then_restored(owner, W):
    iid = W["other_item"]
    try:
        assert owner.patch(f"/spec/items/{iid}", json={"private": True}).json()["private"] is True
        assert iid not in {x["id"] for x in all_pool(owner, W["unit"], source="home")[0]}
    finally:
        assert owner.patch(f"/spec/items/{iid}", json={"private": False}).json()["private"] is False
    assert iid in {x["id"] for x in all_pool(owner, W["unit"], source="home")[0]}


def test_hidden_specific_moves_to_pool(owner, W):
    iid = W["tower_items"][0]
    assert iid not in {x["id"] for x in all_pool(owner, W["unit"], source="home")[0]}
    owner.post(f"/spec/items/{iid}/hide", json={"flats": [W["unit"]]})
    assert iid in {x["id"] for x in all_pool(owner, W["unit"], source="home")[0]}
    owner.post(f"/spec/items/{iid}/hide", json={"flats": [W["unit"]], "hidden": False})
    assert iid not in {x["id"] for x in all_pool(owner, W["unit"], source="home")[0]}


def test_heart_pool_picture_into_summary(consultant, owner, W):
    x = owner.get(f"/pool/flats/{W['unit']}", params={"view": "pictures", "source": "library", "family_id": W["fam"]}).json()["items"][0]
    h = consultant.get(f"/insp2/families/{W['fam']}/hearts", params={"unit_id": W["unit"]}).json()
    v = json.dumps({"kind": "picture", "id": x["key"], "title": x["title"], "asset_id": x["asset_id"], "img": None if x["asset_id"] else x["large"]})
    assert consultant.patch(f"/families/{W['fam']}/selection", json={"unit_id": W["unit"], "version": h["version"], "op": "insp_heart", "value": v}).status_code == 200
    again = owner.get(f"/pool/flats/{W['unit']}", params={"view": "pictures", "source": "library", "family_id": W["fam"]}).json()["items"][0]
    assert again["key"] == x["key"] and again["hearted"] is True
    assert any(r["title"] == x["title"] for r in owner.get(f"/families/{W['fam']}/review", params={"unit_id": W["unit"]}).json()["hearts"])


def test_filters_counts_and_views(owner, W):
    d = owner.get(f"/pool/flats/{W['unit']}", params={"family_id": W["fam"]}).json()
    assert set(d["counts"]) == {"category", "room", "style", "level", "source"} and d["counts"]["source"]["board"] > 0
    w = owner.get(f"/pool/flats/{W['unit']}", params={"category": "tg-cat-wardrobe", "source": "library"}).json()
    assert w["total"] == w["counts"]["source"]["library"] and all(x["source"] == "library" and "tg-cat-wardrobe" in x["categories"] for x in w["items"])
    assert all(x["kind"] == "board" for x in owner.get(f"/pool/flats/{W['unit']}", params={"view": "boards"}).json()["items"])
    assert all(x["kind"] == "picture" for x in owner.get(f"/pool/flats/{W['unit']}", params={"view": "pictures"}).json()["items"])
    top = d["items"][:12]
    assert all(x["room"] in ("Living", "Master bedroom", "Bedroom", "Guest room") for x in top), [x["room"] for x in top]  # family rooms first


def test_unused_add_to_place(owner, consultant, W):
    assert consultant.get("/pool/unused").status_code == 403
    u = owner.get("/pool/unused", params={"per": 5}).json()
    x = u["items"][0]
    it = owner.post(f"/pool/unused/{x['id']}/place", json={"kind": "tower", "place_id": W["other"]["towers"]["T1"], "category_id": x["category_id"] or cat(owner, "Sofa")["id"]}).json()
    assert it["place_kind"] == "tower" and it["origin"]["picture"] == x["id"]
    assert x["id"] not in {y["id"] for y in owner.get("/pool/unused", params={"per": 200}).json()["items"]}
    assert owner.get("/pool/unused").json()["total"] == u["total"] - 1
    owner.post(f"/spec/items/{it['id']}/archive")
