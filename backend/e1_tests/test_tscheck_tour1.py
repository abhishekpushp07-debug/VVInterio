# TOUR1: Marine hosted walkthrough + Atelier film in the Films & walkthroughs library (linked to no flat), Hosted tour link setting.
import asyncio
import os

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for

MARINE = "https://vv-interio-marine.quick-hare-6379.chatgpt.site/"
VIEWS = [("360° tour", "?view=pano"), ("Guided walk", "?view=walk&auto=1"), ("Free walk", "?view=walk"), ("Measured plan", "?view=plan"),
         ("Furniture planner", "?view=plan&edit=1"), ("3D cutaway", "?view=model"), ("Room gallery", "?view=gallery"), ("Walkthrough film", "?view=video"), ("Downloads", "download.html")]
LAY, UNIT = "tscheck-tour1-type", "tscheck-tour1-flat"


@pytest.fixture(scope="module")
def mdb():
    load_dotenv("/app/backend/.env")
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    site = d.units.find_one({"test_only": True, "site_id": {"$ne": None}}, {"site_id": 1})["site_id"]
    d.layouts.replace_one({"id": LAY}, {"id": LAY, "name": "tscheck-tour1 2 BHK", "code": "TS1", "site_id": site, "test_only": True}, upsert=True)
    d.units.replace_one({"id": UNIT}, {"id": UNIT, "label": "tscheck-T1", "layout_id": LAY, "site_id": site, "test_only": True}, upsert=True)
    yield d
    d.tour_links.delete_many({"target_id": LAY, "tour_id": "tour1-marine"})  # the test's own link (never an Owner link)
    d.layouts.update_one({"id": LAY}, {"$set": {"archived": True, "archived_reason": "tscheck"}})
    d.units.update_one({"id": UNIT}, {"$set": {"archived": True, "archived_reason": "tscheck", "layout_id": None}})


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


def lib_item(owner, tid):
    return next(x for x in owner.get("/fm1/library").json()["items"] if x["id"] == tid)


def resolved(unit_id):
    """The meeting's own resolver (fm1.tours_for_unit), on a motor client made for this event loop."""
    import sys
    sys.path.insert(0, "/app/backend")
    import fm1
    from motor.motor_asyncio import AsyncIOMotorClient

    async def go():
        keep, fm1.db = fm1.db, AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        try:
            return [t["tour"]["id"] for t in await fm1.tours_for_unit(unit_id)]
        finally:
            fm1.db = keep
    return asyncio.run(go())


def test_marine_entry_nine_views_plays_for_none(mdb, owner):
    m = lib_item(owner, "tour1-marine")
    assert m["title"] == "Marine · 2 BHK · A home in soft tones" and m["provider"] == "chatgpt.site" and m["type"] == "Walkthrough"
    assert m["embed"]["ok"] and m["embed"]["message"] == "Plays inside VV" and m["plays_for"] == 0 and m["url"] == MARINE
    assert [(r["name"], r["src"]) for r in m["rooms"]] == [(n, MARINE + q) for n, q in VIEWS]
    assert m.get("cover_asset") and owner.get(f"/media/{m['cover_asset']}/thumb").status_code == 200
    assert mdb.tour_links.count_documents({"tour_id": "tour1-marine", "target_id": {"$ne": LAY}}) == 0
    assert m["files"] == [] and mdb.tours.find_one({"id": "tour1-marine"})["no_copies"] is True  # the tour's guides stay on its own site
    assert mdb.site_content.find_one({"id": "settings"}).get("experience_media_base", "") == ""  # never the in-app viewer's mediaBase
    pearl = mdb.tours.find_one({"id": "ffe76585146a"})
    assert pearl and not pearl["archived"] and mdb.tour_links.count_documents({"tour_id": "ffe76585146a"}) > 0


def test_link_to_tscheck_type_then_unlink(mdb, owner):
    assert "tour1-marine" not in resolved(UNIT)
    r = owner.post(f"/fm1/panel/flat_type/{LAY}/toggle", json={"media": "tour", "id": "tour1-marine", "level": "general", "on": True})
    assert r.status_code == 200
    assert "tour1-marine" in resolved(UNIT)
    assert owner.post(f"/fm1/panel/flat_type/{LAY}/toggle", json={"media": "tour", "id": "tour1-marine", "level": "general", "on": False}).status_code == 200
    assert "tour1-marine" not in resolved(UNIT) and mdb.tour_links.count_documents({"tour_id": "tour1-marine"}) == 0
    assert lib_item(owner, "tour1-marine")["plays_for"] == 0


def test_library_rights():
    assert httpx.get(f"{BASE}/fm1/library", timeout=30).status_code == 401


ATELIER = "https://customer-assets-lxgj4vgw.emergentagent.net/job_vv-interiors--7a7aqah4/artifacts/764dbcf0781194f4_Atelier_Mobile.mp4"


def test_atelier_film_entry(mdb, owner):
    a = lib_item(owner, "tour1-atelier")
    assert a["title"] == "Atelier · Three Moods · 3 BHK film" and a["type"] == "Video" and a["url"] == ATELIER and a["src"] == ATELIER
    assert a["plays_for"] == 0 and a["rooms"] == [] and a["files"] == [] and a["embed"]["ok"]
    assert a.get("cover_asset") and owner.get(f"/media/{a['cover_asset']}/card").status_code == 200
    assert mdb.tour_links.count_documents({"tour_id": "tour1-atelier"}) == 0 and mdb.film_links.count_documents({"film_id": "tour1-atelier"}) == 0
    r = httpx.get(ATELIER, headers={"Range": "bytes=1000000-1000099", "Origin": "https://example.com"}, timeout=30)
    assert r.status_code == 206 and r.headers.get("access-control-allow-origin") == "*"  # seek works from the VV <video>
    c = owner.post("/fm1/tours/tour1-atelier/check").json()  # a light Range check, never the whole film
    assert c["health"]["ok"] and c["health"]["status"] in (200, 206) and c["files"] == []
    assert not mdb.assets.find_one({"source": "fm1", "mime": "video/mp4"})  # the film itself is never copied into storage


PREVIEW_HOST = "vv-interiors--7a7aqah4.preview.emergentagent.com"


def site_exp(host=PREVIEW_HOST):
    return httpx.get(f"{BASE}/public/site", params={"lang": "en"}, headers={"x-forwarded-host": host}, timeout=30).json()["experience"]


def test_hosted_tour_link_setting(mdb, owner):
    keep = {k: mdb.site_content.find_one({"id": "settings"}).get(k) for k in ("experience_mode", "experience_tour_url", "experience_media_base")}
    try:
        assert owner.patch("/site/settings", json={"experience_tour_url": MARINE, "experience_mode": "marine"}).json()["experience_tour_url"] == MARINE
        e = site_exp()
        assert e["mode"] == "marine" and e["media_base"] == "" and e["tour_url"] == MARINE
        for bad in ("http://example.com", "https://user:pw@example.com", "https://user@example.com/x", "javascript:alert(1)", "example.com"):
            r = owner.patch("/site/settings", json={"experience_tour_url": bad})
            assert r.status_code == 400 and r.json()["error"]["message"] == "Use a full https link", bad
        assert mdb.site_content.find_one({"id": "settings"})["experience_tour_url"] == MARINE  # saved value unchanged
        assert client_for("designer@vvinterio.test").patch("/site/settings", json={"experience_tour_url": ""}).status_code == 403
        assert httpx.patch(f"{BASE}/site/settings", json={"experience_tour_url": ""}, timeout=30).status_code == 401
        assert owner.patch("/site/settings", json={"experience_tour_url": ""}).json()["experience_tour_url"] == ""
        assert site_exp()["tour_url"] == ""  # empty → the existing pending state
        owner.patch("/site/settings", json={"experience_tour_url": MARINE, "experience_mode": "off"})
        assert site_exp() == {"mode": "off", "media_base": "", "tour_url": "", "scope": "preview"}  # Off → /experience/* is the public 404
        owner.patch("/site/settings", json={"experience_mode": "marine"})
        live = site_exp("b2bpe.com")
        assert live["mode"] == "off" and live["tour_url"] == ""  # any non-preview host (production) stays Off with no link
        assert "experience_tour_url" in json_paths()
    finally:
        mdb.site_content.update_one({"id": "settings"}, {"$set": {k: v for k, v in keep.items() if v is not None}})


def json_paths():
    s = httpx.get(f"{BASE}/openapi.json", timeout=60).json()
    return str(s["components"]["schemas"].get("public_site__SettingsIn", {}))
