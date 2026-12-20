"""HJ3 — Home Jewels store + Room complete moment. Uses the uitest HJ3 fixture (tiny local approved jewels) and the uitest BOOK2 VV families. No AI."""
import json
import os
import re
import subprocess
import sys
import time

import httpx
import pytest
from hj3_lock import hj3_serial  # noqa: F401,E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PRICE = re.compile(r"₹|\bRs\.?\b|\bprice\b|\bMRP\b", re.I)


def fixture(*args):
    out = subprocess.run([sys.executable, os.path.join(HERE, "uitest_hj3_fixture.py"), *args], capture_output=True, text=True, timeout=240, env=os.environ)
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout.strip().splitlines()[-1])


@pytest.fixture(scope="module")
def fx():
    d = fixture() if not db.hj_items.find_one({"id": "uhj3-00"}) else fixture("--reset")
    assert d.get("vv_c") and d["vv_c"]["session"], "run uitest_book2_fixture.py first"
    yield d
    fixture("--reset")


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def store(o, sid, room=None):
    r = o.get(f"/hj3/{sid}/store", params={"room": room} if room else {})
    assert r.status_code == 200, r.text
    return r.json()


def room_id(d, name):
    return next(r["id"] for r in d["rooms"] if r["name"] == name)


def test_settings_roles_and_chapter_switch(fx, o):
    s = o.get("/hj3/settings").json()
    assert s["chapter"] and s["moment"] and s["show_chapter"]
    assert client_for("designer@vvinterio.test").put("/hj3/settings", json={"chapter": False}).status_code == 403
    assert o.put("/hj3/settings", json={"chapter": False}).json()["show_chapter"] is False
    assert o.put("/hj3/settings", json={"chapter": True}).json()["show_chapter"] is True


def test_store_approved_only_rooms_credit_no_prices(fx, o):
    sid = fx["vv_c"]["session"]
    whole = store(o, sid, "whole")
    ids = {c["id"] for c in whole["items"]}
    assert set(fx["approved"]) <= ids and fx["ready"] not in ids and fx["rejected"] not in ids
    assert whole["room_name"] == "Whole home"
    d = store(o, sid)
    st = store(o, sid, room_id(d, "Study"))
    assert st["room_name"] == "Study" and st["items"] and all("Study" in c["rooms"] for c in st["items"])
    c = st["items"][0]
    assert c["credit"].startswith("Photo: ") and " · " in c["credit"] and c["kind"] == "jewel" and c["large"].startswith("/api/media/")
    assert len(c["title"].split()) <= 6 and not PRICE.search(json.dumps(whole))
    import hj1
    order = [k for k, _, _ in hj1.CATS]
    assert [a["key"] for a in st["aisles"]] == sorted([a["key"] for a in st["aisles"]], key=order.index)  # the fixed calm aisle order
    bal = store(o, sid, room_id(d, "Balcony"))
    assert all("Balconies" in c["rooms"] for c in bal["items"])


def test_heart_several_undo_heart_slot_and_unapproved_hidden(fx, o):
    sid = fx["vv_c"]["session"]
    d = store(o, sid)
    lr = d["room"]
    a, b = d["items"][0], d["items"][1]
    for c in (a, b):
        r = o.post(f"/card1/{sid}/heart", json={"key": c["key"], "kind": "jewel", "title": c["title"], "asset_id": c["asset_id"], "rooms": [lr]})
        assert r.status_code == 200
    assert set(store(o, sid, lr)["mine"]) == {a["key"], b["key"]}  # several per room
    assert o.post(f"/card1/{sid}/undo", json={"undo_id": r.json()["undo_id"]}).status_code == 200
    assert store(o, sid, lr)["mine"] == [a["key"]]
    h = o.get(f"/hrt1/{sid}/heart").json()
    room = next(x for x in h["rooms"] if x["id"] == lr)
    assert [j["key"] for j in room["jewels"]] == [a["key"]] and all(p["key"] != a["key"] for p in room["picks"])
    db.hj_items.update_one({"id": a["id"]}, {"$set": {"status": "ready"}})  # un-approved → hidden from families everywhere
    try:
        time.sleep(16)  # the approved cache lives 15 s
        assert a["key"] not in {c["key"] for c in store(o, sid, "whole")["items"]}
        h = o.get(f"/hrt1/{sid}/heart").json()
        assert not next(x for x in h["rooms"] if x["id"] == lr)["jewels"]
    finally:
        db.hj_items.update_one({"id": a["id"]}, {"$set": {"status": "approved"}})


def test_room_complete_moment_once_setting_and_tv(fx, o):
    sid = fx["vv_c"]["session"]
    study = room_id(store(o, sid), "Study")
    pick = {"key": "uhj3:wallart", "kind": "specific", "title": "Wall art pick", "rooms": [study], "category_name": "Wall art"}
    o.put("/hj3/settings", json={"moment": False})
    assert o.post(f"/card1/{sid}/heart", json=pick).json()["complete"] is None  # setting off → no moment
    o.post(f"/card1/{sid}/unheart", json={"key": pick["key"]})
    o.put("/hj3/settings", json={"moment": True})
    code = o.post(f"/present/{sid}/tv").json()["code"]
    t = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    assert "moment" not in httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()  # never on load
    m = o.post(f"/card1/{sid}/heart", json=pick).json()["complete"]
    assert m and m["room"] == "Study" and m["message"].startswith("Study is complete")
    st = httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()
    assert st["moment"]["text"] == "Study is complete"
    time.sleep(4.5)
    assert "moment" not in httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()  # 4 s
    o.post(f"/card1/{sid}/unheart", json={"key": pick["key"]})
    assert o.post(f"/card1/{sid}/heart", json=pick).json()["complete"] is None  # once per room per meeting


def test_tv_mirrors_room_and_aisle(fx, o):
    sid = fx["vv_c"]["session"]
    d = store(o, sid)
    st = store(o, sid, room_id(d, "Study"))
    aisle = st["aisles"][0]
    o.patch(f"/present/{sid}", json={"chapter": "jewels", "focus": {"jewel_room": st["room"], "jewel_aisle": aisle["key"]}})
    code = o.post(f"/present/{sid}/tv").json()["code"]
    t = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    j = httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()["jewels"]
    assert j["room"] == "Study" and j["aisle"] == aisle["name"] and j["line"] == "Little things that make Study yours"
    assert {c["key"] for c in j["cards"]} == set(aisle["keys"][:8])
    r = httpx.get(f"{BASE}/public/tv/media/{j['cards'][0]['asset_id']}/large?token={t}", timeout=60)
    assert r.status_code == 200
    o.patch(f"/present/{sid}", json={"chapter": "welcome", "focus": {}})


def test_book_jewels_chapter_and_option(fx, o):
    sid, fid, uid = fx["vv_c"]["session"], fx["vv_c"]["family"], fx["vv_c"]["unit"]
    d = store(o, sid)
    c = d["items"][0]
    o.post(f"/card1/{sid}/heart", json={"key": c["key"], "kind": "jewel", "title": c["title"], "asset_id": c["asset_id"], "rooms": [d["room"]]})
    b = o.get(f"/book2/{sid}/book").json()
    assert any(p["title"].startswith("Home Jewels · ") for p in b["pages"])
    o.put(f"/book2/options/{fid}", json={"unit_id": uid, "chapters": {"jewels": False}})
    try:
        b = o.get(f"/book2/{sid}/book").json()
        assert not any(p["title"].startswith("Home Jewels") for p in b["pages"])
    finally:
        o.put(f"/book2/options/{fid}", json={"unit_id": uid, "chapters": {}})


def test_older_family_hearts_jewels_never_moment(fx, o):
    v = fx["older"]
    if not v.get("session"):
        pytest.skip("older fixture family has no open meeting")
    d = store(o, v["session"])
    assert d["vv"] is False and d["rooms"]
    sels = db.projects.find_one({"id": v["family"]}, {"_id": 0, "sels": 1}).get("sels")
    c = store(o, v["session"], "whole")["items"][0]
    r = o.post(f"/card1/{v['session']}/heart", json={"key": c["key"], "kind": "jewel", "title": c["title"], "asset_id": c["asset_id"], "rooms": [d["rooms"][0]["id"]]})
    assert r.status_code == 200 and r.json()["complete"] is None
    db.card1_selections.delete_many({"family_id": v["family"], "kind": "jewel"})  # REL2: leave the older family's default book exactly as it was (even if its meeting was ended meanwhile)
    assert db.projects.find_one({"id": v["family"]}, {"_id": 0, "sels": 1}).get("sels") == sels  # legacy picks untouched
