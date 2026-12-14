"""ID3 finish: Heart / Maybe / No per picture (ID3.09), TV follows the viewer picture (ID3.12), alt text + blur tone + reserved hotspots (ID3.18/19/21)."""
import sys

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login

LOCAL = "http://localhost:8001/api"
FAM = "c2e14e50a00b"


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


def _view(tok, theme="minimal"):
    s, d = call("GET", f"/families/{FAM}/indesign?theme={theme}", token=tok["consultant"])
    assert s == 200
    return d


def _op(tok, body):
    v = _view(tok)["version"]
    return call("PATCH", f"/families/{FAM}/selection", {**body, "version": v}, token=tok["consultant"])


def test_id3_09_react_picture_saved_and_cleared(tok):
    st = next(x for x in _view(tok)["styles"] if x["strip"])
    pid = st["strip"][0]["picture"]["id"]
    s, _ = _op(tok, {"op": "react_pic", "style_id": st["style_id"], "target_id": pid, "value": "love"})
    assert s == 200
    again = next(x for x in _view(tok)["styles"] if x["style_id"] == st["style_id"])
    assert again["pic_reactions"].get(pid) == "love"
    s, _ = _op(tok, {"op": "react_pic", "style_id": st["style_id"], "target_id": pid, "value": None})
    assert s == 200
    assert pid not in next(x for x in _view(tok)["styles"] if x["style_id"] == st["style_id"])["pic_reactions"]


def test_id3_09_react_picture_negative(tok):
    st = [x for x in _view(tok)["styles"] if x["strip"]]
    other = st[1]["strip"][0]["picture"]["id"]
    s, b = _op(tok, {"op": "react_pic", "style_id": st[0]["style_id"], "target_id": "no-such-pic", "value": "love"})
    assert s == 400
    s, _ = _op(tok, {"op": "react_pic", "style_id": st[0]["style_id"], "target_id": st[0]["strip"][0]["picture"]["id"], "value": "adore"})
    assert s == 400
    if other not in {x["picture"]["id"] for x in st[0]["strip"]}:
        assert _op(tok, {"op": "react_pic", "style_id": st[0]["style_id"], "target_id": other, "value": "love"})[0] == 400


def test_id3_21_19_18_picture_fields(tok):
    st = next(x for x in _view(tok)["styles"] if x["strip"])
    for x in st["strip"]:
        p = x["picture"]
        assert p["alt"] and len(p["alt"]) <= 126 and not p["alt"].lower().endswith(".jpg")
        assert p["hotspots"] == [] and (p["tone"] is None or p["tone"].startswith("#"))
    s, d = call("GET", "/public/designs/minimal-06")
    assert s == 200 and all(r["picture"]["alt"] for r in d["rooms"])


def test_id3_12_tv_follows_viewer_picture_no_reactions(tok):
    st = next(x for x in _view(tok)["styles"] if x["strip"])
    pics = [x["picture"] for x in st["strip"]]
    s, p = call("POST", f"/families/{FAM}/present", token=tok["consultant"])
    assert s == 200
    sid = p["id"]
    _op(tok, {"op": "react_pic", "style_id": st["style_id"], "target_id": pics[0]["id"], "value": "love"})
    try:
        call("PATCH", f"/present/{sid}", {"chapter": "indesign"}, token=tok["consultant"])
        code = call("POST", f"/present/{sid}/tv", token=tok["consultant"])[1]["code"]
        tvt = requests.post(f"{LOCAL}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
        for pic in pics[:3]:
            call("PATCH", f"/present/{sid}", {"viewer": {"picture_id": pic["id"], "caption": f"{st['label']} · {st['name']} · Room", "price": 5}}, token=tok["consultant"])
            v = requests.get(f"{LOCAL}/public/tv/state", params={"token": tvt}, timeout=30).json()["viewer"]
            assert v["caption"].startswith(st["label"]) and "price" not in v
            if pic["source"] == "unsplash":
                assert v["src"].startswith("https://images.unsplash.com/") and "Unsplash" in v["credit"]
            else:
                assert v["asset_id"] == pic["asset_id"]
                assert requests.get(f"{LOCAL}/public/tv/media/{v['asset_id']}/large", params={"token": tvt}, timeout=30).status_code == 200
        state = requests.get(f"{LOCAL}/public/tv/state", params={"token": tvt}, timeout=30).text
        assert "pic_reactions" not in state and '"reaction"' not in state
        call("PATCH", f"/present/{sid}", {"viewer": {"picture_id": "no-such-pic", "caption": "x"}}, token=tok["consultant"])
        assert "viewer" not in requests.get(f"{LOCAL}/public/tv/state", params={"token": tvt}, timeout=30).json()
    finally:
        _op(tok, {"op": "react_pic", "style_id": st["style_id"], "target_id": pics[0]["id"], "value": None})
        call("PATCH", f"/present/{sid}", {"viewer": {}}, token=tok["consultant"])
        call("POST", f"/present/{sid}/tv/end", token=tok["consultant"])
        call("POST", f"/present/{sid}/end", token=tok["consultant"])


def test_id3_22_views_hearts_report(tok):
    st = next(x for x in _view(tok)["styles"] if x["strip"])
    pid = st["strip"][0]["picture"]["id"]
    before = call("GET", "/designs/analytics?days=1", token=tok["owner"])[1]
    row0 = next((r for r in before["designs"] if r["design_id"] == st["style_id"]), {"views": 0, "picture_views": 0, "picture_hearts": 0})
    assert call("POST", "/designs/events", {"design_id": st["style_id"], "kind": "open"}, token=tok["consultant"])[0] == 200
    assert call("POST", "/designs/events", {"design_id": st["style_id"], "picture_id": pid, "kind": "picture"}, token=tok["consultant"])[0] == 200
    _op(tok, {"op": "react_pic", "style_id": st["style_id"], "target_id": pid, "value": "love"})
    try:
        s, after = call("GET", "/designs/analytics?days=1", token=tok["owner"])
        assert s == 200
        row = next(r for r in after["designs"] if r["design_id"] == st["style_id"])
        assert row["views"] == row0["views"] + 1 and row["picture_views"] == row0["picture_views"] + 1 and row["picture_hearts"] == row0["picture_hearts"] + 1
        assert any(x["picture_id"] == pid and x["hearts"] >= 1 for x in after["pictures"])
    finally:
        _op(tok, {"op": "react_pic", "style_id": st["style_id"], "target_id": pid, "value": None})


def test_id3_22_negative(tok):
    assert call("GET", "/designs/analytics", token=tok["consultant"])[0] == 403
    assert call("POST", "/designs/events", {"design_id": "minimal-1", "picture_id": "nope", "kind": "picture"}, token=tok["consultant"])[0] == 404
    assert call("POST", "/designs/events", {"design_id": "minimal-1", "kind": "zoom"}, token=tok["consultant"])[0] == 422
    assert requests.post(f"{LOCAL}/designs/events", json={"design_id": "minimal-1", "kind": "open"}, timeout=30).status_code == 401
    assert requests.post(f"{LOCAL}/public/designs/minimal-06/view", json={}, timeout=30).status_code == 200
    assert requests.post(f"{LOCAL}/public/designs/minimal-06/view", json={"picture_id": "nope"}, timeout=30).status_code == 404
    assert requests.post(f"{LOCAL}/public/designs/luxe-99/view", json={}, timeout=30).status_code == 404  # luxe-07 is Live since the ID3 Luxe refill


def test_id3_18_hotspots_reserved(tok):
    st = next(x for x in _view(tok)["styles"] if x["strip"])
    pid = st["strip"][0]["picture"]["id"]
    assert call("PUT", f"/designs/pictures/{pid}/hotspots", {"hotspots": [{"x": 1.4, "y": 0.2}]}, token=tok["designer"])[0] == 422
    assert call("PUT", f"/designs/pictures/{pid}/hotspots", {"hotspots": []}, token=tok["consultant"])[0] == 403
    assert call("PUT", "/designs/pictures/nope/hotspots", {"hotspots": []}, token=tok["designer"])[0] == 404
    s, r = call("PUT", f"/designs/pictures/{pid}/hotspots", {"hotspots": [{"x": 0.4, "y": 0.6, "label": "Sofa"}]}, token=tok["designer"])
    try:
        assert s == 200 and r["hotspots"][0]["x"] == 0.4
        p = next(x for x in _view(tok)["styles"] if x["style_id"] == st["style_id"])["strip"][0]["picture"]
        assert p["hotspots"][0]["label"] == "Sofa"
    finally:
        assert call("PUT", f"/designs/pictures/{pid}/hotspots", {"hotspots": []}, token=tok["designer"])[0] == 200


def test_id3_16_matrix_picture_thumbnails(tok):
    from p7_fixture import db
    site = db.sites.find_one({"name": {"$regex": "^Green Meadows"}}, {"_id": 0, "id": 1})
    s, m = call("GET", f"/societies/{site['id']}/matrix", token=tok["designer"])
    assert s == 200
    cells = [c for r in m["rows"] for g in r["categories"] for c in g["cells"]]
    with_pic = [c for c in cells if c.get("picture")]
    assert len(with_pic) >= 0.9 * len(cells)
    p = with_pic[0]["picture"]
    assert p["alt"] and (p.get("display") or p.get("asset_id")) and "emb" not in p and "palette" not in p
    assert all(c.get("label") for c in cells if c["readiness"] != "Missing")
    assert call("GET", "/societies/nope/matrix", token=tok["designer"])[0] == 404


def test_id3_14_public_flat_gallery_design_pictures():
    from p7_fixture import db
    gm = requests.get(f"{LOCAL}/public/societies/green-meadows", timeout=30).json()
    looks = [lk for t in gm["flat_types"] for lv in t["levels"] for lk in lv["looks"]]
    assert looks and sum(bool(lk.get("label")) for lk in looks) >= 0.9 * len(looks)
    lk = next(x for x in looks if x["label"])
    g = requests.get(f"{LOCAL}/public/looks/{lk['package_id']}/gallery", timeout=30).json()
    assert g["design_label"] == lk["label"] and g["design_slug"] and g["rooms"]
    ims = [i for r in g["rooms"] for i in r["images"]]
    assert all(i["credit"] and i["alt"] for i in ims)
    live_ids = {x for d in db.indesign_styles.find({"status": "Live"}, {"rooms": 1}) for v in (d.get("rooms") or {}).values() for x in v}
    for i in ims:
        assert i["picture_id"] in live_ids
        if i["src"].startswith("http"):
            assert i["src"].startswith("https://images.unsplash.com/")
        else:
            assert i["src"].startswith("/api/public/designs/picture/") and requests.get(f"http://localhost:8001{i['src']}", timeout=30).status_code == 200
    assert requests.get(f"{LOCAL}/public/designs/{g['design_slug']}", timeout=30).status_code == 200
    assert "/api/media/" not in json_text(g)


def json_text(x):
    import json
    return json.dumps(x)


def _look(style_id="minimal-6"):
    from p7_fixture import db
    gm = db.sites.find_one({"name": {"$regex": "^Green Meadows"}}, {"_id": 0, "id": 1})
    lays = db.layouts.distinct("id", {"site_id": gm["id"]})
    return db.packages.find_one({"style_id": style_id, "active_rev": {"$ne": None}, "layout_id": {"$in": lays}}, {"_id": 0, "id": 1})["id"]


def test_id3_13_film_from_real_pictures(tok):
    from p7_fixture import db
    pid = _look()
    s, m = call("GET", f"/looks/{pid}/film", token=tok["consultant"])
    assert s == 200
    real = [x for x in m["slides"] if (x.get("image") or {}).get("picture_id")]
    assert len(real) >= 2 and all(x.get("credit") for x in real)
    for x in real:
        p = db.pictures.find_one({"id": x["image"]["picture_id"]}, {"_id": 0, "source": 1, "asset_id": 1})
        assert p["source"] != "unsplash" and p["asset_id"] == x["image"]["asset_id"]
    for x in m["slides"]:
        if x.get("live"):
            assert x["live"]["src"].startswith("https://images.unsplash.com/")
        if x.get("image"):
            assert not db.pictures.find_one({"asset_id": x["image"]["asset_id"], "source": "unsplash"})
    pub = requests.get(f"{LOCAL}/public/looks/{pid}/film", timeout=30).json()
    stored = [x for x in pub["slides"] if (x.get("live") or {}).get("src", "").startswith("/api/")]
    assert stored and all(x["live"]["src"].startswith("/api/public/designs/picture/") and x.get("image") is None for x in stored)
    assert requests.get(f"http://localhost:8001{stored[0]['live']['src']}", timeout=30).status_code == 200
    assert not any((x.get("image") or {}).get("picture_id") for x in pub["slides"])
    st = call("GET", f"/looks/{pid}/film", token=tok["consultant"])[1]["mp4"]
    assert st["status"] in ("not rendered", "queued", "rendering", "ready", "failed")
    assert not db.look_films.find_one({"status": "ready", "renderer": {"$ne": 4}})  # older MP4s are marked outdated


def test_id3_13_film_negative(tok):
    assert call("GET", "/looks/nope/film", token=tok["consultant"])[0] == 404
    assert requests.get(f"{LOCAL}/public/looks/nope/film", timeout=30).status_code == 404


def test_poster_gap_design_posters_from_stored_copies(tok):
    from p7_fixture import db
    s, d = call("GET", "/posters/boards", token=tok["designer"])
    assert s == 200
    des = [b for b in d["boards"] if b["code"][:3] in ("MIN", "MOD", "LUX")]
    assert len(des) == 57
    for b in des:  # JRN-474: Ready from stored copies, or hidden ("Needs images") — never a stale poster
        assert (b["status"] == "Ready" and not b["missing"]) or (b["status"] == "Needs images" and b["latest"] is None), (b["code"], b["status"])
    assert sum(b["status"] == "Ready" for b in des) >= 56
    for b in [x for x in des if x["status"] == "Ready"]:
        r = b["latest"]
        assert r and not r.get("outdated")
        refs = [v.split(":")[1] for v in r["used"].values()]
        assert not db.pictures.find_one({"id": {"$in": refs}, "source": "unsplash"})
        assert set(refs) <= set(db.boards.find_one({"code": b["code"]}, {"poster_stored": 1})["poster_stored"])
    un = next(b["code"] for b in des if db.pictures.find_one({"id": {"$in": [x for v in db.indesign_styles.find_one({"code": b["code"]})["rooms"].values() for x in v]}, "source": "unsplash"}))
    html = requests.get(f"{LOCAL}/posters/boards/{un}/preview", headers={"Authorization": f"Bearer {tok['designer']}"}, timeout=60).text
    assert "images.unsplash.com" in html  # the live board view may still show Unsplash (hotlinked)


def test_poster_outdated_hidden_until_rerendered(tok):
    from p7_fixture import db
    code = "MIN-06"
    b = db.boards.find_one({"code": code}, {"_id": 0, "poster_stored": 1})
    page = call("GET", f"/designs/{code}", token=tok["designer"])[1]
    assert page["poster"]["render"]
    db.boards.update_one({"code": code}, {"$set": {"poster_stored": list(reversed(b["poster_stored"]))[:-3] + ["zz-none"]}})
    try:
        st = next(x for x in call("GET", "/posters/boards", token=tok["designer"])[1]["boards"] if x["code"] == code)
        assert st["status"] in ("Outdated", "Needs images") and st["latest"] is None
        assert call("GET", f"/designs/{code}", token=tok["designer"])[1]["poster"]["render"] is None
    finally:
        db.boards.update_one({"code": code}, {"$set": {"poster_stored": b["poster_stored"]}})
    st = next(x for x in call("GET", "/posters/boards", token=tok["designer"])[1]["boards"] if x["code"] == code)
    assert st["status"] == "Ready" and call("GET", f"/designs/{code}", token=tok["designer"])[1]["poster"]["render"]["id"] == page["poster"]["render"]["id"]
