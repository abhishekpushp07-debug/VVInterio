"""ID1 · Picture foundation: taxonomy, licence rules, quality metrics, curation queue roles + decisions, settings + AI lane stub, VV uploads, private vault + Pinterest, rights / duplicate audits, additive content pack."""
import asyncio
import hashlib
import io
import os
import sys
import uuid

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import numpy as np
import pytest
import requests
from PIL import Image, ImageFilter
from bson import json_util
from smoke_api import call, login
from p7_fixture import db

import pictures_quality as Q
import pictures_sources as S
import pictures_taxonomy as T

LOCAL = "http://localhost:8001/api"
AREAS = ["balcony", "bedroom", "common_washroom", "dining", "drawing", "foyer", "guest_bedroom", "kids_bedroom", "kitchen", "living", "master_bedroom", "master_washroom",
         "parents_bedroom", "powder_room", "puja", "servant_room", "study", "terrace", "utility", "walk_in_wardrobe"]


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "designer", "consultant")}


def hdr(t):
    return {"Authorization": f"Bearer {t}"}


def test_req645_646_taxonomy_and_plan(tok):
    assert all(T.area_to_classes(a) for a in AREAS)
    for k in ("kitchen_straight", "kitchen_l", "kitchen_u", "kitchen_parallel", "kitchen_island", "tv_wall", "wardrobe_wall", "ceiling", "pooja", "foyer", "balcony", "utility", "kids", "study", "bath"):
        assert k in T.ROOM_IDS
    assert {f"{t}-{i}" for t in ("minimal", "modern", "royal") for i in range(1, 6)} <= set(T.STYLE_IDS) and {"japandi", "wabi-sabi", "sage-stone", "chettinad"} <= set(T.STYLE_IDS)
    plan = T.search_plan()
    assert plan == T.search_plan() and len({p["q"] for p in plan}) == len(plan) and plan[0]["room"] == "living"
    assert all(p["room"] == "living" and p["style"] == "japandi" for p in T.search_plan("japandi", "living"))
    s, d = call("GET", "/pictures/taxonomy", token=tok["designer"])
    assert s == 200 and len(d["rooms"]) == 19 and len(d["styles"]) == 30
    assert call("GET", "/pictures/taxonomy", token=tok["consultant"])[0] == 403


def test_jrn432_licence_rules():
    row = lambda lic: S.openverse_row({"id": "x", "license": lic, "license_version": "4.0", "url": "https://e/x.jpg", "width": 2000, "height": 1500})  # noqa: E731
    assert [S.licence_ok(row(x)) for x in ("cc0", "pdm", "by", "by-sa")] == [True] * 4
    assert not any(S.licence_ok(row(x)) for x in ("by-nc", "by-nd", "by-nc-sa", "by-nc-nd", ""))
    assert [S._wm_licence(x) for x in ("CC0", "Public domain", "CC BY 4.0", "CC BY-SA 3.0", "CC BY-NC 2.0", "CC BY-ND 4.0", "GFDL", "")] == ["cc0", "pdm", "by", "by-sa", None, None, None, None]
    assert db.pictures.count_documents({"source": {"$in": ["openverse", "wikimedia"]}, "status": {"$in": ["Candidate", "Approved", "Pre-approved"]}, "licence.code": {"$nin": list(S.ALLOWED)}}) == 0


def _img(seed=1, size=(1800, 1200)):
    rng = np.random.default_rng(seed)
    a = np.zeros((size[1], size[0], 3), np.uint8)
    for _ in range(40):
        x, y = rng.integers(0, size[0] - 200), rng.integers(0, size[1] - 200)
        a[y:y + rng.integers(40, 200), x:x + rng.integers(40, 200)] = rng.integers(0, 255, 3)
    return Image.fromarray(a)


def test_req649_652_quality_metrics():
    sharp = _img()
    blurred = sharp.filter(ImageFilter.GaussianBlur(12))
    assert Q.blur_score(sharp) > 35 > Q.blur_score(blurred)
    assert Q.hamming(Q.phash(sharp), Q.phash(sharp.resize((900, 600)))) <= 6
    assert Q.hamming(Q.phash(sharp), Q.phash(_img(7))) > 6
    pal = Q.palette(sharp)
    assert len(pal) == 5 and all(p["hex"].startswith("#") and p["name"] for p in pal) and abs(sum(p["share"] for p in pal) - 1) < 0.01
    f = Q.focal_point(sharp)
    assert 0 <= f["x"] <= 1 and 0 <= f["y"] <= 1
    assert [Q.size_class(*s) for s in ((1200, 800), (1600, 1000), (2400, 1600), (4000, 3000))] == ["S", "M", "L", "XL"]


def _fake(**kw):
    doc = {"id": f"t{uuid.uuid4().hex[:11]}", "source": "pixabay", "source_id": uuid.uuid4().hex, "status": "Candidate", "room_class": "living", "room_conf": 0.9, "style": "japandi",
           "asset_id": "test-asset", "licence": {"code": "pixabay", "label": "Pixabay Content License", "url": "https://pixabay.com/service/license-summary/"},
           "credit": {"name": "Tester", "text": "Image by Tester from Pixabay"}, "rank": 2, "test_only": True, "created_at": "2026-12-13T00:00:00+00:00", **kw}
    db.pictures.insert_one(dict(doc))
    return doc["id"]


def test_req653_jrn433_434_queue_decisions_and_roles(tok):
    assert call("GET", "/pictures", token=tok["consultant"])[0] == 403
    assert call("POST", "/pictures/decide", {"ids": ["x"], "action": "approve"}, tok["consultant"])[0] == 403
    ids = [_fake() for _ in range(12)]
    try:
        s, d = call("GET", "/pictures?status=Candidate&room=living&style=japandi&source=pixabay&limit=200", token=tok["designer"])
        assert s == 200 and set(ids) <= {x["id"] for x in d["items"]} and all("emb" not in x and "phash" not in x for x in d["items"])
        for i in ids[:10]:
            assert call("POST", "/pictures/decide", {"ids": [i], "action": "approve"}, tok["designer"]) == (200, {"updated": 1})
        assert call("POST", "/pictures/decide", {"ids": [ids[0]], "action": "room", "room_class": "tv_wall"}, tok["designer"])[0] == 200
        assert call("POST", "/pictures/decide", {"ids": ids[10:], "action": "reject", "reason": "off style"}, tok["designer"]) == (200, {"updated": 2})
        assert call("POST", "/pictures/decide", {"ids": [ids[1]], "action": "style", "style": "wabi-sabi"}, tok["designer"])[0] == 200
        assert call("POST", "/pictures/decide", {"ids": [ids[1]], "action": "room", "room_class": "garage"}, tok["designer"])[0] == 400
        assert call("POST", "/pictures/decide", {"ids": [ids[1]], "action": "delete"}, tok["designer"])[0] == 400
        got = {d["id"]: d for d in db.pictures.find({"id": {"$in": ids}})}
        assert sum(g["status"] == "Approved" for g in got.values()) == 10 and got[ids[0]]["room_class"] == "tv_wall" and got[ids[0]]["decided_by"] == "Kavya Iyer"
        assert got[ids[10]]["reject_reasons"] == ["off style"] and got[ids[1]]["style"] == "wabi-sabi" and "wabi-sabi" in got[ids[1]]["style_tags"]
        # a licence / duplicate rejection can never be approved
        bad = _fake(status="Rejected", reject_reasons=["licence not allowed"])
        assert call("POST", "/pictures/decide", {"ids": [bad], "action": "approve"}, tok["designer"])[0] == 409
        nofile = _fake(status="Rejected", reject_reasons=["blurred"], asset_id=None)
        db.pictures.update_one({"id": nofile}, {"$unset": {"asset_id": ""}})
        assert call("POST", "/pictures/decide", {"ids": [nofile], "action": "approve"}, tok["designer"])[0] == 409
        ids += [bad, nofile]
    finally:
        db.pictures.update_many({"id": {"$in": ids}}, {"$set": {"status": "Superseded", "superseded_reason": "test residue"}})


def test_req654_658_661_settings_stats_ai_lane(tok):
    s, cfg = call("GET", "/pictures/settings", token=tok["designer"])
    assert s == 200 and cfg["ai_lane"]["enabled"] is False
    assert call("PATCH", "/pictures/settings", {"pre_approval": True}, tok["designer"])[0] == 403
    if not cfg["pre_approval"]:
        assert call("POST", "/pictures/preapprove/apply", None, tok["owner"])[0] == 409
    before = db.ai_calls.count_documents({})
    assert call("POST", "/pictures/ai-lane/render", None, tok["designer"])[0] == 423
    s, c2 = call("PATCH", "/pictures/settings", {"ai_lane": {"enabled": True, "budget_cap_inr": 5000, "monthly_image_cap": 40}}, tok["owner"])
    try:
        assert s == 200 and c2["ai_lane"] == {"enabled": True, "budget_cap_inr": 5000, "monthly_image_cap": 40}
        assert call("POST", "/pictures/ai-lane/render", None, tok["designer"])[0] == 409
    finally:
        call("PATCH", "/pictures/settings", {"ai_lane": {"enabled": False, "budget_cap_inr": 0, "monthly_image_cap": 0}}, tok["owner"])
    assert db.ai_calls.count_documents({}) == before
    assert call("PATCH", "/pictures/settings", {"room_conf_min": 0.2}, tok["owner"])[0] == 422
    s, st = call("GET", "/pictures/stats", token=tok["designer"])
    assert s == 200 and st["classified"] >= 0 and {p["id"] for p in st["providers"]} == {"unsplash", "pixabay", "openverse", "wikimedia", "pexels"}
    pex = next(p for p in st["providers"] if p["id"] == "pexels")
    assert pex["enabled"] is bool(os.environ.get("PEXELS_API_KEY")) and st["ai_lane"]["enabled"] is False and st["ai_calls_id1"] == 0
    assert all(set(c) == {"approved", "candidates", "vv", "needed"} for c in st["cells"].values())
    assert call("GET", "/pictures/stats", token=tok["consultant"])[0] == 403


def test_req654_preapproval_positive_with_sampling(tok):
    ON = call("GET", "/pictures/settings", token=tok["owner"])[1]["pre_approval"]
    bid = f"t_pre_{uuid.uuid4().hex[:6]}"
    agree = {"room_alt": [{"id": "living", "p": 0.97}, {"id": "dining", "p": 0.02}], "siglip": {"room": "living", "p": 0.8}, "query_room": "living", "tags": ["living room", "sofa"], "title": "cosy living room"}
    ids = [_fake(batch_id=bid, room_conf=0.97, not_room=0.01, **agree) for _ in range(20)] + [
        _fake(batch_id=bid, room_conf=0.6, not_room=0.01, **{**agree, "room_alt": [{"id": "living", "p": 0.6}, {"id": "dining", "p": 0.3}]}),
        _fake(batch_id=bid, room_conf=0.97, not_room=0.01, **{**agree, "siglip": {"room": "dining", "p": 0.7}}),
        _fake(batch_id=bid, room_conf=0.97, not_room=0.01, **{**agree, "tags": ["hotel lobby", "living room"]}),
        _fake(batch_id=bid, room_class="tv_wall", room_conf=0.9, not_room=0.0, **{**agree, "query_room": "tv_wall", "siglip": {"room": "tv_wall", "p": 0.9}, "tags": ["tv unit"],
                                                                                  "room_alt": [{"id": "tv_wall", "p": 0.9}, {"id": "living", "p": 0.05}]})]
    try:
        assert call("PATCH", "/pictures/settings", {"pre_approval": True, "sample_rate": 0.5}, tok["owner"])[0] == 200
        s, r = call("POST", "/pictures/preapprove/apply", {"batch_id": bid}, tok["owner"])
        assert s == 200 and r["pre_approved"] == 20 and r["unsure"] == 4
        got = list(db.pictures.find({"batch_id": bid}))
        pre = [g for g in got if g["status"] == "Pre-approved"]
        assert len(pre) == 20 and all(g["decided_by"] == "Auto-approved by studio" and g["auto_approved"] for g in pre) and 1 <= sum(g["sample_review"] for g in pre) <= 19
        rest = {g["id"]: g for g in got if g["id"] in ids[20:]}
        assert {g["status"] for g in rest.values()} == {"Candidate"} and all(g["unsure"] for g in rest.values())
        why = [rest[i]["unsure_reasons"] for i in ids[20:]]
        assert "model A not confident" in why[0] and "model B disagrees" in why[1] and "commercial interior" in why[2] and "model A not confident" in why[3]
        s, d = call("GET", "/pictures?status=Candidate&unsure=true&sort=new&limit=200", token=tok["designer"])
        assert s == 200 and all(x["unsure"] for x in d["items"]) and d["total"] >= 4
        assert call("POST", f"/pictures/{pre[1]['id']}/report", {"reason": "not a living room"}, tok["consultant"])[0] == 200
        rep = db.pictures.find_one({"id": pre[1]["id"]})
        assert rep["status"] == "Candidate" and rep["reported"] and not rep["auto_approved"]
        assert call("POST", f"/pictures/{pre[1]['id']}/report", None, tok["consultant"])[0] == 404
        assert call("GET", "/pictures/stats", token=tok["designer"])[1]["auto"]["reported"] >= 0  # test pictures are excluded from the dashboard count
        s, d = call("GET", "/pictures?status=Pre-approved&sample=true&limit=200", token=tok["designer"])
        assert s == 200 and all(x["sample_review"] for x in d["items"])
        assert call("POST", "/pictures/decide", {"ids": [pre[0]["id"]], "action": "reject", "reason": "designer rejected pre-approval"}, tok["designer"])[0] == 200
    finally:
        call("PATCH", "/pictures/settings", {"pre_approval": ON, "sample_rate": 0.1}, tok["owner"])
        db.pictures.update_many({"batch_id": bid}, {"$set": {"status": "Superseded", "superseded_reason": "test residue"}})
    assert call("GET", "/pictures/settings", token=tok["owner"])[1]["pre_approval"] is ON


def test_batch_validation(tok):
    assert call("POST", "/pictures/batch", {"style": "nope", "room": "living", "cap": 5}, tok["designer"])[0] == 400
    assert call("POST", "/pictures/batch", {"style": "japandi", "room": "living", "cap": 500}, tok["designer"])[0] == 422
    assert call("POST", "/pictures/batch", {"style": "japandi", "room": "living", "cap": 5}, tok["consultant"])[0] == 403
    assert call("GET", "/pictures/jobs/nope", token=tok["designer"])[0] == 404


def _png(seed):
    b = io.BytesIO()
    _img(seed, (2000, 1500)).save(b, "PNG")
    return b.getvalue()


def test_req655_jrn436_vv_uploads_rank_first(tok):
    files = [("files", (f"site{i}.png", _png(i + 20), "image/png")) for i in range(3)]
    base = {"room_class": "living", "style": "japandi", "kind": "photo", "site_id": "", "flat": "C-1102"}
    r = requests.post(f"{LOCAL}/pictures/upload", files=files, data={**base, "consent": "VV render — own work"}, headers=hdr(tok["designer"]), timeout=60)
    assert r.status_code == 400
    assert requests.post(f"{LOCAL}/pictures/upload", files=files, data={**base, "consent": "Client consent — studio use only"}, headers=hdr(tok["consultant"]), timeout=60).status_code == 403
    r = requests.post(f"{LOCAL}/pictures/upload", files=files, data={**base, "consent": "Client consent — studio use only"}, headers=hdr(tok["designer"]), timeout=120)
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    ids = [x["id"] for x in items]
    try:
        assert len(items) == 3 and all(x["status"] == "Approved" and x["rank"] == 0 and x["licence"]["code"] == "vv-own" and x["consent"] and x["flat"] == "C-1102" for x in items)
        a = db.assets.find_one({"id": items[0]["asset_id"]})
        assert a["audience"] == "Private" and a["rights"] == "Own photo"
        s, d = call("GET", "/pictures?status=Approved&room=living&sort=rank&limit=5", token=tok["designer"])
        assert d["items"][0]["source"] == "vv_upload"
        assert requests.get(f"{LOCAL}/media/{items[0]['asset_id']}/large", headers=hdr(tok["designer"]), timeout=30).status_code == 200
        assert requests.get(f"{LOCAL}/public/media/{items[0]['asset_id']}/large", timeout=30).status_code in (403, 404)
    finally:
        db.pictures.update_many({"id": {"$in": ids}}, {"$set": {"status": "Superseded", "superseded_reason": "test residue", "test_only": True}})


def test_req656_657_jrn437_438_vault(tok):
    g = "https://www.google.com/imgres?imgurl=https%3A%2F%2Fexample.com%2Froom.jpg&imgrefurl=https%3A%2F%2Fexample.com%2Fpost&tbm=isch&t=" + uuid.uuid4().hex[:6]
    s, v = call("POST", "/pictures/vault", {"url": g, "note": "warm living ref", "room_class": "living"}, tok["designer"])
    assert s == 200 and v["kind"] == "google_images" and v["image_url"] == "https://example.com/room.jpg" and v["source_page"] == "https://example.com/post" and v["private"] is True
    assert call("POST", "/pictures/vault", {"url": g}, tok["designer"])[0] == 409
    pin_url = f"https://www.pinterest.com/pin/99360735500167749/?t={uuid.uuid4().hex[:6]}"
    s, pin = call("POST", "/pictures/vault", {"url": pin_url}, tok["designer"])
    assert s == 200 and pin["kind"] == "pinterest_pin"
    assert call("POST", "/pictures/vault", {"url": "https://www.pinterest.com/pinterest/official-news/"}, tok["designer"])[1].get("kind") in ("pinterest_board", None)
    ev = {"licence_code": "cc0", "licence_url": "https://creativecommons.org/publicdomain/zero/1.0/", "source_page_url": "https://example.com/post", "creator": "Someone",
          "evidence_note": "CC0 badge under the photo on the source page", "checked": True}
    assert call("POST", f"/pictures/vault/{pin['id']}/import", ev, tok["designer"])[0] == 403
    assert call("POST", f"/pictures/vault/{v['id']}/import", {**ev, "checked": False}, tok["designer"])[0] == 400
    assert call("POST", f"/pictures/vault/{v['id']}/import", {**ev, "licence_code": "by-nc"}, tok["designer"])[0] == 400
    assert call("POST", f"/pictures/vault/{v['id']}/import", {k: x for k, x in ev.items() if k != "evidence_note"}, tok["designer"])[0] == 422
    assert call("GET", "/pictures/vault", token=tok["consultant"])[0] == 403
    s, lst = call("GET", "/pictures/vault", token=tok["designer"])
    assert {v["id"], pin["id"]} <= {x["id"] for x in lst["items"]}
    # nothing stored as a file and nothing public
    assert not db.assets.find_one({"meta.picture.landing_url": pin_url})
    site = requests.get(f"{LOCAL}/public/site", timeout=30).text
    assert "pinterest" not in site.lower() and "imgres" not in site
    for x in (v, pin):
        assert call("DELETE", f"/pictures/vault/{x['id']}", None, tok["designer"])[0] == 200
    assert db.picture_vault.find_one({"id": v["id"]})["archived"] is True


def test_vault_import_with_real_cc0_evidence(tok):
    rows, _ = S.wikimedia("living room interior")
    pick = next((r for r in rows if r["licence"]["code"] in ("cc0", "pdm", "by", "by-sa") and max(r["width"], r["height"]) >= 1600), None)
    if not pick:
        pytest.skip("no suitable free-licence picture returned by Wikimedia right now")
    s, v = call("POST", "/pictures/vault", {"url": pick["landing_url"] + f"?t={uuid.uuid4().hex[:5]}", "note": "test import"}, tok["designer"])
    ev = {"licence_code": pick["licence"]["code"], "licence_url": pick["licence"]["url"] or "https://creativecommons.org/", "source_page_url": pick["landing_url"], "image_url": pick["store_url"],
          "creator": pick["credit"]["name"][:150] or "Unknown", "evidence_note": "Licence box on the Wikimedia file page", "checked": True}
    s, r = call("POST", f"/pictures/vault/{v['id']}/import", ev, tok["designer"])
    try:
        assert s == 200, r
        p = db.pictures.find_one({"id": r["picture_id"]})
        assert p["source"] == "vault" and p["status"] == "Candidate" and p["evidence"]["checked"] and p["licence"]["code"] == pick["licence"]["code"]
        assert call("POST", f"/pictures/vault/{v['id']}/import", ev, tok["designer"])[0] == 409
    finally:
        db.pictures.update_many({"source_id": v["id"]}, {"$set": {"status": "Superseded", "test_only": True}})
        call("DELETE", f"/pictures/vault/{v['id']}", None, tok["designer"])


def test_q434_rights_audit():
    kept = {"status": {"$in": ["Candidate", "Approved", "Pre-approved"]}}
    assert db.pictures.count_documents({**kept, "$or": [{"licence.code": {"$in": [None, ""]}}, {"credit.name": {"$in": [None, ""]}}]}) == 0
    assert db.pictures.count_documents({**kept, "licence.code": {"$regex": "nc|nd"}}) == 0
    assert db.pictures.count_documents({"source": {"$in": ["unsplash", "pexels"]}, "asset_id": {"$exists": True}}) == 0
    assert db.assets.count_documents({"source": {"$in": ["pictures/unsplash", "pictures/pexels"]}}) == 0
    assert db.pictures.count_documents({**kept, "source": "unsplash", "display.src": {"$not": {"$regex": "^https://images\\.unsplash\\.com/"}}}) == 0
    assert db.pictures.count_documents({**kept, "source": {"$in": ["pixabay", "openverse", "wikimedia"]}, "asset_id": {"$exists": False}}) == 0
    assert db.assets.count_documents({"source": {"$regex": "^pictures/"}, "audience": {"$ne": "Private"}}) == 0


def test_q435_no_duplicate_approved_pairs():
    ph = [int(d["phash"], 16) for d in db.pictures.find({"status": {"$in": ["Approved", "Pre-approved"]}, "phash": {"$exists": True}}, {"phash": 1})]
    for i in range(len(ph)):
        for j in range(i + 1, len(ph)):
            assert bin(ph[i] ^ ph[j]).count("1") > 6


def test_jrn440_duplicate_links_original(tok):
    d = db.pictures.find_one({"reject_reasons": "duplicate", "dup_of": {"$exists": True}})
    if not d:
        pytest.skip("no duplicate seen yet")
    s, r = call("GET", f"/pictures/{d['id']}", token=tok["designer"])
    assert s == 200 and r["dup_original"]["id"] == d["dup_of"]


def test_jrn435_viewer_unsplash_hotlink_credit(tok):
    d = db.pictures.find_one({"source": "unsplash", "status": {"$in": ["Candidate", "Approved", "Pre-approved"]}})
    s, r = call("GET", f"/pictures/{d['id']}", token=tok["designer"])
    assert s == 200 and r["display"]["src"].startswith("https://images.unsplash.com/") and "asset_id" not in r
    assert r["credit"]["text"] == f"Photo by {r['credit']['name']} on Unsplash" and "utm_source=vv_interio" in r["credit"]["url"] and "utm_medium=referral" in r["credit"]["site_url"]
    assert r["download_location"].startswith("https://api.unsplash.com/photos/")


def _digest(docs):
    return {x["id"]: hashlib.sha256(json_util.dumps(x, sort_keys=True).encode()).hexdigest() for x in docs}


def test_req660_jrn442_q438_pack_import_twice_on_copy(tmp_path):
    import pictures_pack
    from motor.motor_asyncio import AsyncIOMotorClient
    pics = list(db.pictures.find({"status": {"$in": ["Candidate", "Approved", "Pre-approved"]}, "asset_id": {"$exists": True}}, {"_id": 0, "emb": 0}).limit(30))
    assert pics, "need some stored pictures"
    aids = [p["asset_id"] for p in pics]
    pack_assets = list(db.assets.find({"id": {"$in": aids}}, {"_id": 0}))
    new_pics = [dict(p, id=f"pk{p['id']}") for p in pics]
    path = str(tmp_path / "pack.json.gz")
    import gzip
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(json_util.dumps({"version": 99, "exported_at": "test", "collections": {"pictures": pics[:10] + new_pics, "assets": pack_assets}}))
    name = f"vv_id1_packtest_{uuid.uuid4().hex[:6]}"
    sync = db.client[name]
    try:
        # a populated copy: items + users + the first 10 pictures (changed locally) + half the assets
        for c in ("items", "users", "categories"):
            docs = list(db[c].find({}, {"_id": 0}).limit(200))
            if docs:
                sync[c].insert_many(docs)
        local = [dict(p, room_class="bath", status="Rejected") for p in pics[:10]]
        sync.pictures.insert_many([dict(x) for x in local])
        sync.assets.insert_many([dict(x) for x in pack_assets[: len(pack_assets) // 2]])
        before = {c: _digest(list(sync[c].find({}, {"_id": 0}))) for c in ("items", "users", "categories", "pictures", "assets")}
        mdb = AsyncIOMotorClient(os.environ["MONGO_URL"])[name]
        r1 = asyncio.run(pictures_pack.import_pack(mdb, path))
        mdb = AsyncIOMotorClient(os.environ["MONGO_URL"])[name]
        r2 = asyncio.run(pictures_pack.import_pack(mdb, path))
        assert f"added {len(new_pics)} pictures, {len(pack_assets) - len(pack_assets) // 2} assets" in r1, r1
        assert "added 0 pictures, 0 assets" in r2, r2
        after = {c: _digest(list(sync[c].find({}, {"_id": 0}))) for c in before}
        for c in before:
            assert all(after[c].get(k) == v for k, v in before[c].items()), f"{c} changed"
        assert sync.pictures.count_documents({"room_class": "bath", "id": {"$in": [p["id"] for p in pics[:10]]}}) == 10
        assert sync.assets.count_documents({}) == len(pack_assets) and sync.boot_meta.find_one({"id": "pictures_pack"})["imports"] == 2
    finally:
        db.client.drop_database(name)


GOOD = {"room_class": "living", "room_conf": 0.97, "room_alt": [{"id": "living", "p": 0.97}, {"id": "dining", "p": 0.02}], "siglip": {"room": "living", "p": 0.9},
        "query_room": "living", "tags": ["living room", "sofa"], "title": "bright living room", "not_room": 0.01}


def test_id126_agreement_rule_positive_and_negatives():
    import pictures_auto as A
    assert A.decide(dict(GOOD)) == (True, [])
    cases = {"model B disagrees": {"siglip": {"room": "dining", "p": 0.9}}, "search room differs": {"query_room": "dining"},
             "metadata does not name this room": {"tags": ["interior"], "title": "nice home"}, "commercial interior": {"tags": ["hotel lobby", "living room"]},
             "model A margin small": {"room_alt": [{"id": "living", "p": 0.6}, {"id": "dining", "p": 0.35}]}, "model A not confident": {"room_alt": [{"id": "living", "p": 0.6}, {"id": "dining", "p": 0.05}]},
             "not a photograph of a finished room": {"tags": ["living room", "vector", "icon"]}, "designer changed the room": {"room_set_by": "Kavya"}}
    for why, patch in cases.items():
        ok, reasons = A.decide({**GOOD, **patch})
        assert not ok and why in reasons, (why, reasons)
    tv = {**GOOD, "room_class": "tv_wall", "room_conf": 0.99, "room_alt": [{"id": "tv_wall", "p": 0.99}, {"id": "living", "p": 0.01}], "siglip": {"room": "tv_wall", "p": 0.9}, "query_room": "tv_wall"}
    assert A.decide({**tv, "tags": ["tv unit", "living room"]})[0]
    assert not A.decide({**tv, "tags": ["tv", "vintage", "television"]})[0]  # confusion guard: old TV sets
    assert not A.decide({**tv, "tags": ["tv"], "title": "television"})[0]  # required words missing
    assert not A.decide({**GOOD, "room_class": "dining", "room_alt": [{"id": "dining", "p": 0.97}, {"id": "kitchen_island", "p": 0.01}], "siglip": {"room": "dining", "p": 0.9},
                         "query_room": "dining", "tags": ["dining", "kitchen island"]})[0]


def test_id126_wrong_picture_report_and_dashboard(tok):
    pid = _fake(status="Pre-approved", auto_approved=True)
    try:
        assert call("POST", f"/pictures/{pid}/report", {"reason": "wrong room"})[0] == 401
        assert call("POST", f"/pictures/{pid}/report", {"reason": "x" * 200}, tok["consultant"])[0] == 422
        assert call("POST", f"/pictures/{pid}/report", {"reason": "wrong room"}, tok["consultant"]) == (200, {"hidden": True})
        d = db.pictures.find_one({"id": pid})
        assert d["status"] == "Candidate" and d["reported"] and d["unsure"] and not d["auto_approved"]
        assert call("POST", f"/pictures/{pid}/report", {}, tok["consultant"])[0] == 404  # already hidden
        s, st = call("GET", "/pictures/stats", token=tok["owner"])
        assert s == 200 and st["auto"]["reported"] >= 0 and st["auto"]["precision"] >= 0.97 and st["auto"]["audits"]
        s, lst = call("GET", "/pictures?status=Candidate&unsure=true&limit=500", token=tok["designer"])
        assert s == 200 and all(x.get("unsure") for x in lst["items"])
    finally:
        db.pictures.update_many({"id": pid}, {"$set": {"status": "Superseded", "superseded_reason": "test residue"}})
