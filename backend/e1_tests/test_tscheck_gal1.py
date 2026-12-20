"""GAL1 — our own gallery + inline plans (REQ-2112..2129) against the local fake sites (gal1_fake_site.py, no external calls). No paid AI."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
import gal1_fake_site as fake  # noqa: E402

NAME = "tscheck GAL1"
FAIL = "Couldn't read photos from this link — add photos manually"


@pytest.fixture(scope="module")
def site():
    srv = base = None
    for port in range(8770, 8800):  # the link reader only reaches loopback on 8765–8799
        try:
            srv, base = fake.serve(port)
            break
        except OSError:
            continue
    yield base
    srv.shutdown()


@pytest.fixture(scope="module")
def fx(site):
    from uitest_gal1_fixture import drop, make
    out = make(NAME, base=site, pre="64")
    yield out
    drop(NAME)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fd():
    return client_for("frontdesk@vvinterio.test")


def mapped(g):
    return {r["room"]: r["space"] for r in g["rooms"]}


def meeting(c, fx, t):
    m = c.post(f"/vv/customers/{fx[t]['customer']}/present", json={})
    assert m.status_code == 200, m.text
    sid = m.json()["id"]
    assert c.patch(f"/present/{sid}", json={"chapter": "flat"}).status_code == 200
    return sid


def test_import_maps_rooms_and_plans(fx, o):  # REQ-2112/2113, Q-1922, JRN-1592
    for t, key in (("Olive", fake.KEY_OLIVE), ("Marine", fake.KEY_MARINE)):
        g = o.get(f"/vv/models/{fx[t]['model']}/gallery").json()
        assert len(g["items"]) == len(key) and mapped(g) == key
        assert sorted(u["room"] for u in g["unmapped"]) == ["Common bath", "Ensuite"]
        assert all(i["sha256"] and i["asset_id"] for i in g["items"])
        assert g["import"]["plans"] == [f"{t}_360_Plan.pdf", f"{t}_Plan.pdf"]
    m = o.get(f"/vv/models/{fx['Olive']['model']}").json()
    assert m["plan2d"]["name"] == "Olive_Plan.pdf" and m["plan3d"]["name"] == "olive-box.glb"
    assert next(c for c in m["checklist"] if c["key"] == "gallery")["ok"]


def test_same_link_twice_stores_nothing_new(fx, o):  # Q-1924, JRN-1604
    shas = [i["sha256"] for i in db.models.find_one({"id": fx["Olive"]["model"]}, {"gallery_items": 1})["gallery_items"]]  # REL2: count this link's files only — other suites import galleries in parallel
    count = lambda: (db.assets.count_documents({"source": "gal1", "sha256": {"$in": shas}}), db.gal1_files.count_documents({"sha256": {"$in": shas}}))
    before = count()
    r = o.post(f"/vv/models/{fx['Olive']['model']}/gallery/import", json={"url": fx["Olive"]["link"]})
    assert r.status_code == 200 and len(r.json()["items"]) == 9
    assert count() == before and before[0] == len(set(shas))
    shas = db.assets.distinct("sha256", {"source": "gal1"})
    assert len(shas) == db.assets.count_documents({"source": "gal1"})  # one asset per sha256


def test_unreadable_link_changes_nothing(fx, o, site):  # REQ-2114, JRN-1594
    mid = fx["Olive"]["model"]
    before = db.models.find_one({"id": mid}, {"_id": 0, "gallery_items": 1, "gallery_import": 1})
    for url in (f"{site}/broken/", "http://127.0.0.1:1/olive/", f"{site}/nothing-here/", "http://169.254.169.254/latest/", "http://10.0.0.1/olive/", "http://127.0.0.1:8001/api/"):
        for path in ("import", "refresh"):
            r = o.post(f"/vv/models/{mid}/gallery/{path}", json={"url": url})
            assert r.status_code == 422 and r.json()["error"]["message"] == FAIL, r.text
    assert db.models.find_one({"id": mid}, {"_id": 0, "gallery_items": 1, "gallery_import": 1}) == before


def test_refresh_preview_apply_undo(fx, o, site):  # REQ-2115, JRN-1595
    mid = fx["Olive"]["model"]
    ids = [i["id"] for i in o.get(f"/vv/models/{mid}/gallery").json()["items"]]
    pv = o.post(f"/vv/models/{mid}/gallery/refresh", json={"url": f"{site}/olive-b/"}).json()
    assert [x["room"] for x in pv["added"]] == ["Study"] and [x["room"] for x in pv["changed"]] == ["Dining room"] and pv["removed"] == [] and pv["same"] == 8
    assert len(o.get(f"/vv/models/{mid}/gallery").json()["items"]) == 9  # nothing applied yet
    r = o.post(f"/vv/models/{mid}/gallery/refresh/{pv['id']}/apply").json()
    assert [i["id"] for i in r["items"]][:9] == ids and r["items"][9]["src_room"] == "Study" and r["items"][9]["space"] == "Study"
    assert r["items"][1]["sha256"] != db.gal1_undo.find_one({"id": r["undo_id"]})["items"][1]["sha256"]
    assert o.post(f"/vv/models/{mid}/gallery/refresh/{pv['id']}/apply").status_code == 404  # applied once
    back = o.post(f"/vv/models/{mid}/gallery/undo", json={"undo_id": r["undo_id"]}).json()
    assert [i["id"] for i in back["items"]] == ids
    o.post(f"/vv/models/{mid}/gallery/import", json={"url": f"{site}/olive/"})  # back to the base site


def test_map_rooms_skip_and_present_follows(fx, o, fd):  # JRN-1593
    mid = fx["Olive"]["model"]
    g = o.get(f"/vv/models/{mid}/gallery").json()
    master = next(s["id"] for s in g["spaces"] if s["name"] == "Master bedroom")
    assert o.put(f"/vv/models/{mid}/gallery/map", json={"room": "Ensuite", "space_id": master}).status_code == 200
    g = o.put(f"/vv/models/{mid}/gallery/map", json={"room": "Common bath", "skip": True}).json()
    assert mapped(g)["Ensuite"] == "Master bedroom" and g["unmapped"] == []
    assert o.put(f"/vv/models/{mid}/gallery/map", json={"room": "Ensuite", "space_id": "nope"}).status_code == 400
    sid = meeting(fd, fx, "Olive")
    p = fd.get(f"/present2/{sid}/gallery").json()
    assert p["total"] == 8 and "Common" not in [i["label"] for i in p["items"]]
    assert next(i for i in p["items"] if i["label"] == "Ensuite")["space_id"] == master
    assert fd.put(f"/vv/models/{mid}/gallery/map", json={"room": "Ensuite"}).status_code == 403  # Front desk can't change Studio


def test_manual_add_reorder_remove(fx, o, fd):  # REQ-2116, JRN-1596
    mid = fx["Olive"]["model"]
    g = o.get(f"/vv/models/{mid}/gallery").json()
    study = next(s["id"] for s in g["spaces"] if s["name"] == "Study")
    g = o.post(f"/vv/models/{mid}/gallery/photos", data={"space_id": study}, files={"file": ("study.jpg", fake.photo("olive-b", 9), "image/jpeg")}).json()
    assert g["items"][-1]["manual"] and g["items"][-1]["space"] == "Study"
    assert o.post(f"/vv/models/{mid}/gallery/photos", data={"space_id": study}, files={"file": ("x.txt", b"hello", "text/plain")}).status_code == 400
    ids = [i["id"] for i in g["items"]]
    ids[0], ids[1] = ids[1], ids[0]
    g = o.put(f"/vv/models/{mid}/gallery/order", json={"ids": ids}).json()
    r = o.delete(f"/vv/models/{mid}/gallery/photos/{ids[2]}").json()
    sid = meeting(fd, fx, "Olive")
    p = fd.get(f"/present2/{sid}/gallery").json()
    assert [i["id"] for i in p["items"]] == [i for i in ids if i != ids[2] and next(x for x in r["items"] if x["id"] == i)["skipped"] is False]
    assert p["items"][0]["label"] == "Dining"
    assert o.put(f"/vv/models/{mid}/gallery/order", json={"ids": ids[:3]}).status_code == 409
    back = o.post(f"/vv/models/{mid}/gallery/undo", json={"undo_id": r["undo_id"]}).json()
    assert ids[2] in [i["id"] for i in back["items"]]


def test_meeting_plans_and_heart_vibe_without_studio_rights(fx, fd):  # REQ-2120/2121/2124..2126
    sid = meeting(fd, fx, "Olive")
    p = fd.get(f"/present2/{sid}/plans").json()
    assert p["2d"]["kind"] == "pages" and len(p["2d"]["pages"]) == 2 and p["3d"]["kind"] == "glb"
    assert all(x["w"] >= 2000 or x["h"] >= 2000 for x in p["2d"]["pages"])  # crisp at zoom
    assert fd.get(f"/media/{p['2d']['pages'][1]['asset_id']}/original").status_code == 200
    glb = fd.get(f"/present2/{sid}/plans/3d.glb")
    assert glb.status_code == 200 and glb.content[:4] == b"glTF"
    g = fd.get(f"/present2/{sid}/gallery").json()
    it = next(i for i in g["items"] if i["label"] == "Living")
    r = fd.post(f"/card1/{sid}/heart", json={"key": f"gallery:{it['id']}", "kind": "gallery_vibe", "title": "Living photo", "asset_id": it["asset_id"], "source": "Your home gallery",
                                          "rooms": [it["space_id"]], "look": True})
    assert r.status_code == 200, r.text
    assert fd.get(f"/present2/{sid}/gallery").json()["hearts"][f"gallery:{it['id']}"]["chip"] == "Living room · Look"
    hub = fd.get(f"/card1/{sid}/hub").json()
    living = next(s for s in hub["spaces"] if s["id"] == it["space_id"])
    assert [x["key"] for x in living["looks"]] == [f"gallery:{it['id']}"]
    w = fd.post(f"/card1/{sid}/heart", json={"key": f"gallery:{g['items'][1]['id']}", "kind": "gallery_vibe", "title": "Dining photo", "asset_id": g["items"][1]["asset_id"], "whole": True})
    assert w.status_code == 200
    assert any(x["key"] == f"gallery:{g['items'][1]['id']}" for x in fd.get(f"/card1/{sid}/hub").json()["whole"])
    assert any(x["key"].startswith("gallery:") for x in fd.get(f"/card1/{sid}/selections").json()["selections"])


def test_tv_mirrors_photo_and_plans(fx, fd):  # REQ-2127, JRN-1601
    sid = meeting(fd, fx, "Olive")
    code = fd.post(f"/present/{sid}/tv").json()["code"]
    tok = fd.post("/public/tv/claim", json={"code": code}).json()["token"]
    fd.patch(f"/present/{sid}", json={"gal": {"i": 3, "tab": "photos"}})
    st = fd.get("/public/tv/state", params={"token": tok}).json()
    g = st["gallery"]
    assert g["i"] == 3 and g["tab"] == "photos" and g["plans"]["3d"]["kind"] == "glb"
    assert fd.get(f"/public/tv/media/{g['items'][3]['asset_id']}/large", params={"token": tok}).status_code == 200
    assert fd.get(f"/public/tv/media/{g['plans']['2d']['pages'][0]['asset_id']}/large", params={"token": tok}).status_code == 200
    fd.patch(f"/present/{sid}", json={"gal": {"i": 3, "tab": "3d", "orbit": "1.2rad 1.1rad 5m", "evil": "<script>"}})
    g = fd.get("/public/tv/state", params={"token": tok}).json()["gallery"]
    assert g["tab"] == "3d" and g["orbit"] == "1.2rad 1.1rad 5m" and "evil" not in g
    assert fd.get("/public/tv/plan3d", params={"token": tok}).content[:4] == b"glTF"
    assert fd.get("/public/tv/plan3d", params={"token": "nope"}).status_code == 404
    fd.post(f"/present/{sid}/tv/end")


def test_no_imported_photos_keeps_the_embed(fx, fd):  # REQ-2123/2129, JRN-1602
    sid = meeting(fd, fx, "Pearl")
    assert fd.get(f"/present2/{sid}/gallery").json()["items"] == []
    h = fd.get(f"/present2/{sid}/home").json()
    assert h["walkthrough"]["kind"] == "external" and "view=gallery" in h["walkthrough"]["gallery"]
    p = fd.get(f"/present2/{sid}/plans").json()
    assert p["2d"]["kind"] == "pages" and len(p["2d"]["pages"]) == 1 and p["3d"] is None
    code = fd.post(f"/present/{sid}/tv").json()["code"]
    tok = fd.post("/public/tv/claim", json={"code": code}).json()["token"]
    st = fd.get("/public/tv/state", params={"token": tok}).json()
    assert "gallery" not in st and st["walkthrough"]["kind"] == "external"
    fd.post(f"/present/{sid}/tv/end")


def test_non_vv_family_unchanged(fd):  # REQ-2129, JRN-1607 — read-only: an existing non-VV meeting
    vv = db.projects.distinct("id", {"project_scope": {"$exists": True}})
    s = db.present_sessions.find_one({"family_id": {"$nin": vv, "$ne": None}}, {"_id": 0, "id": 1}, sort=[("started_at", -1)])
    assert fd.get(f"/present2/{s['id']}/gallery").json()["items"] == []
    assert fd.get(f"/present2/{s['id']}/plans").json() == {"2d": None, "3d": None}


def test_bad_gal_values_and_stale_preview(fx, o, fd, site):  # iteration_120 follow-ups
    sid = meeting(fd, fx, "Marine")
    r = fd.patch(f"/present/{sid}", json={"gal": {"i": "abc", "page": None, "tab": "nope"}})
    assert r.status_code == 200 and r.json()["gal"] == {"i": 0, "tab": "photos", "page": 0, "orbit": None}
    assert fd.patch(f"/present/{sid}", json={"gal": "x"}).status_code in (200, 422)
    mid = fx["Marine"]["model"]
    pv = o.post(f"/vv/models/{mid}/gallery/refresh", json={"url": f"{site}/marine/"}).json()
    ids = [i["id"] for i in o.get(f"/vv/models/{mid}/gallery").json()["items"]]
    o.put(f"/vv/models/{mid}/gallery/order", json={"ids": ids[::-1]})
    a = o.post(f"/vv/models/{mid}/gallery/refresh/{pv['id']}/apply")
    assert a.status_code == 409 and "refresh again" in a.json()["error"]["message"]
    o.put(f"/vv/models/{mid}/gallery/order", json={"ids": ids})
