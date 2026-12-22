"""REL3 iteration_161: the share book shows the VV logo; a meeting never asks the browser for a missing picture (no 404s)."""
import json
import pathlib
import re
import uuid

from aloop import run
from conftest import client_for
from dotenv import dotenv_values
from pymongo import MongoClient

_E = dotenv_values("/app/backend/.env")
db = MongoClient(_E["MONGO_URL"])[_E["DB_NAME"]]

FX = json.load(open("/app/memory/product/sel1/fixture.json"))["vv"]


def test_share_book_shows_the_vv_logo():
    src = pathlib.Path("/app/frontend/src/pages/SharePage.jsx").read_text()
    assert "BrandLogo" in src and 'testid="share-book-brand-logo"' in src and 'testid="share-page-brand-logo"' in src


def test_drop_gone_leaves_out_missing_pictures():
    import pre4
    real = db.assets.find_one({}, {"id": 1})["id"]
    ghost, logged = str(uuid.uuid4()), str(uuid.uuid4())
    db.assets.insert_one({"id": logged, "uitest": True})
    db.media_missing.insert_one({"asset_id": logged, "status": "missing", "uitest": True})
    try:
        d = {"groups": [{"cards": [{"asset_id": real}, {"asset_id": ghost}, {"asset_id": logged}, {"title": "no picture"}]}]}
        out = run(pre4.drop_gone(d))
        assert [c.get("asset_id") for c in out["groups"][0]["cards"]] == [real, None]
    finally:
        db.assets.delete_one({"id": logged, "uitest": True})
        db.media_missing.delete_one({"asset_id": logged, "uitest": True})


def test_fixture_meeting_pictures_all_load():
    o = client_for("owner@vvinterio.test")
    s = o.post(f"/families/{FX['customer']}/present", json={"unit_id": FX["unit"]}).json()["id"]
    w = o.get(f"/card1/{s}/woa").json()
    urls = set()
    for rid in [r["id"] for r in w.get("rooms", [])]:
        urls |= set(re.findall(r"/api/media/[0-9a-f-]{36}/card", o.get(f"/card1/{s}/woa", params={"room": rid}).text))
    assert urls
    bad = [u for u in sorted(urls) if o.get(u.removeprefix("/api")).status_code != 200]
    assert bad == [], bad


def test_home_jewels_whole_home_shows_all_and_every_jewel_has_a_room():
    import hj3
    o = client_for("owner@vvinterio.test")
    s = o.post(f"/families/{FX['customer']}/present", json={"unit_id": FX["unit"]}).json()["id"]
    whole = {c["key"] for c in o.get(f"/hj3/{s}/store", params={"room": "whole"}).json()["items"]}
    rows = [r for r in run(hj3.approved()) if not r.get("uitest")]
    assert len(whole) >= len(rows)  # unfiltered chapter = every approved jewel (local API also sees uitest ones)
    assert all(hj3.card(r)["rooms"] for r in rows)  # Pinterest pins carry no room tags → category rooms, so they show in a room view too
