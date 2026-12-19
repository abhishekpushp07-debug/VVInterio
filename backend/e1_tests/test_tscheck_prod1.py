# PROD1: product categories + products per space (REQ-1720..1736) on a tscheck project (removed after); Object Storage via media.make_asset.
import os
import statistics
import time
import uuid

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import client_for
from test_tscheck_pat1 import files, jpg

load_dotenv("/app/backend/.env")


@pytest.fixture(scope="module")
def mdb():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


def model_for(owner, tid, code_text, ref):
    owner.post(f"/vv/towers/{tid}/paste", json={"text": code_text})
    flats = {x["code"]: x["id"] for f in owner.get(f"/vv/towers/{tid}").json()["floors"] for x in f["flats"]}
    m = owner.post(f"/vv/towers/{tid}/models", json={"ref_unit_id": flats[ref]}).json()
    m = owner.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n} for n in m["suggestions"]]}).json()
    return m, flats


@pytest.fixture(scope="module")
def ctx(owner, mdb):
    p = owner.post("/vv/projects", json={"name": f"tscheck PROD1 {uuid.uuid4().hex[:6]}"}).json()
    sid = p["project"]["id"]
    tw = {t["name"]: t["id"] for t in p["towers"]}
    m, flats = model_for(owner, tw["Aqua"], "101\n102\n103\n104", "101")
    owner.post(f"/vv/towers/{tw['Aqua']}/apply-model", json={"ids": [flats[c] for c in ("102", "103", "104")], "model_id": m["id"]})
    yield {"sid": sid, "tw": tw, "flats": flats, "mid": m["id"], "sp": {s["name"]: s["id"] for s in m["spaces"]}, "m": m}
    aids = [a for x in mdb.vv_items.find({"site_id": sid}, {"asset_id": 1, "replaced_from": 1}) for a in (x.get("asset_id"), x.get("replaced_from")) if a]
    mdb.assets.delete_many({"id": {"$in": aids}, "source": {"$in": ["prod1", "pat1"]}})
    for c in ("vv_items", "vv_categories", "units", "floors", "towers", "vv1_log", "models"):
        mdb[c].delete_many({"site_id": sid})
    mdb.sites.delete_one({"id": sid, "test_only": True})


def cats(owner, ctx, space="Living room"):
    return {c["name"]: c for c in owner.get(f"/vv/models/{ctx['mid']}/spaces/{ctx['sp'][space]}/products").json()["categories"]}


def fill(mdb, c, n, start=0):
    """Fast direct inserts (no pictures) for count / speed rules — test data only, removed with the project."""
    docs = [{"id": uuid.uuid4().hex, "kind": "product", "owner_kind": c["owner_kind"], "owner_id": c["owner_id"], "space_id": c["space_id"], "space_key": c["space_key"],
             "cat_id": c["id"], "cat_key": c["cat_key"], "site_id": c["site_id"], "tower_id": c.get("tower_id"), "asset_id": f"tscheck-{uuid.uuid4().hex[:8]}",
             "sha": uuid.uuid4().hex, "name": f"p{start + i}", "order": 1000 + start + i, "hidden_units": [], "archived_at": None, "deleted_at": None} for i in range(n)]
    if docs:
        mdb.vv_items.insert_many(docs)
    return [d["id"] for d in docs]


def change(owner, ctx, starts):
    return next(c for c in owner.get(f"/vv/projects/{ctx['sid']}/changes").json()["changes"] if c["text"].startswith(starts) and c["can_undo"])


def test_categories_add_rename_reorder(ctx, owner):  # REQ-1720/1721 (JRN-1300)
    s = next(x for x in owner.get(f"/vv/models/{ctx['mid']}/products").json()["spaces"] if x["name"] == "Living room")
    assert {"Sofa", "TV cabinet", "False ceiling", "Trophy cabinet", "Temple"} <= set(s["suggestions"])
    beds = next(x for x in owner.get(f"/vv/models/{ctx['mid']}/products").json()["spaces"] if x["name"] == "Guest/Child room")
    assert "Wardrobe" in beds["suggestions"]
    url = f"/vv/models/{ctx['mid']}/spaces/{ctx['sp']['Living room']}/categories"
    r = owner.post(url, json={"names": ["Sofa", "TV cabinet", "False ceiling", "Trophy unit", " sofa "]}).json()
    assert [c["name"] for c in r["categories"]] == ["Sofa", "TV cabinet", "False ceiling", "Trophy unit"] and all(c["count"] == 0 and c["max"] == 100 for c in r["categories"])
    c = cats(owner, ctx)
    assert owner.patch(f"/vv/categories/{c['Trophy unit']['id']}", json={"name": "Trophy cabinet"}).json()["name"] == "Trophy cabinet"
    assert owner.patch(f"/vv/categories/{c['Sofa']['id']}", json={"name": "TV cabinet"}).status_code == 409
    ids = [c[n]["id"] for n in ("TV cabinet", "Sofa", "False ceiling", "Trophy unit")]
    owner.put("/vv/categories/order", json={"ids": ids})
    assert list(cats(owner, ctx)) == ["TV cabinet", "Sofa", "False ceiling", "Trophy cabinet"]
    owner.put("/vv/categories/order", json={"ids": [ids[1], ids[0], ids[2], ids[3]]})


def test_upload_duplicate_refusals_checklist(ctx, owner):  # REQ-1722/1724/1729 (JRN-1301)
    c = cats(owner, ctx)
    f = files(11, 200)
    r = owner.post(f"/vv/categories/{c['Sofa']['id']}/products", files=f + [("files", ("again.jpg", f[3][1][1], "image/jpeg")),
                                                                         ("files", ("photo.heic", b"\x00\x00\x00\x18ftypheic" + b"0" * 64, "image/heic"))]).json()
    assert r["added"] == 11 and [x["reason"] for x in r["refused"]] == ["Already in Sofa", "Save it as JPG"] and r["count"] == 11
    again = owner.post(f"/vv/categories/{c['Sofa']['id']}/products", files=[("files", ("dup.jpg", f[0][1][1], "image/jpeg"))]).json()
    assert again["added"] == 0 and again["refused"][0]["reason"] == "Already in Sofa"
    rows = [x["missing"] for x in owner.get(f"/vv/models/{ctx['mid']}").json()["checklist"] if x["key"].startswith("products")]
    assert "Living room · TV cabinet: 0 of min 10" in rows and not any("· Sofa:" in x for x in rows)
    assert cats(owner, ctx)["Sofa"]["count"] == 11


def test_details_ftin_and_bulk_undo(ctx, owner):  # REQ-1725/1726/1734 (JRN-1303/1304)
    it = cats(owner, ctx)["Sofa"]["items"]
    p = owner.patch(f"/vv/products/{it[0]['id']}", json={"name": "Aria 3-seater", "w": 210, "d": 90, "h": 85, "material": "Fabric", "finish": "Matte", "notes": "tscheck",
                                                        "brand": "Studio"}).json()
    assert p["size_ft"] == "6′10¾″ × 2′11½″ × 2′9½″" and p["material"] == "Fabric"
    again = cats(owner, ctx)["Sofa"]["items"][0]
    assert again["name"] == "Aria 3-seater" and again["w"] == 210 and again["finish"] == "Matte"
    five = [x["id"] for x in it[:5]]
    assert owner.post("/vv/products/bulk", json={"ids": five, "set": {"material": "Leather"}}).json()["updated"] == 5
    assert [x["material"] for x in cats(owner, ctx)["Sofa"]["items"][:5]] == ["Leather"] * 5
    r = owner.post(f"/vv/changes/{change(owner, ctx, 'Bulk edit of 5')['id']}/undo").json()
    assert "5 products set back" in r["message"]
    assert [x["material"] for x in cats(owner, ctx)["Sofa"]["items"][:5]] == ["Fabric", "", "", "", ""]


def test_default_and_allow_several(ctx, owner):  # REQ-1727/1728 (JRN-1305/1306)
    c = cats(owner, ctx)
    owner.post(f"/vv/categories/{c['TV cabinet']['id']}/products", files=files(7, 300))
    it = cats(owner, ctx)["TV cabinet"]["items"]
    assert it[0]["first"] and [x["default"] for x in it].count(True) == 1
    owner.put(f"/vv/categories/{c['TV cabinet']['id']}/default", json={"item_id": it[3]["id"]})
    it = cats(owner, ctx)["TV cabinet"]["items"]
    assert [x["default"] for x in it] == [False, False, False, True, False, False, False] and not it[3].get("first")
    owner.put(f"/vv/categories/{c['TV cabinet']['id']}/default", json={"item_id": it[5]["id"]})
    assert [x["id"] for x in cats(owner, ctx)["TV cabinet"]["items"] if x["default"]] == [it[5]["id"]]
    mb = f"/vv/models/{ctx['mid']}/spaces/{ctx['sp']['Master bedroom']}/categories"
    w = next(x for x in owner.post(mb, json={"names": ["Wardrobe"]}).json()["categories"] if x["name"] == "Wardrobe")
    assert owner.patch(f"/vv/categories/{w['id']}", json={"allow_several": True}).json()["allow_several"] is True
    assert cats(owner, ctx, "Master bedroom")["Wardrobe"]["allow_several"] is True


def test_remove_category_and_undo(ctx, owner, mdb):  # REQ-1721/1734 (JRN-1308)
    c = cats(owner, ctx)["False ceiling"]
    raw = mdb.vv_categories.find_one({"id": c["id"]}, {"_id": 0})
    fill(mdb, raw, 12)
    r = owner.delete(f"/vv/categories/{c['id']}").json()
    assert r == {"removed": "False ceiling", "products": 12} and "False ceiling" not in cats(owner, ctx)
    r = owner.post(f"/vv/changes/{change(owner, ctx, 'Removed False ceiling')['id']}/undo").json()
    assert "category and 12 products restored" in r["message"] and cats(owner, ctx)["False ceiling"]["count"] == 12


def test_shared_from_tower_and_limit_100(ctx, owner, mdb):  # REQ-1723/1731 (JRN-1309/1302)
    aq = ctx["tw"]["Aqua"]
    sh = owner.post(f"/vv/shared/tower/{aq}/categories", json={"space": "Living room", "names": ["Sofa"]}).json()
    sc = next(c for s in sh["spaces"] if s["name"] == "Living room" for c in s["categories"] if c["name"] == "Sofa")
    assert owner.post(f"/vv/categories/{sc['id']}/products", files=files(5, 400)).json()["added"] == 5
    sofa = cats(owner, ctx)["Sofa"]
    assert sofa["count"] == 16 and [x["label"] for x in sofa["items"][-5:]] == ["From tower"] * 5
    raw = mdb.vv_categories.find_one({"id": sofa["id"]}, {"_id": 0})
    fill(mdb, raw, 100 - 16)
    r = owner.post(f"/vv/categories/{sofa['id']}/products", files=files(3, 500)).json()
    assert r["added"] == 0 and [x["reason"] for x in r["refused"]] == ["Sofa already has 100 products"] * 3
    assert cats(owner, ctx)["Sofa"]["count"] == 100


def test_hide_and_pack(ctx, owner):  # REQ-1732/1733 (JRN-1310)
    it = cats(owner, ctx)["TV cabinet"]["items"]
    for x in it[:2]:
        owner.post(f"/vv/products/{x['id']}/hide", json={"unit_ids": [ctx["flats"]["103"], ctx["flats"]["104"]]})
    p103, p102 = (owner.get(f"/vv/flats/{ctx['flats'][c]}/pack").json() for c in ("103", "102"))
    lr = lambda p: next(s for s in p["spaces"]["list"] if s["name"] == "Living room")  # noqa: E731
    tv103 = next(c for c in lr(p103)["categories"] if c["name"] == "TV cabinet")
    tv102 = next(c for c in lr(p102)["categories"] if c["name"] == "TV cabinet")
    assert len(tv102["products"]) == 7 and len(tv103["products"]) == 5 and not {x["id"] for x in it[:2]} & {x["id"] for x in tv103["products"]}
    assert sum(x["default"] for x in tv102["products"]) == 1 and "allow_several" in tv102
    sofa = next(c for c in lr(p102)["categories"] if c["name"] == "Sofa")
    assert {x["source"] for x in sofa["products"]} == {"model", "tower"}
    mb = next(s for s in p102["spaces"]["list"] if s["name"] == "Master bedroom")
    assert mb["categories"][0]["allow_several"] is True
    assert "patterns" in lr(p102)


def test_confirm_rule_and_needs_attention(ctx, owner, mdb):  # REQ-1729/1730 (JRN-1307)
    for s in ctx["m"]["spaces"]:  # PAT1's rule met everywhere (test data)
        mdb.vv_items.insert_many([{"id": uuid.uuid4().hex, "kind": "pattern", "owner_kind": "model", "owner_id": ctx["mid"], "space_id": s["id"], "space_key": s["name"].lower(),
                                   "site_id": ctx["sid"], "tower_id": ctx["tw"]["Aqua"], "asset_id": "tscheck", "order": i, "hidden_units": [], "archived_at": None,
                                   "deleted_at": None} for i in range(3)])
    gaps = [g["text"] for g in owner.get(f"/vv/models/{ctx['mid']}").json()["gaps_list"]]
    assert "Living room · TV cabinet: add 3 more products" in gaps  # FIX1: the minimum is advice, not a Confirm blocker
    owner.put(f"/vv/models/{ctx['mid']}/gallery", json={"url": "https://photos.app.goo.gl/tscheckProd1"})
    c = cats(owner, ctx)
    for name in ("TV cabinet", "Trophy cabinet"):
        fill(mdb, mdb.vv_categories.find_one({"id": c[name]["id"]}, {"_id": 0}), 10 - c[name]["count"], 2000)
    w = cats(owner, ctx, "Master bedroom")["Wardrobe"]
    fill(mdb, mdb.vv_categories.find_one({"id": w["id"]}, {"_id": 0}), 10, 3000)
    r = owner.post(f"/vv/models/{ctx['mid']}/confirm")
    assert r.status_code == 200 and r.json()["status"] == "confirmed"  # Balconies etc. have 0 categories and don't block
    tv = cats(owner, ctx)["TV cabinet"]["items"]
    owner.post(f"/vv/products/{tv[0]['id']}/archive", json={"archived": True})
    m = owner.get(f"/vv/models/{ctx['mid']}").json()
    assert m["status"] == "confirmed" and "Living room · TV cabinet: add 1 more product" in [g["text"] for g in m["gaps_list"]]
    owner.post(f"/vv/products/{tv[0]['id']}/archive", json={"archived": False})


def test_view_only_roles(ctx):  # REQ-1735 (JRN-1312)
    for who in ("consultant@vvinterio.test", "frontdesk@vvinterio.test"):
        c = client_for(who)
        r = c.get(f"/vv/models/{ctx['mid']}/spaces/{ctx['sp']['Living room']}/products")
        assert r.status_code == 200 and r.json()["can_edit"] is False and r.json()["categories"]
        assert c.post(f"/vv/models/{ctx['mid']}/spaces/{ctx['sp']['Living room']}/categories", json={"names": ["X"]}).status_code == 403
        cid = r.json()["categories"][0]["id"]
        assert c.post(f"/vv/categories/{cid}/products", files=files(1, 600)).status_code == 403
        assert c.patch(f"/vv/categories/{cid}", json={"allow_several": True}).status_code == 403


def test_pack_speed_1500(ctx, owner, mdb):  # Q-1721: 8 spaces, 30 categories, 1,500 products ≤ 500 ms
    m, flats = model_for(owner, ctx["tw"]["Marine"], "201\n202", "201")
    owner.post(f"/vv/towers/{ctx['tw']['Marine']}/apply-model", json={"ids": [flats["202"]], "model_id": m["id"]})
    assert len(m["spaces"]) == 8
    for i, s in enumerate(m["spaces"]):
        owner.post(f"/vv/models/{m['id']}/spaces/{s['id']}/categories", json={"names": [f"Cat {j}" for j in range(4 if i < 6 else 3)]})
    allc = list(mdb.vv_categories.find({"owner_id": m["id"], "deleted_at": None}, {"_id": 0}))
    assert len(allc) == 30
    for c in allc:
        fill(mdb, c, 50)
    owner.get(f"/vv/flats/{flats['202']}/pack")
    times = []
    for _ in range(20):
        t = time.perf_counter()
        r = owner.get(f"/vv/flats/{flats['202']}/pack")
        times.append((time.perf_counter() - t) * 1000)
    assert r.status_code == 200 and sum(len(c["products"]) for s in r.json()["spaces"]["list"] for c in s.get("categories", [])) == 1500
    print(f"\nPROD1 pack 1,500 products: median {statistics.median(times):.0f} ms, max {max(times):.0f} ms")
    assert statistics.median(times) < 500
    assert jpg(1)
