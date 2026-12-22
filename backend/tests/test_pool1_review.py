# POOL1 Inspirational pool — independent review tests via the PUBLIC URL (structure, Q-1420 coverage, Q-1421 leaks, Private, Hidden, Unused, cache invalidation, speed)
import json
import os
import sys
import time

import httpx
import pytest
from dotenv import load_dotenv, dotenv_values
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/e1_tests")
from insp2_helpers import world  # noqa: E402
from pdf1_helpers import photo  # noqa: E402
from spec1_helpers import cat, society, up  # noqa: E402

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
SHOWN = ["Approved", "Pre-approved"]
LABELS = {"Inspiration board", "VV library", "From another VV home", "AI-made picture · VV Interio"}


def client(email):
    r = httpx.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=60)
    assert r.status_code == 200, r.text
    return httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=180)


def all_pool(c, fid, **kw):
    out, page = [], 0
    while True:
        d = c.get(f"/pool/flats/{fid}", params={"per": 96, "page": page, **kw}).json()
        out += d["items"]
        if not d["items"] or len(out) >= d["total"]:
            return out, d
        page += 1


def hd(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


@pytest.fixture(scope="module")
def O():
    return client("owner@vvinterio.test")


@pytest.fixture(scope="module")
def W(O):
    w = world(O)
    other = society(O, f"TEST_poolrev-{__import__('uuid').uuid4().hex[:5]}", towers="T1", flats=("101",))
    w["other"] = other
    w["other_item"] = up(O, "tower", other["towers"]["T1"], cat(O, "Sofa")["id"], [("o.jpg", photo(__import__("random").randint(10**5, 10**7), 1200, 800), "image/jpeg")], caption="tscheck review sofa")["items"][0]["id"]
    w["created"] = []
    yield w
    for iid in w["created"]:
        O.post(f"/spec/items/{iid}/archive")


# --- structure / labels / privacy
def test_structure_labels_no_price(O, W):
    items, d = all_pool(O, W["unit"], family_id=W["fam"])
    print("total", d["total"], "counts.source", d["counts"]["source"])
    assert 3000 < d["total"] < 5000
    assert set(d["counts"]) == {"category", "room", "style", "level", "source"}
    assert {x["label"] for x in items} <= LABELS
    keys = [x["key"] for x in items]
    assert len(keys) == len(set(keys)) == d["total"]
    assert not set(W["tower_items"] + W["project_items"]) & {x["id"] for x in items}
    assert "₹" not in json.dumps(d) and "₹" not in json.dumps(items)
    sname = DB.sites.find_one({"id": W["other"]["sid"]}, {"_id": 0, "name": 1})["name"]
    x = next(i for i in items if i["id"] == W["other_item"])
    assert sname in x["staff"]["place"]
    assert sname not in json.dumps({k: v for k, v in x.items() if k != "staff"})
    leaks = [i["key"] for i in items if sname.split()[0] in json.dumps({k: v for k, v in i.items() if k != "staff"}) and i["source"] == "home"]
    assert not leaks


# --- Q-1420 independent set difference (incl. boards from DB)
def test_q1420_coverage(O, W):
    items, d = all_pool(O, W["unit"])
    have = {x["key"] for x in items}
    want = {f"pic:{p['id']}": p.get("phash") for p in DB.pictures.find({"status": {"$in": SHOWN}, "reuse_blocked": {"$exists": False}, "test_only": {"$ne": True},
                                                                      "credit": {"$nin": [None, {}]},
                                                                      "asset_id": {"$nin": DB.lib1_inventory.distinct("assets", {"kind": {"$in": __import__("pool1").LIB1_HIDDEN}})}},  # REL3: LIB1 keeps drawings / off-topic staff-only
                                                                     {"_id": 0, "id": 1, "phash": 1})}
    want.update({f"item:{i['id']}": None for i in DB.items.find({"status": "approved", "hero_asset": {"$nin": [None, ""]}}, {"_id": 0, "id": 1})})
    want.update({f"board:{b['code']}": None for b in DB.boards.find({"mb23_status": "approved"}, {"_id": 0, "code": 1})})
    want.update({f"card:{a['id']}": None for a in DB.asset_cards.find({"status": {"$ne": "draft"}, "archived_at": None}, {"_id": 0, "id": 1})})
    res = O.get(f"/spec/flats/{W['unit']}/resolved").json()
    shown = {x["id"] for g in res["groups"] for r in g["rooms"] for x in r["items"]}
    want.update({f"spec:{s['id']}": s.get("phash") for s in DB.spec_items.find({"archived_at": None, "private": {"$ne": True}}, {"_id": 0, "id": 1, "phash": 1}) if s["id"] not in shown})
    ph = [want[k] for k in have if want.get(k)]
    missing = [k for k in want if k not in have and not (want[k] and any(hd(want[k], h) <= 4 for h in ph))]
    extra = [k for k in have if k not in want]
    print("want", len(want), "have", len(have), "missing", len(missing), missing[:10], "extra", len(extra), extra[:10])
    assert missing == []
    assert extra == []


# --- Q-1421 leak sweep across 5 flats (incl. another place's Private item)
def test_q1421_leaks_five_flats(O, W):
    bad = {f"pic:{p['id']}" for p in DB.pictures.find({"$or": [{"status": {"$nin": SHOWN}}, {"reuse_blocked": {"$exists": True}}, {"test_only": True}]}, {"_id": 0, "id": 1})}
    bad |= {f"card:{a['id']}" for a in DB.asset_cards.find({"status": "draft"}, {"_id": 0, "id": 1})}
    bad |= {f"board:{b['code']}" for b in DB.boards.find({"mb23_status": {"$ne": "approved"}}, {"_id": 0, "code": 1})}
    bad |= {f"item:{i['id']}" for i in DB.items.find({"status": {"$ne": "approved"}}, {"_id": 0, "id": 1})}
    bad |= {f"spec:{s['id']}" for s in DB.spec_items.find({"archived_at": {"$ne": None}}, {"_id": 0, "id": 1})}
    assert "board:MB-512" in bad
    iid = W["other_item"]
    flats = [W["unit"], W["flats"]["T1"]["201"]] + [u["id"] for u in DB.units.find({"site_id": {"$nin": ["personal-homes", W["other"]["sid"], W["sid"]]}}, {"_id": 0, "id": 1}).limit(3)]
    try:
        assert O.patch(f"/spec/items/{iid}", json={"private": True}).json()["private"] is True
        leaks = {}
        for f in flats:
            keys = {x["key"] for x in all_pool(O, f)[0]}
            leaks[f] = sorted(keys & (bad | {f"spec:{iid}"}))[:5]
        # inside its own place the private item still shows in the Specific list, so not in pool; elsewhere excluded
        print("leaks", leaks)
        assert not any(leaks.values())
    finally:
        assert O.patch(f"/spec/items/{iid}", json={"private": False}).json()["private"] is False
    assert f"spec:{iid}" in {x["key"] for x in all_pool(O, W["unit"], source="home")[0]}


# --- Hidden Specific item → pool (source home), restore → leaves
def test_hidden_to_pool(O, W):
    iid = W["tower_items"][1]
    home = lambda: {x["id"]: x for x in all_pool(O, W["unit"], source="home")[0]}  # noqa: E731
    assert iid not in home()
    assert O.post(f"/spec/items/{iid}/hide", json={"flats": [W["unit"]]}).status_code == 200
    try:
        h = home()
        assert iid in h and h[iid]["source"] == "home" and h[iid]["label"] == "From another VV home"
        assert iid not in {x["id"] for x in all_pool(O, W["flats"]["T1"]["201"], source="home")[0]}  # still Specific on 201
    finally:
        O.post(f"/spec/items/{iid}/hide", json={"flats": [W["unit"]], "hidden": False})
    assert iid not in home()


# --- cache invalidation: PATCH category / archive reflected immediately
def test_cache_invalidation_on_spec_change(O, W):
    iid = W["other_item"]
    ward = cat(O, "Wardrobe")["id"]
    sofa = cat(O, "Sofa")["id"]
    try:
        O.patch(f"/spec/items/{iid}", json={"category_id": ward})
        x = next(i for i in all_pool(O, W["unit"], source="home")[0] if i["id"] == iid)
        assert ward in x["categories"]
    finally:
        O.patch(f"/spec/items/{iid}", json={"category_id": sofa})
    x = next(i for i in all_pool(O, W["unit"], source="home")[0] if i["id"] == iid)
    assert x["categories"] == [sofa]


# --- filters: each chip count equals filtered total; views; search
def test_filter_counts_match(O, W):
    d = O.get(f"/pool/flats/{W['unit']}", params={"family_id": W["fam"]}).json()
    ids = {c["name"]: c["id"] for c in d["category_ids"]}
    bad = []
    for g, vals in d["counts"].items():
        for name, n in list(vals.items())[:3]:
            v = ids.get(name, name) if g == "category" else name
            t = O.get(f"/pool/flats/{W['unit']}", params={g: v, "per": 1}).json()["total"]
            if t != n:
                bad.append((g, name, n, t))
    assert not bad, bad
    b = O.get(f"/pool/flats/{W['unit']}", params={"view": "boards"}).json()
    p = O.get(f"/pool/flats/{W['unit']}", params={"view": "pictures"}).json()
    assert b["total"] + p["total"] == d["total"] and b["total"] == DB.boards.count_documents({"mb23_status": "approved", "archived": {"$ne": True}})  # TST1: live approved library
    top = [x["room"] for x in d["items"][:24]]
    print("top rooms", top, "family", d["family"])
    assert all(r in ("Living", "Master bedroom", "Bedroom", "Guest room") for r in top[:12])


def test_search_null_room_not_matched(O, W):
    tot = O.get(f"/pool/flats/{W['unit']}", params={"per": 1}).json()["all"]
    t = O.get(f"/pool/flats/{W['unit']}", params={"q": "none", "per": 1}).json()["total"]
    print("q=none total", t, "of", tot)
    assert t < tot / 10, "search 'none' matches cards whose room/style is null (f-string renders None)"


def test_bad_params(O, W):
    assert O.get(f"/pool/flats/{W['unit']}", params={"view": "x"}).status_code == 422
    assert O.get(f"/pool/flats/{W['unit']}", params={"source": "x"}).status_code == 422
    assert O.get("/pool/flats/nope-flat").status_code in (400, 404)


# --- Unused pictures: roles, add to place, leaves list, archive restores
def test_unused_roles_and_add(O, W):
    assert client("consultant@vvinterio.test").get("/pool/unused").status_code == 403
    assert client("frontdesk@vvinterio.test").get("/pool/unused").status_code == 403
    assert client("designer@vvinterio.test").get("/pool/unused", params={"per": 1}).status_code == 200
    u = O.get("/pool/unused", params={"per": 5}).json()
    print("unused total", u["total"])
    assert 0 < u["total"] <= DB.pictures.count_documents({})  # TST1: live — unused pictures exist and are a subset of the library
    x = u["items"][0]
    tid = W["other"]["towers"]["T1"]
    r = O.post(f"/pool/unused/{x['id']}/place", json={"kind": "tower", "place_id": tid, "category_id": x["category_id"] or cat(O, "Sofa")["id"]})
    assert r.status_code == 200, r.text
    it = r.json()
    W["created"].append(it["id"])
    assert O.get("/pool/unused", params={"per": 1}).json()["total"] == u["total"] - 1
    fl = W["other"]["flats"]["T1"]["101"]
    res = O.get(f"/spec/flats/{fl}/resolved").json()
    assert it["id"] in {i["id"] for g in res["groups"] for rr in g["rooms"] for i in rr["items"]}
    # in a different flat the picture must appear once only (library pic and its new Specific copy are the same image)
    keys = {i["key"] for i in all_pool(O, W["unit"])[0]}
    print("both pic and spec in other flat:", f"pic:{x['id']}" in keys, f"spec:{it['id']}" in keys)
    assert not (f"pic:{x['id']}" in keys and f"spec:{it['id']}" in keys)
    # in its own flat neither shows in the pool (it's Specific now)
    keys_own = {i["key"] for i in all_pool(O, fl)[0]}
    assert f"pic:{x['id']}" not in keys_own and f"spec:{it['id']}" not in keys_own
    O.post(f"/spec/items/{it['id']}/archive")
    assert O.get("/pool/unused", params={"per": 1}).json()["total"] == u["total"]


def test_speed_warm(O, W):
    O.get(f"/pool/flats/{W['unit']}", params={"family_id": W["fam"]})
    ts = []
    for _ in range(3):
        t = time.time()
        assert O.get(f"/pool/flats/{W['unit']}", params={"family_id": W["fam"]}).status_code == 200
        ts.append(time.time() - t)
    print("warm", ts)
    assert min(ts) < 0.5
