"""HJ2 — Home Jewels complete: food reject, 7 tags, palette, Check tags, curation API (roles, bulk + Undo, audit), coverage, dupes, similar, CSV, bundle.
Tiny local images only; never calls AI or an external source (REQ-2257)."""
import asyncio
import io
import os
import re
import sys
import uuid

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import client_for  # noqa: E402

import hj1  # noqa: E402
import hj2  # noqa: E402
SERIAL = "tags"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)

PFX = "t-hj2-"
CTO = "CTO (on Owner's behalf)"


def tiny(colours=((200, 40, 40), (240, 234, 220))):
    im = Image.new("RGB", (40, 30), colours[0])
    im.paste(Image.new("RGB", (20, 30), colours[1]), (20, 0))
    return im


def _db():
    from pymongo import MongoClient
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def item(n, **kw):
    t = {"category": "vases", "room": ["Living room"], "style": "Minimal", "material": ["Ceramic"], "placement": "table", "size": "small",
         "palette": [{"hex": "#c82828", "name": "Red", "share": 0.5}, {"hex": "#f0eadc", "name": "Ivory", "share": 0.5}]}
    return {"id": f"{PFX}{n}", "category": "vases", "status": "ready", "source": "pixabay", "source_id": f"{PFX}{n}", "source_url": "https://pixabay.com/x", "title": "vase",
            "author": "A. Maker", "credit": {"name": "A. Maker", "source": "Pixabay"}, "licence": {"label": "Pixabay Content Licence"}, "asset_id": None, "sha256": f"sha{n}",
            "phash": f"{(0xF0F0F0F0F0F0F0F0 ^ n):016x}", "score": -1, "tags": t, "tag_conf": {k: 0.9 for k in hj2.AI_TAGS}, "check_tags": False,
            "jewel_title": f"Red ceramic vase {n}", "description": "A small red ceramic vase for a side table.", **kw}


@pytest.fixture(scope="module")
def seeded():
    db = _db()
    db.hj_items.delete_many({"id": {"$regex": f"^{PFX}"}})
    db.hj_items.insert_many([item(n) for n in range(1, 7)] + [item(7, status="approved", approved_by=CTO), item(8, status="approved", approved_by=CTO), item(9, status="approved", approved_by=CTO),
                             item(10, tag_conf={**{k: 0.9 for k in hj2.AI_TAGS}, "placement": 0.4}, check_tags=True)])
    calls = db.ai_calls.count_documents({"kind": "hj2_tag"})
    yield db
    db.hj_items.delete_many({"id": {"$regex": f"^{PFX}"}})
    db.hj_audit.delete_many({"item_ids": {"$regex": f"^{PFX}"}})
    db.hj_dupe_keep.delete_many({"pair": {"$regex": f"^{PFX}"}})
    assert db.ai_calls.count_documents({"kind": "hj2_tag"}) == calls  # the paid-AI gate saw 0 tagging calls from tests


@pytest.fixture(scope="module")
def roles():
    return {r: client_for(f"{r}@vvinterio.test") for r in ("owner", "designer", "frontdesk", "estimator")}


def test_food_words_and_ai_flag():
    assert hj1.food_words({"title": "fruit basket on table", "category": "baskets"}) == "food"
    assert hj1.food_words({"title": "brass tea light holder", "category": "diyas"}) is None
    assert hj1.food_words({"title": "coffee table tray styling", "category": "lamps"}) is None
    assert hj1.food_words({"title": "teapot on a shelf", "category": "bookends"}) == "soft"
    assert hj1.verdict({"food_subject": True, "decor_item": True}) == "food" and hj1.REASONS["food"] == "Food is the subject"


def test_food_recheck_rejects_fixture_without_ai(monkeypatch, seeded):
    seeded.hj_items.insert_one(item(50, title="fruit basket on table", category="baskets"))

    async def no_ai(*a, **k):
        raise AssertionError("AI must not be called")
    monkeypatch.setattr(hj1, "judge", no_ai)
    asyncio.run(hj1.food_recheck({"rejects": {}}, ids=[f"{PFX}50"]))
    d = seeded.hj_items.find_one({"id": f"{PFX}50"})
    assert d["status"] == "rejected" and d["reason_label"] == "Food is the subject"


def test_palette_from_pixels():
    p = hj2.palette(tiny())
    names = [x["name"] for x in p]
    assert 1 <= len(p) <= 5 and "Red" in names and ("Ivory" in names or "White" in names)
    assert abs(sum(x["share"] for x in p) - 1) < 0.05


def test_clean_tags_vocab_conf_and_text():
    raw = {"category": "lamps", "room": ["living room", "Garage"], "style": "Boho", "material": ["brass", "Ceramic"], "placement": "Wall", "size": "statement",
           "conf": {"category": 0.95, "room": 0.8, "style": 0.9, "material": 0.7, "placement": 0.9, "size": 0.55},
           "title": "Gorgeous brass wall sconce lamp for ₹999 today", "description": "A warm brass sconce that costs ₹2,500 and casts soft light across a reading corner beside the bed in any bedroom or study"}
    t = hj2.clean_tags(raw, "sconces")
    assert t["tags"]["room"] == ["Living room"] and t["tags"]["material"] == ["Brass", "Ceramic"] and t["tags"]["placement"] == "wall"
    assert t["tags"]["style"] is None and t["tag_conf"]["style"] == 0 and t["tags"]["category"] == "sconces" and t["tag_conf"]["category"] <= 0.4
    assert t["check_tags"] is True
    assert len(t["jewel_title"].split()) <= 6 and len(t["description"].split()) <= 18 and "₹" not in t["jewel_title"] + t["description"]
    for k, v in t["tags"].items():
        assert v is None or all(x in hj2.VOCAB[k] for x in (v if isinstance(v, list) else [v]))


def test_roles(seeded, roles):
    assert roles["designer"].post("/hj2/review", json={"ids": [f"{PFX}1"], "action": "approve"}).status_code == 403
    assert roles["frontdesk"].post("/hj2/review", json={"ids": [f"{PFX}1"], "action": "hold"}).status_code == 403
    assert roles["estimator"].get("/hj2/items").status_code == 403
    assert roles["frontdesk"].post("/hj2/tags", json={"ids": [f"{PFX}1"], "set": {"size": "medium"}}).status_code == 403
    assert roles["designer"].get("/hj2/export.csv").status_code == 403


def test_designer_bulk_placement_audit_undo(seeded, roles):
    ids = [f"{PFX}{n}" for n in (1, 2, 3)]
    r = roles["designer"].post("/hj2/tags", json={"ids": ids, "set": {"placement": "wall"}})
    assert r.status_code == 200, r.text
    assert all(seeded.hj_items.find_one({"id": i})["tags"]["placement"] == "wall" for i in ids)
    h = roles["designer"].get(f"/hj2/items/{ids[0]}").json()["history"]
    assert h[0]["action"] == "tags" and h[0]["actor"] == "Kavya Iyer"
    assert roles["designer"].post("/hj2/tags", json={"ids": ids, "set": {"placement": "attic"}}).status_code == 422
    assert roles["designer"].post(f"/hj2/undo/{r.json()['undo']}").status_code == 200
    assert all(seeded.hj_items.find_one({"id": i})["tags"]["placement"] == "table" for i in ids)


def test_owner_unapprove_cto_then_undo(seeded, roles):
    ids = [f"{PFX}{n}" for n in (7, 8, 9)]
    s = roles["owner"].get("/hj2/summary").json()
    assert s["banner"] == "Approved by CTO on your behalf — review any time" and s["cto_approved"] >= 3
    r = roles["owner"].post("/hj2/review", json={"ids": ids, "action": "unapprove"})
    assert r.status_code == 200 and all(seeded.hj_items.find_one({"id": i})["status"] == "ready" for i in ids)
    assert roles["owner"].post(f"/hj2/undo/{r.json()['undo']}").status_code == 200
    assert all(seeded.hj_items.find_one({"id": i})["status"] == "approved" and seeded.hj_items.find_one({"id": i})["approved_by"] == CTO for i in ids)


def test_owner_bulk_hold_reject_approve_undo(seeded, roles):
    for action, st in (("hold", "held"), ("reject", "rejected"), ("approve", "approved")):
        r = roles["owner"].post("/hj2/review", json={"ids": [f"{PFX}4", f"{PFX}5"], "action": action})
        assert r.status_code == 200 and seeded.hj_items.find_one({"id": f"{PFX}4"})["status"] == st
        roles["owner"].post(f"/hj2/undo/{r.json()['undo']}")
        assert seeded.hj_items.find_one({"id": f"{PFX}4"})["status"] == "ready"
    assert roles["designer"].post("/hj2/review", json={"ids": [f"{PFX}4"], "action": "hold"}).status_code == 200


def test_check_tags_queue_and_fix(seeded, roles):
    q = roles["designer"].get("/hj2/items", params={"status": "live", "check": True, "category": "vases"}).json()
    assert f"{PFX}10" in [i["id"] for i in q["items"]]
    roles["designer"].post("/hj2/tags", json={"ids": [f"{PFX}10"], "set": {"placement": "floor"}})
    q = roles["designer"].get("/hj2/items", params={"status": "live", "check": True, "category": "vases"}).json()
    assert f"{PFX}10" not in [i["id"] for i in q["items"]]


def test_facets_similar_coverage_dupes(seeded, roles):
    o = roles["owner"]
    f = o.get("/hj2/items", params={"status": "live", "category": "vases", "colour": "Red"}).json()
    assert f["total"] >= 9 and f["facets"]["style"].get("Minimal")
    d = o.get(f"/hj2/items/{PFX}1").json()
    assert 1 <= len(d["similar"]) <= 8 and PFX + "1" not in [s["id"] for s in d["similar"]]
    c = o.get("/hj2/coverage").json()
    assert c["cells"].get("Living room|vases", 0) >= 9 and any(g["kind"] == "cell" for g in c["gaps"])
    p = o.get("/hj2/dupes").json()["pairs"]
    mine = [x for x in p if x["a"]["id"].startswith(PFX) and x["b"]["id"].startswith(PFX)]
    assert mine and all(x["distance"] <= 10 for x in mine)
    o.post("/hj2/dupes/keep", json={"a": mine[0]["a"]["id"], "b": mine[0]["b"]["id"]})
    p2 = o.get("/hj2/dupes").json()["pairs"]
    assert (mine[0]["a"]["id"], mine[0]["b"]["id"]) not in [(x["a"]["id"], x["b"]["id"]) for x in p2]


def test_csv_export_owner(seeded, roles):
    r = roles["owner"].get("/hj2/export.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    head, *rows = r.text.splitlines()
    assert head.startswith("id,status,category,title,description,room,style,material,placement,size,palette,licence,author,credit,source,source_url")
    mine = [x for x in rows if x.startswith(f"{PFX}1,")]
    assert mine and "Pixabay Content Licence" in mine[0] and "https://pixabay.com/x" in mine[0]


def test_bundle_export_import_revert(tmp_path):
    from motor.motor_asyncio import AsyncIOMotorClient
    import hj2_bundle

    async def go():
        cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
        src, dst = cl[f"t_hj2_src_{uuid.uuid4().hex[:6]}"], cl[f"t_hj2_dst_{uuid.uuid4().hex[:6]}"]
        buf = io.BytesIO()
        tiny().save(buf, "PNG")
        data = buf.getvalue()
        await src.assets.insert_one({"id": "a1", "mime": "image/png", "source_key": "hj:test:1", "variants": {}, "meta": {}})
        await src.hj_items.insert_one(item(1, asset_id="a1"))
        await src.hj_categories.insert_one({"key": "vases", "name": "Vases"})

        async def read(aid):
            return data, "image/png"

        async def missing(aid):
            raise KeyError(aid)
        put = lambda path, b, mime: {"path": f"mem://{path}"}  # noqa: E731
        try:
            e = await hj2_bundle.export(src, str(tmp_path), read=read)
            assert e["items"] == 1 and os.listdir(tmp_path / "files")
            r = await hj2_bundle.import_bundle(dst, str(tmp_path), put=put, exists=missing)
            assert r["items"] == 1 and r["assets"] == 1 and (await dst.assets.find_one({"id": "a1"}))["variants"]["original"]["path"].startswith("mem://")
            again = await hj2_bundle.import_bundle(dst, str(tmp_path), put=put, exists=missing)
            assert again["items"] == 0  # insert-only by id
            v = await hj2_bundle.revert(dst, r["batch"])
            assert v["reverted"] == 1 and await dst.hj_items.count_documents({}) == 0 and await dst.assets.count_documents({}) == 0
        finally:
            await cl.drop_database(src.name)
            await cl.drop_database(dst.name)
    asyncio.run(go())


def test_not_in_present_tv_share_book():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for f in ("pre5.py", "book1.py", "book2.py", "families.py", "card1.py", "hrt1.py", "present2.py"):
        p = os.path.join(root, f)
        if os.path.exists(p):
            src = open(p).read()
            assert "hj_items" not in src and not re.search(r"import hj[12]\b", src), f  # HJ3 (approved-only) is the one door
