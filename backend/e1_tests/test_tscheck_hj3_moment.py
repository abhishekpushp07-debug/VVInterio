# tscheck HJ3 phase 22 — moment once / not on load, older family, settings, empty, isolation, TV, book.
# Runs AFTER browser check hj3-room-complete-moment (which completed Study in VV C session 42762828a734 via key tscheck:wallart).
import httpx
import time

import pytest
from hj3_lock import hj3_serial  # noqa: F401,E402

B = "http://localhost:8001/api"
C, A, OLD = "42762828a734", "58deda59a987", "dd837279d4d6"
STUDY = "2ca21aeb4c"
WALL = {"key": "tscheck:wallart", "kind": "specific", "title": "tscheck Wall art pick", "rooms": [STUDY], "category_name": "Wall art"}


@pytest.fixture(scope="module")
def c():
    tok = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30).json()["token"]
    with httpx.Client(base_url=B, headers={"Authorization": f"Bearer {tok}"}, timeout=90) as x:
        yield x


def tv(c, sid):
    code = c.post(f"/present/{sid}/tv").json()["code"]
    return httpx.post(f"{B}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]


def test_once_not_on_load(c):
    c.post(f"/card1/{C}/heart", json=WALL)  # REL2: own state — Study completes at most once in this meeting (by this or an earlier run)
    time.sleep(4.5)
    t = tv(c, C)
    assert "moment" not in httpx.get(f"{B}/public/tv/state", params={"token": t}, timeout=60).json()  # load: no moment
    r = c.post(f"/card1/{C}/unheart", json={"key": WALL["key"]}); assert r.status_code == 200, r.text
    r = c.post(f"/card1/{C}/heart", json=WALL); assert r.status_code == 200, r.text
    assert r.json()["complete"] is None, r.json()["complete"]  # second time in this meeting: none
    assert "moment" not in httpx.get(f"{B}/public/tv/state", params={"token": t}, timeout=60).json()


def test_older_family_no_moment_and_heart(c):
    d = c.get(f"/hj3/{OLD}/store").json()
    names = [r["name"] for r in d["rooms"]]
    assert "Master bedroom" in names and d["vv"] is False, names
    item = next((i for i in d["items"]), None)
    if item is None:
        d = c.get(f"/hj3/{OLD}/store", params={"room": "whole"}).json(); item = d["items"][0]
    rid = d["room"] or d["rooms"][0]["id"]
    r = c.post(f"/card1/{OLD}/heart", json={"key": item["key"], "kind": "jewel", "title": item["title"], "asset_id": item["asset_id"], "img": item["large"], "source": "Home Jewels", "rooms": [rid]})
    assert r.status_code == 200, r.text
    assert r.json()["complete"] is None
    h = c.get(f"/hrt1/{OLD}/heart").json()
    assert any(j.get("title") == item["title"] for rr in h["rooms"] for j in rr["jewels"]), "older-family jewel heart not in Heart"
    c.post(f"/card1/{OLD}/unheart", json={"key": item["key"]})  # REL2: leave the older family's default book byte-identical


def test_moment_setting_toggle_restores(c):
    try:
        assert c.put("/hj3/settings", json={"moment": False}).status_code == 200
        assert c.get("/hj3/settings").json()["moment"] is False
    finally:
        c.put("/hj3/settings", json={"moment": True})
    assert c.get("/hj3/settings").json()["moment"] is True


def test_empty_room_message(c):
    d = c.get(f"/hj3/{C}/store", params={"room": "1e96752073"}).json()  # Kids' bedroom: no uhj3 jewel tagged
    assert [i for i in d["items"] if i["id"].startswith("uhj3-")] == [], [i["title"] for i in d["items"]]  # (real approved jewels may fill it since 21 Dec)


def test_isolation_two_families_same_model(c):
    it = next(i for i in c.get(f"/hj3/{C}/store", params={"room": STUDY}).json()["items"] if i["id"] == "uhj3-05")
    r = c.post(f"/card1/{C}/heart", json={"key": it["key"], "kind": "jewel", "title": it["title"], "asset_id": it["asset_id"], "img": it["large"], "rooms": [STUDY], "source": "Home Jewels"})
    assert r.status_code == 200, r.text
    mc = c.get(f"/hj3/{C}/store", params={"room": STUDY}).json()["mine"]
    ma = c.get(f"/hj3/{A}/store", params={"room": STUDY}).json()["mine"]
    assert "jewel:uhj3-05" in mc and "jewel:uhj3-05" not in ma, (mc, ma)


def test_tv_jewels_no_prices(c):
    c.patch(f"/present/{C}", json={"chapter": "jewels", "focus": {"jewel_room": STUDY}})
    st = httpx.get(f"{B}/public/tv/state", params={"token": tv(c, C)}, timeout=60).json()
    assert st["jewels"]["line"] == "Little things that make Study yours"
    assert "₹" not in str(st)


def test_book_jewel_img(c):
    r = c.get(f"/book2/{C}/book"); assert r.status_code == 200, r.text
    s = r.text
    import re; print(re.findall(r'.{0,80}Sage botanical.{0,200}', s)[:1])
    assert "Sage botanical print" in s and "/api/media/" in s and "/large" in s
    p = c.get(f"/book2/{C}/draft.pdf"); assert p.status_code == 200 and p.content[:4] == b"%PDF"
    open("/tmp/tscheck_draft.pdf", "wb").write(p.content)
