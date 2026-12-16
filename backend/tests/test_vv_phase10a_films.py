import json
import random
import time

import sys
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
from smoke_api import call, login
from p7_fixture import db


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


def test_x1001_every_active_look_has_a_film_manifest(tok):
    random.seed(10)
    pkgs = random.sample(list(db.packages.find({"active_rev": {"$ne": None}}, {"_id": 0, "id": 1})), 25)
    for p in pkgs:
        s, m = call("GET", f"/looks/{p['id']}/film", token=tok["consultant"])
        assert s == 200 and 20 <= m["total_s"] <= 45, (p, m.get("total_s"))
        kinds = [x["kind"] for x in m["slides"]]
        assert kinds[0] == "title" and kinds[-2:] == ["palette", "end"] and "room" in kinds
        assert m["slides"][0]["sub"].startswith(m["level"]) and m["flat_type"] in m["slides"][0]["sub"]
        assert all(x.get("caption") for x in m["slides"] if x["kind"] == "room")
        assert m["palette"] and m["slides"][-2]["colors"] == m["palette"]
    assert call("GET", "/looks/nope/film", token=tok["consultant"])[0] == 404


def test_x1001_room_captions_have_sizes_and_never_upscale(tok):
    p = db.packages.find_one({"style_id": "modern-2", "layout_key": "L01"})
    m = call("GET", f"/looks/{p['id']}/film", token=tok["consultant"])[1]
    rooms = [x for x in m["slides"] if x["kind"] == "room"]
    assert any("'" in x["caption"] and "×" in x["caption"] for x in rooms)
    for x in m["slides"]:
        if x.get("image"):
            a = db.assets.find_one({"id": x["image"]["asset_id"]}, {"variants.large": 1})
            assert x["image"]["w"] == a["variants"]["large"]["w"]


def test_x1004_no_prices_in_films(tok):
    p = db.packages.find_one({"style_id": "royal-3", "active_rev": {"$ne": None}})
    m = call("GET", f"/looks/{p['id']}/film", token=tok["owner"])[1]
    txt = json.dumps({k: v for k, v in m.items() if k != "mp4"}).lower()
    assert "₹" not in txt and "price" not in txt and "gst" not in txt and "band" not in txt


def _ready(pid, tok):
    j = call("POST", f"/looks/{pid}/film/render", {}, token=tok)[1]
    for _ in range(90):
        if j["status"] in ("ready", "failed"):
            break
        time.sleep(2)
        j = call("GET", f"/looks/{pid}/film", token=tok)[1]["mp4"]
    return j


def test_x1005_mp4_rendered_once_cached_and_x1006_outdated_on_new_revision(tok):
    import requests
    p = db.packages.find_one({"style_id": "modern-2", "layout_key": "L01"})
    j = _ready(p["id"], tok["consultant"])
    assert j["status"] == "ready" and j["bytes"] <= 15 * 1048576
    j2 = call("POST", f"/looks/{p['id']}/film/render", {}, token=tok["consultant"])[1]
    assert j2["status"] == "ready" and j2["sha256"] == j["sha256"] and j2.get("finished_at") == j.get("finished_at")
    base = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
    h = {"Authorization": f"Bearer {tok['consultant']}"}
    r1 = requests.get(f"{base}/api/looks/{p['id']}/film/mp4", headers=h, timeout=60)
    assert r1.status_code == 200 and r1.headers["content-type"] == "video/mp4" and r1.content[4:8] == b"ftyp"
    import hashlib
    assert hashlib.sha256(r1.content).hexdigest() == j["sha256"]
    # new revision → old marked outdated, new render differs
    s, _ = call("POST", f"/packages/{p['id']}/revisions", {}, token=tok["owner"])
    assert s == 200
    d = db.package_revs.find_one({"package_id": p["id"], "status": "draft"}, {"_id": 0, "id": 1, "rev": 1})
    room = db.package_revs.find_one({"id": d["id"]})["rooms"][0]
    s, x = call("PATCH", f"/package-revs/{d['id']}/rooms/{room['room_id']}", {"rationale": f"TEST 10A film revision {time.time():.0f}"}, token=tok["owner"])
    assert s == 200, x
    s, a = call("POST", f"/package-revs/{d['id']}/activate", {}, token=tok["owner"])
    assert s == 200, a
    m = call("GET", f"/looks/{p['id']}/film", token=tok["consultant"])[1]
    assert m["rev"] == d["rev"] and m["mp4"]["status"] == "not rendered"
    assert db.look_films.find_one({"id": j["id"]})["status"] == "outdated"
    # QA1 (stale after the film-continuity change): while the new revision renders, the previous film is served, marked not current
    r2 = requests.get(f"{base}/api/looks/{p['id']}/film/mp4", headers=h, timeout=60)
    assert r2.status_code == 409 or (r2.status_code == 200 and r2.headers.get("X-Film-Current") == "0")
    j3 = _ready(p["id"], tok["consultant"])
    assert j3["status"] == "ready" and j3["sha256"] != j["sha256"] and j3["rev"] == d["rev"]


def test_x1007_studio_film_attach_detach(tok):
    p = db.packages.find_one({"style_id": "minimal-2", "active_rev": {"$ne": None}})
    db.films.update_one({"id": "test10a-film"}, {"$set": {"id": "test10a-film", "video_id": "aqz-KE-bpKQ", "title": "TEST 10A studio film", "author": "VV Interio", "tags": {"category": "test10a"},
                                                         "featured": False, "welcome": False, "archived": False, "plays": 0, "source": "link", "test_only": True}}, upsert=True)
    f = {"id": "test10a-film", "video_id": "aqz-KE-bpKQ"}
    assert call("PATCH", f"/looks/{p['id']}/studio-film", {"film_id": f["id"]}, token=tok["consultant"])[0] == 403
    assert call("PATCH", f"/looks/{p['id']}/studio-film", {"film_id": "nope"}, token=tok["designer"])[0] == 404
    s, r = call("PATCH", f"/looks/{p['id']}/studio-film", {"film_id": f["id"]}, token=tok["designer"])
    assert s == 200 and r["video_id"] == f["video_id"]
    assert call("GET", f"/looks/{p['id']}/film", token=tok["consultant"])[1]["studio_film"]["id"] == f["id"]
    s, r = call("PATCH", f"/looks/{p['id']}/studio-film", {"film_id": None}, token=tok["owner"])
    assert s == 200 and call("GET", f"/looks/{p['id']}/film", token=tok["consultant"])[1]["studio_film"] is None


def test_x1003_tv_mirrors_film_play_pause_seek_quickly(tok):
    import requests
    f = db.projects.find_one({"flats.0": {"$exists": True}, "family.name": {"$not": {"$regex": "^TEST"}}}, {"_id": 0, "id": 1})
    pre = db.present_sessions.find_one({"family_id": f["id"], "ended_at": None}, {"_id": 0, "id": 1, "chapter": 1})
    p = call("POST", f"/families/{f['id']}/present", token=tok["consultant"])[1]
    sid = p["id"]
    try:
        t = call("POST", "/public/tv/claim", {"code": call("POST", f"/present/{sid}/tv", token=tok["consultant"])[1]["code"]})[1]["token"]
        assert call("PATCH", f"/present/{sid}", {"chapter": "indesign"}, token=tok["consultant"])[0] == 200
        pkg = db.packages.find_one({"style_id": "modern-2", "layout_key": "L01"})["id"]
        lat = []
        for body in ({"package_id": pkg, "playing": True, "pos": 2.0}, {"package_id": pkg, "playing": False, "pos": 7.5}, {"package_id": pkg, "playing": True, "pos": 15.0}):
            t0 = time.time()
            assert call("POST", f"/present/{sid}/film", body, token=tok["consultant"])[0] == 200
            st = call("GET", f"/public/tv/state?token={t}")[1]
            lat.append(time.time() - t0)
            fl = st["indesign"]["film"]
            assert fl["playing"] == body["playing"] and abs(fl["pos"] - body["pos"]) < 1.0 and fl["manifest"]["package_id"] == pkg
            assert "studio_film" not in fl["manifest"] and "price" not in json.dumps(fl).lower()
        assert max(lat) < 1.5, lat
        aid = fl["manifest"]["slides"][1]["image"]["asset_id"]
        base = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
        assert requests.get(f"{base}/api/public/tv/media/{aid}/large", params={"token": t}, timeout=30).status_code == 200
        other = db.assets.find_one({"source": "upload"}, {"id": 1})["id"]
        assert requests.get(f"{base}/api/public/tv/media/{other}/large", params={"token": t}, timeout=30).status_code == 404
        assert call("POST", f"/present/{sid}/film", {"package_id": None}, token=tok["consultant"])[0] == 200
        assert call("GET", f"/public/tv/state?token={t}")[1]["indesign"]["film"] is None
        assert call("POST", f"/present/{sid}/film", {"package_id": "nope", "playing": True}, token=tok["consultant"])[0] == 404
    finally:
        if pre:  # live meeting reused — restore its chapter instead of ending it
            call("PATCH", f"/present/{sid}", {"chapter": pre.get("chapter") or "indesign"}, token=tok["consultant"])
        else:
            call("POST", f"/present/{sid}/end", token=tok["consultant"])
