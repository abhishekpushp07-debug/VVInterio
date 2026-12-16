# ASSET1: library over existing collections, draft import (schema, idempotent, never deletes), Owner review, fit-engine suggestions, assign via FM2 + undo.
import json
import os

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

import httpx
from conftest import BASE, client_for


@pytest.fixture(scope="module")
def mdb():
    load_dotenv("/app/backend/.env")
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]

GM_C1102 = "5c8e99951de3"


def test_library_counts_match_collections(owner, mdb):
    d = owner.get("/asset1/library").json()
    assert d["counts"]["picture"] == mdb.pictures.count_documents({"status": "Pre-approved"})
    assert d["counts"]["film"] == mdb.films.count_documents({"archived": {"$ne": True}})
    assert d["counts"]["walkthrough"] == mdb.tours.count_documents({"archived": {"$ne": True}})
    f = owner.get("/asset1/library", params={"kind": "picture", "room": "bedroom", "q": "wardrobe"}).json()
    assert f["items"] and all(x["kind"] == "picture" and x["room"] == "bedroom" for x in f["items"])
    assert client_for("designer@vvinterio.test").get("/asset1/library").status_code == 200


def test_import_draft_idempotent_never_deletes_and_validates(owner, mdb):
    m = json.load(open("/tmp/marine/v2/manifest.json")) if os.path.exists("/tmp/marine/v2/manifest.json") else None
    cards = [{"assetId": f"tscheck-a1-{i}", "source": "vendor", "kind": "picture", "roomType": "bedroom", "title": f"tscheck card {i}"} for i in range(3)]
    try:
        r = owner.post("/asset1/import", json={"manifest": {"assets": cards}}).json()
        assert r["imported"] == 3 and not r["errors"]
        r = owner.post("/asset1/import", json={"manifest": {"assets": cards[:1]}}).json()
        assert r["imported"] == 0 and r["unchanged"] == 1
        assert mdb.asset_cards.count_documents({"id": {"$regex": "^tscheck-a1-"}, "status": "draft"}) == 3  # omitted ones stay
        bad = owner.post("/asset1/import", json={"manifest": {"assets": [{**cards[0], "assetId": "tscheck-a1-bad", "price": 1}]}}).json()
        assert bad["imported"] == 0 and bad["errors"] and "price" in json.dumps(bad["errors"])
        assert client_for("designer@vvinterio.test").post("/asset1/import", json={"manifest": {"assets": cards}}).status_code == 403
        if m:
            r = owner.post("/asset1/import", json={"manifest": m}).json()
            assert not r["errors"] and r["imported"] + r["unchanged"] == len(m["assets"])
        assert owner.post("/asset1/cards/tscheck-a1-0/review", json={"decision": "approve"}).json()["status"] == "approved"
        assert owner.post("/asset1/cards/tscheck-a1-1/review", json={"decision": "reject"}).json()["status"] == "rejected"
        lib = owner.get("/asset1/library", params={"q": "tscheck card"}).json()["items"]
        assert [x["id"] for x in lib] == ["tscheck-a1-0"]
    finally:
        mdb.asset_cards.delete_many({"id": {"$regex": "^tscheck-a1-"}})


def test_suggest_ranked_and_assign_undo(owner, mdb):
    d = owner.get(f"/asset1/suggest/{GM_C1102}").json()
    assert d["rooms"] and all(c["options"] for r in d["rooms"] for c in r["categories"])
    o = next(o for r in d["rooms"] for c in r["categories"] for o in c["options"] if o["picture"])
    assert o["size_line"] and o["tier"]
    before = mdb.fit_cur.find_one({"oid": o["option_id"]}, {"_id": 0, "pic": 1, "hist": 1})
    alt = next(x for r in d["rooms"] for c in r["categories"] for x in c["options"] if x["picture"] and x["picture"]["id"] != o["picture"]["id"])
    assert owner.post(f"/fm2/options/{o['option_id']}/choose", json={"picture_id": alt["picture"]["id"]}).status_code == 200
    assert owner.post(f"/fm2/options/{o['option_id']}/undo").status_code == 200
    after = mdb.fit_cur.find_one({"oid": o["option_id"]}, {"_id": 0, "pic": 1})
    assert (after or {}).get("pic") == (before or {}).get("pic")


def _c(aid, **kw):
    v = kw.pop("variants", [{"role": "primary", "stableVariantId": f"{aid}-main", "variantId": "day", "path": "d0.jpg", "bytes": 100, "sha256": "a" * 64, "version": 1}])
    return {"assetId": aid, "source": "experience", "kind": "pano", "roomType": "living", "credit": "VV", "variants": v, **kw}


POSTER = {"role": "supporting", "stableVariantId": "tscheck-a7-poster", "variantId": "poster", "path": "p0.jpg", "bytes": 50, "sha256": "b" * 64, "version": 1}


def test_a1007_replace_retire_inplace_material_extract(owner, mdb):
    imp = lambda cards, **k: owner.post("/asset1/import", json={"manifest": {"assets": cards}, **k}).json()  # noqa: E731
    try:
        assert imp([_c("tscheck-a7-pano", variants=[_c("x")["variants"][0] | {"stableVariantId": "tscheck-a7-main"}, POSTER]),
                    _c("tscheck-a7-film", kind="film", variants=[{"role": "primary", "stableVariantId": "tscheck-a7-mp4", "path": "f.mp4", "bytes": 900, "sha256": "c" * 64, "version": 1}, POSTER])])["imported"] == 2
        assert mdb.asset_files.count_documents({"sha256": "b" * 64}) == 1  # the poster is stored once for the pano and the film
        lib = owner.get("/asset1/library", params={"q": "tscheck-a7"}).json()["items"]
        assert all(x["kind"] != "poster" for x in lib)  # the poster is never its own card
        # in-place byte change (same version, other digest) is refused
        r = imp([_c("tscheck-a7-pano", variants=[{"role": "primary", "stableVariantId": "tscheck-a7-main", "variantId": "day", "path": "d0.jpg", "bytes": 101, "sha256": "d" * 64, "version": 1}, POSTER])])
        assert r["errors"] and "File or history changed in place" in str(r["errors"])
        # replace = a new version under the same ids, history kept
        r = imp([_c("tscheck-a7-pano", variants=[{"role": "primary", "stableVariantId": "tscheck-a7-main", "variantId": "day", "path": "d1.jpg", "bytes": 101, "sha256": "d" * 64, "version": 2}, POSTER])])
        assert r["versioned"] == 1
        v = next(x for x in owner.get("/asset1/cards/tscheck-a7-pano/export").json()["card"]["variants"] if x["stableVariantId"] == "tscheck-a7-main")
        assert v["version"] == 2 and v["previousFiles"][0]["sha256"] == "a" * 64 and v["previousFiles"][0]["path"] == "d0.jpg"
        # material changes (credit / source / variantId) are recorded and send the card back to draft, never ignored
        for change in ({"credit": "Other"}, {"source": "vendor"}):
            mdb.asset_cards.update_one({"id": "tscheck-a7-pano"}, {"$set": {"status": "approved"}})
            assert imp([_c("tscheck-a7-pano", **change, variants=[v, POSTER])])["versioned"] == 1
            d = mdb.asset_cards.find_one({"id": "tscheck-a7-pano"})
            assert d["status"] == "draft" and list(change)[0] in str(d["history"][-1]["change"])
        assert imp([_c("tscheck-a7-pano", credit="Other", source="vendor", variants=[v | {"variantId": "night"}, POSTER])])["versioned"] == 1
        # retire hides; a retired record never takes new text or files
        assert imp([_c("tscheck-a7-pano", credit="Other", source="vendor", action="retire", variants=[v | {"variantId": "night"}, POSTER])])["retired"] == 1
        assert not owner.get("/asset1/library", params={"q": "tscheck-a7-pano"}).json()["items"]
        r = imp([_c("tscheck-a7-pano", title="new caption", variants=[v | {"variantId": "night"}, POSTER])])
        assert r["held"] and "Retired" in r["held"][0]["reason"] and "title" not in mdb.asset_cards.find_one({"id": "tscheck-a7-pano"})["card"]
        # extract (film alone): poster kept once; extra card, lost poster, zero file and unconfirmed-visible item are rejected
        film = mdb.asset_cards.find_one({"id": "tscheck-a7-film"})["card"]
        assert imp([film], extract=True)["unchanged"] == 1 and mdb.asset_files.count_documents({"sha256": "b" * 64}) == 1
        bad = [imp([_c("tscheck-a7-extra")], extract=True), imp([film | {"variants": film["variants"][:1]}], extract=True),
               imp([film | {"variants": [film["variants"][0] | {"bytes": 0, "version": 9}, POSTER]}], extract=True),
               imp([film | {"items": [{"itemId": "i1", "optionType": "tv-unit", "W": None, "D": None, "H": None, "visible": True, "confirmed": False}]}], extract=True)]
        msgs = [str(x["errors"]) for x in bad]
        assert "Extra card" in msgs[0] and "Lost supporting file" in msgs[1] and "Substituted zero" in msgs[2] and "not confirmed" in msgs[3]
        # unknown geometry stays blank through import and export; drafts keep vocabulary unresolved
        assert imp([_c("tscheck-a7-room", room={"L": None, "W": None, "openings": []})])["imported"] == 1
        e = owner.get("/asset1/cards/tscheck-a7-room/export").json()
        assert e["card"]["room"] == {"L": None, "W": None, "openings": []} and e["vocabulary"] == "unresolved" and e["status"] == "draft"
    finally:
        mdb.asset_cards.delete_many({"id": {"$regex": "^tscheck-a7-"}})
        mdb.asset_files.delete_many({"first_asset": {"$regex": "^tscheck-a7-"}})


def test_marine_v2_digest_41_drafts_and_blank_sizes(owner, mdb):
    import hashlib
    p = "/tmp/marine/v2/manifest.json"
    if not os.path.exists(p):
        pytest.skip("Marine v2 manifest not staged in this container")
    assert hashlib.sha256(open(p, "rb").read()).hexdigest().startswith("ab15c839")
    m = json.load(open(p))
    r = owner.post("/asset1/import", json={"manifest": m}).json()
    assert not r["errors"] and r["imported"] + r["unchanged"] == 41
    for a in m["assets"]:
        c = mdb.asset_cards.find_one({"id": a["assetId"]})["card"]
        assert "room" not in c and "items" not in c  # Marine has no geometry yet: nothing is inferred


def test_a113_use_label_counts_flats_reached(owner):
    d = owner.get(f"/asset1/suggest/{GM_C1102}").json()
    assert d["rooms"] and all(isinstance(r["shared_flats"], int) and r["shared_flats"] >= 1 for r in d["rooms"])  # FM2 sharing reaches at least this flat


def test_h1_handoff_zip_owner_only(owner):
    import hashlib, io, zipfile
    r = owner.get("/asset1/handoff.zip")
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    z = zipfile.ZipFile(io.BytesIO(r.content))
    sums = dict(line.split("  ")[::-1] for line in z.read("SHA256SUMS").decode().split("\n") if line)
    assert set(sums) == {"reply_005.md", "vv_option_types.json", "vv_clearance_rules.json", "asset_card.schema.json", "measure_sheet.schema.json", "schema_diff.md", "sample_room_master.json"}
    assert all(hashlib.sha256(z.read(n)).hexdigest() == h for n, h in sums.items())
    for role in ("designer", "consultant"):
        assert client_for(f"{role}@vvinterio.test").get("/asset1/handoff.zip").status_code == 403
    assert httpx.get(f"{BASE}/asset1/handoff.zip", timeout=30).status_code == 401
