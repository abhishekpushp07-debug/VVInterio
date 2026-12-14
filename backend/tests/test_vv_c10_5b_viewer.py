"""Cycle 10.5b · 'Every image opens something': public inspiration pages, look gallery, sitemap / SEO, Present → TV viewer mirror (sanitised)."""
import sys

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db

LOCAL = "http://localhost:8001/api"


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}


def public_ok(images):
    """The public image route itself enforces Public eligibility — every image must be served there."""
    # ID3.14: design pictures from Unsplash are hotlinked (absolute URL, never stored); everything else must pass the public route
    return all(i["src"].startswith("https://images.unsplash.com/") if i["src"].startswith("http") else requests.get(f"http://localhost:8001{i['src']}", timeout=30).status_code == 200 for i in images[:6])


def test_jrn410_inspiration_board_public_only():
    site = requests.get(f"{LOCAL}/public/site", timeout=30).json()
    card = site["inspiration"][0]
    assert card["slug"]
    d = requests.get(f"{LOCAL}/public/inspiration/{card['slug']}", timeout=30).json()
    assert d["code"] == card["code"] and d["palette"] and d["materials"] and d["rooms"] and d["images"]
    assert public_ok(d["images"]) and all(i["large"].startswith("/api/public/img/") for i in d["images"])
    assert d["seo"]["title"].endswith("| VV Interio") and d["seo"]["image"]
    assert requests.get(f"{LOCAL}/public/inspiration/{card['code'].lower()}", timeout=30).json()["slug"] == card["slug"]
    assert requests.get(f"{LOCAL}/public/inspiration/no-such-board", timeout=30).status_code == 404
    seo = requests.get(f"{LOCAL}/public/seo", params={"path": f"/inspiration/{card['slug']}"}, timeout=30).json()
    assert seo["title"] == d["seo"]["title"]
    assert f"/inspiration/{card['slug']}" in requests.get(f"{LOCAL}/public/sitemap.xml", timeout=30).text


def test_jrn411_public_look_gallery_room_by_room():
    gm = requests.get(f"{LOCAL}/public/societies/green-meadows", timeout=30).json()
    import json
    import re
    pid = re.search(r'"package_id": "([a-z0-9]+)"', json.dumps(gm)).group(1)
    g = requests.get(f"{LOCAL}/public/looks/{pid}/gallery", timeout=30).json()
    assert g["rooms"] and all(r["room"] and r["images"] for r in g["rooms"])
    assert public_ok([i for r in g["rooms"] for i in r["images"]])
    hidden = db.packages.find_one({"layout_id": {"$in": db.layouts.distinct("id", {"site_id": db.sites.find_one({"name": "Aranya Heights"})["id"]})}, "active_rev": {"$ne": None}})
    if hidden and not db.sites.find_one({"name": "Aranya Heights"}).get("show_on_website"):
        assert requests.get(f"{LOCAL}/public/looks/{hidden['id']}/gallery", timeout=30).status_code == 404
    assert requests.get(f"{LOCAL}/public/looks/nope/gallery", timeout=30).status_code == 404


def test_jrn414_present_viewer_mirror_sanitised(tok):
    fam = db.projects.find_one({"kind": "family", "demo": True, "status": "Confirmed", "archived": {"$ne": True}})
    s, p = call("POST", f"/families/{fam['id']}/present", token=tok["consultant"])
    assert s == 200
    sid = p["id"]
    aid = db.assets.find_one({"variants.large": {"$exists": True}})["id"]
    s, _ = call("PATCH", f"/present/{sid}", {"viewer": {"asset_id": aid, "caption": "Living room · Scandinavian", "label": "AI concept — VV Interio", "price": 99, "phone": "9800000001"}}, token=tok["consultant"])
    assert s == 200
    v = db.present_sessions.find_one({"id": sid})["viewer"]
    assert v == {"asset_id": aid, "caption": "Living room · Scandinavian", "label": "AI concept — VV Interio"}
    call("PATCH", f"/present/{sid}", {"viewer": {"asset_id": aid, "caption": "x", "label": "Sold for ₹5L"}}, token=tok["consultant"])
    assert db.present_sessions.find_one({"id": sid})["viewer"]["label"] is None
    call("PATCH", f"/present/{sid}", {"viewer": {"asset_id": aid, "caption": "Living room · Scandinavian", "label": "AI concept — VV Interio"}}, token=tok["consultant"])
    code = call("POST", f"/present/{sid}/tv", token=tok["consultant"])[1]["code"]
    tvt = requests.post(f"{LOCAL}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    st = requests.get(f"{LOCAL}/public/tv/state", params={"token": tvt}, timeout=30).json()
    assert st["viewer"] == {"asset_id": aid, "caption": "Living room · Scandinavian", "label": "AI concept — VV Interio"}
    assert "price" not in str(st["viewer"]) and requests.get(f"{LOCAL}/public/tv/media/{aid}/large", params={"token": tvt}, timeout=30).status_code == 200
    call("PATCH", f"/present/{sid}", {"viewer": {}}, token=tok["consultant"])
    assert db.present_sessions.find_one({"id": sid})["viewer"] is None
    assert "viewer" not in requests.get(f"{LOCAL}/public/tv/state", params={"token": tvt}, timeout=30).json()
    call("POST", f"/present/{sid}/tv/end", token=tok["consultant"])
    call("POST", f"/present/{sid}/end", token=tok["consultant"])
