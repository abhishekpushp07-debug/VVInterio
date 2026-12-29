"""HOME H4 backend checks. Fixture: home1/fixture.json (A = T-site test model, B = real OLIVE test model, C = no link). TEST-ONLY families.
H3 closure: REQ-3092 / JRN-2302 (delete + Undo a Home link leaves a confirmed version and its PDF byte-identical), REQ-3093 / JRN-2303 (OLIVE capture is the room hero)."""
import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402
from test_tscheck_home3 import probe  # noqa: E402

FX = json.load(open("/app/memory/product/home1/fixture.json"))
A, B = FX["a"], FX["b"]


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def frozen(o, fid):
    v = db.pre5_versions.find_one({"family_id": fid, "home.0": {"$exists": True}, "pdfs.0": {"$exists": True}}, {"_id": 0}, sort=[("n", -1)])
    assert v, "needs a confirmed version with Home designs and a PDF"
    rec = v["pdfs"][-1]
    pdf = o.get(f"/meet3/families/{fid}/versions/{v['id']}/pdf/{rec['rev']}")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    return v["id"], json.dumps(v, sort_keys=True, default=str), hashlib.sha256(pdf.content).hexdigest()


def test_delete_and_undo_home_link_keeps_version_and_pdf(o):  # REQ-3092 / JRN-2302
    mid = A["model"]
    before = db.models.find_one({"id": mid}, {"_id": 0, "home_link": 1})["home_link"]
    assert before and db.models.find_one({"id": mid}, {"_id": 0, "site_id": 1})["site_id"] == FX["project"]  # the uitest HOME1 project only
    vid, doc0, pdf0 = frozen(o, A["family"])
    d = o.delete(f"/vv/models/{mid}/home-link")
    try:
        assert d.status_code == 200, d.text
        assert o.get(f"/home1/meetings/{A['session']}").json()["home"] is None
        _, doc1, pdf1 = frozen(o, A["family"])
        assert (doc1, pdf1) == (doc0, pdf0)
    finally:
        u = o.post(f"/vv/changes/{d.json()['undo_id']}/undo")
    assert u.status_code == 200, u.text
    assert db.models.find_one({"id": mid}, {"_id": 0, "home_link": 1})["home_link"] == before
    _, doc2, pdf2 = frozen(o, A["family"])
    assert (doc2, pdf2) == (doc0, pdf0)


def test_olive_capture_is_the_room_hero(o):  # REQ-3093 / JRN-2303 (review PNG: home4/olive_room.png)
    v = db.pre5_versions.find_one({"family_id": B["family"], "home.source": "capture"}, {"_id": 0}, sort=[("n", -1)])
    assert v, "confirm the Model B family after an OLIVE capture"
    cap = [b for b in v["home"] if b.get("source") == "capture"][-1]
    assert len(cap["colours"]) >= 3 and len(cap["finishes"]) >= 3 and cap["link"].startswith("https://vv-interio-olive")
    book = probe(v["id"], "design3")
    room = next(p for p in book["pages"] if p.get("home_hero") == cap["picture_asset"])
    assert room["look"] == cap["title"] and [f.get("finish") for f in room["home"]["finishes"]] == [f.get("finish") for f in cap["finishes"]]
    a = db.assets.find_one({"id": cap["picture_asset"]}, {"_id": 0, "variants": 1, "source": 1})
    assert a["source"] == "home3" and a["variants"]["large"]["w"] >= 640
    assert os.path.exists("/app/memory/product/home4/olive_room.png")


def test_tv_follows_presenter_home_design(o):  # REQ-3094 / REQ-3070 (the browser check measures Q-3037 with a real paired TV)
    import httpx
    from conftest import BASE
    sid, ts = A["session"], FX["tsite"].split("#")[0]
    o.patch(f"/present/{sid}", json={"chapter": "home"})
    code = o.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    try:
        link = f"{ts}#kitchen/3/c1-2-3-4"
        assert o.put(f"/home4/{sid}/tv-state", json={"link": link, "space": "Kitchen", "title": "Coastal Haze"}).status_code == 200
        st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=30).json()
        hs = st["homesite"]
        assert hs["link"] == link and hs["origin"] == FX["tsite"].split("/api/")[0] and set(hs) == {"url", "origin", "connected", "link", "at", "zoom"}
        bad = o.put(f"/home4/{sid}/tv-state", json={"link": "https://evil.example.org/#kitchen", "space": "Kitchen", "title": "x"})
        assert bad.status_code == 400 and httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=30).json()["homesite"]["link"] == link
        assert httpx.put(f"{BASE}/home4/{sid}/tv-state", json={"link": link}, timeout=30).status_code == 401
        o.patch(f"/present/{sid}", json={"chapter": "review"})
        assert "homesite" not in httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=30).json()
    finally:
        o.post(f"/present/{sid}/tv/end")
        o.patch(f"/present/{sid}", json={"chapter": "welcome"})


def test_home_step_notes(o):  # REQ-3098: a "Home" NOTE2 step, filed per flat space (the presenter picks the site space's matched space)
    sid, master = A["session"], next(m["match"] for m in A["matches"] if m["id"] == "master")
    try:
        r = o.put(f"/note2/{sid}/step", json={"step": "homesite", "room": master, "points": ["Wardrobe handles in brass"]})
        assert r.status_code == 200, r.text
        d = o.get(f"/note2/{sid}").json()
        assert d["labels"]["homesite"] == "Home" and list(d["labels"])[:3] == ["home", "homesite", "indesign"]
        assert d["steps"][f"homesite|{master}"]["points"] == ["Wardrobe handles in brass"]
    finally:
        o.put(f"/note2/{sid}/step", json={"step": "homesite", "room": master, "points": []})
    assert f"homesite|{master}" not in o.get(f"/note2/{sid}").json()["steps"]


def test_copy_home_link_model_to_model_replace_and_undo(o):  # REQ-3099 / JRN-2309
    import time
    src, a_m, c_m = B["model"], A["model"], FX["c"]["model"]
    snap = lambda mid: db.models.find_one({"id": mid}, {"_id": 0, "home_link": 1, "spaces": 1})  # noqa: E731
    s0, a0, c0 = snap(src), snap(a_m), snap(c_m)
    assert s0["home_link"]["url"].startswith("https://vv-interio-olive") and a0["home_link"] and not c0.get("home_link")
    spec = {"source_kind": "model", "source_id": src, "pick": {"spaces": []}, "links": False, "plans": False, "home": True, "conflict": "replace",
            "targets": [{"kind": "model", "id": a_m}, {"kind": "model", "id": c_m}]}
    pv = o.post("/vv/copy/preview", json=spec).json()
    assert {r["id"]: r["home"] for r in pv["targets"]} == {a_m: "replace", c_m: "add"} and all(r["counts"]["home"] == 1 and r["counts"]["patterns"] == 0 for r in pv["targets"])
    assert {r["id"]: r["home"] for r in o.post("/vv/copy/preview", json={**spec, "conflict": "skip"}).json()["targets"]} == {a_m: "skip", c_m: "add"}
    bid = o.post("/vv/copy/apply", json=spec).json()["id"]
    for _ in range(60):
        b = o.get(f"/vv/copy/batches/{bid}").json()
        if b["status"] != "running":
            break
        time.sleep(0.5)
    try:
        assert b["status"] == "done" and b["totals"]["home"] == 2, b
        names = {s["id"]: s["name"].lower() for s in s0["spaces"]}
        for mid in (a_m, c_m):
            h, sp = snap(mid)["home_link"], {s["name"].lower(): s["id"] for s in snap(mid)["spaces"]}
            assert h["url"] == s0["home_link"]["url"] and h["check"] == s0["home_link"]["check"]
            want = {k: sp.get(names.get(v)) if v else None for k, v in (s0["home_link"].get("matches") or {}).items()}
            assert h["matches"] == want and any(want.values())
        assert snap(src) == s0  # source unchanged
    finally:
        u = o.post(f"/vv/copy/batches/{bid}/undo")
    assert u.status_code == 200 and snap(a_m) == a0 and snap(c_m) == {**c0, "home_link": None} and snap(src) == s0


def test_most_hearted_looks_counts_only_and_roles(o):  # REQ-3100 / JRN-2310
    url = f"/home4/models/{B['model']}/top-looks"
    d = o.get(url).json()
    assert d["looks"] and len(d["looks"]) <= 10 and all(set(x) == {"title", "hearts"} for x in d["looks"]) and d["test_only"] is True
    assert [x["hearts"] for x in d["looks"]] == sorted((x["hearts"] for x in d["looks"]), reverse=True) and d["total"] >= sum(x["hearts"] for x in d["looks"])
    fam = db.projects.find_one({"id": B["family"]}, {"_id": 0, "family.name": 1})["family"]["name"]
    assert fam not in json.dumps(d) and "family" not in json.dumps(d)
    assert client_for("designer@vvinterio.test").get(url).status_code == 200
    assert client_for("consultant@vvinterio.test").get(url).status_code == 403
    t = o.get(f"/home4/towers/{FX['tower']}/top-looks").json()
    assert t["total"] >= d["total"]


def test_frame_refused_site_staff_message_and_no_tv(o):  # REQ-3102 / JRN-2312 (TEST-ONLY DENY page)
    import httpx
    from conftest import BASE
    C, ext = FX["c"], FX["tsite"].split("/api/")[0]
    deny = f"{ext}/api/home1/tsite/deny"
    assert o.put(f"/vv/models/{C['model']}/home-link", json={"url": deny}).status_code == 200
    try:
        r = o.put(f"/vv/models/{C['model']}/home-link/check", json={"url": deny, "connected": False, "spaces": []}).json()
        assert r["link"]["check"]["framable"] is False
        h = o.get(f"/home1/meetings/{C['session']}").json()["home"]
        assert h and h["blocked"] is True
        o.patch(f"/present/{C['session']}", json={"chapter": "home"})
        code = o.post(f"/present/{C['session']}/tv").json()["code"]
        tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
        assert "homesite" not in httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=30).json()
        ok = o.put(f"/vv/models/{A['model']}/home-link/check", json={"url": FX["tsite"], "connected": True,
                                                                        "spaces": [{"id": m["id"], "name": m["name"]} for m in A["matches"]]}).json()
        assert ok["link"]["check"]["framable"] is True
    finally:
        o.post(f"/present/{C['session']}/tv/end")
        o.patch(f"/present/{C['session']}", json={"chapter": "welcome"})
        o.delete(f"/vv/models/{C['model']}/home-link")


def test_zoom_is_memory_only_and_reaches_the_tv(o):  # REQ-3113/3117 · JRN-2326: no record, file, heart or asset
    import base64
    import io

    import httpx
    from PIL import Image
    from conftest import BASE
    sid = A["session"]
    buf = io.BytesIO()
    Image.new("RGB", (640, 400), (45, 127, 122)).save(buf, "JPEG")
    pic = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    cols = ("home_designs", "assets", "card1_selections", "step_notes", "item_notes", "error_log")
    n0 = {k: db[k].count_documents({}) for k in cols}
    o.patch(f"/present/{sid}", json={"chapter": "home"})
    code = o.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    try:
        assert o.put(f"/home4/{sid}/zoom", json={"picture": "data:text/plain;base64,SGVsbG8="}).status_code == 400
        assert o.put(f"/home4/{sid}/zoom", json={"picture": pic}).status_code == 200
        st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=30).json()["homesite"]
        assert st["zoom"] and st["zoom"]["at"]
        z = httpx.get(f"{BASE}/public/tv/home-zoom", params={"token": tok}, timeout=30)
        assert z.status_code == 200 and z.content == buf.getvalue() and z.headers["content-type"] == "image/jpeg"
        assert o.delete(f"/home4/{sid}/zoom").status_code == 200
        assert httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=30).json()["homesite"]["zoom"] is None
        assert httpx.get(f"{BASE}/public/tv/home-zoom", params={"token": tok}, timeout=30).status_code == 404
        assert httpx.put(f"{BASE}/home4/{sid}/zoom", json={"picture": pic}, timeout=30).status_code == 401
        assert {k: db[k].count_documents({}) for k in cols} == n0
        assert not db.present_sessions.find_one({"id": sid}, {"_id": 0, "home_zoom": 1}).get("home_zoom")
    finally:
        o.delete(f"/home4/{sid}/zoom")
        o.post(f"/present/{sid}/tv/end")
        o.patch(f"/present/{sid}", json={"chapter": "welcome"})
    assert httpx.get(f"{BASE}/public/tv/home-zoom", params={"token": tok}, timeout=30).status_code in (404, 410)


def test_home_problems_get_refs_in_the_error_log(o):  # REQ-3107 (the browser check drives the three real failures)
    import httpx
    from conftest import BASE
    sid = A["session"]
    r = o.post(f"/home4/{sid}/problem", json={"kind": "frame_timeout", "url": FX["tsite"]})
    assert r.status_code == 200
    ref = r.json()["ref"]
    assert o.get("/errlog", params={"q": ref}).json()["total"] >= 1
    assert o.post(f"/home4/{sid}/problem", json={"kind": "anything"}).status_code == 422
    assert httpx.post(f"{BASE}/home4/{sid}/problem", json={"kind": "zoom_failed"}, timeout=30).status_code == 401


def test_features_saved_on_check_and_fonts_css_is_cors(o):  # Owner feedback #3: REQ-3125/3127
    import requests
    mid = A["model"]
    spaces = [{"id": m["id"], "name": m["name"]} for m in A["matches"]]
    r = o.put(f"/vv/models/{mid}/home-link/check", json={"url": FX["tsite"], "connected": True, "spaces": spaces, "features": ["theme", "open-space", "no-chrome", "evil"]}).json()
    assert r["link"]["check"]["features"] == ["no-chrome", "open-space", "theme"]
    r = o.put(f"/vv/models/{mid}/home-link/check", json={"url": FX["tsite"], "connected": True, "spaces": spaces}).json()
    assert r["link"]["check"]["features"] == []
    o.put(f"/vv/models/{mid}/home-link/check", json={"url": FX["tsite"], "connected": True, "spaces": spaces, "features": ["open-space", "theme", "no-chrome"]})
    f = requests.get(f"{FX['tsite'].split('/api/')[0]}/api/home4/fonts.css", headers={"Origin": "https://example.org"}, timeout=20)
    assert f.status_code == 200 and f.headers["access-control-allow-origin"] in ("*", "https://example.org") and "text/css" in f.headers["content-type"] and "Manrope" in f.text and "Cormorant" in f.text
    assert requests.get(f"{FX['tsite'].split('/api/')[0]}/api/home4/fonts.css", timeout=20).headers["access-control-allow-origin"] == "*"  # any site (the app's CORS layer echoes a sent Origin)
    t = requests.get(FX["tsite"].split("#")[0], timeout=20).text
    assert "features: [\"open-space\", \"theme\", \"no-chrome\"]" in t and "?features=0" in t
