import re
import hashlib, httpx, pathlib
SERIAL = "lib1"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)

B = "http://localhost:8001/api"
CROP = "crop:0172856d0968f6eec304311c2f42d0658d182c93ea6816d7e60b5130080ccb74"
HIDDEN = ["c643079d9bc4eeca232a76ef293733352100d26a41bef516d36166607029097a",
          "6eda8bc1c65cce7ab9c7f6f46c11f0fbe5729077f9167abf96cdfe19e686aef8"]


def owner():
    t = httpx.post(B + "/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
    return httpx.Client(base_url=B, headers={"Authorization": f"Bearer {t}"}, timeout=60)


def aisle(c, k):
    return c.get("/woa/items", params={"category": k, "limit": 100000}).json()["items"]


def test_lights_aisle_and_coffee_crops_no_dups():
    c = owner()
    lights = aisle(c, "lib1:lights")
    assert len(lights) >= 6 and len({i["hero_asset"] for i in lights}) == len(lights)
    cof = aisle(c, "coffee")
    keys = [i["key"] for i in cof]
    crops = [i for i in cof if i["key"].startswith("crop:")]
    first_crop = keys.index(crops[0]["key"])
    assert all(not k.startswith("crop:") for k in keys[:first_crop]) and first_crop > 0
    assert all(i.get("credit", "").startswith("From the ") and i["title"] for i in crops)
    assert CROP in keys and len({i["hero_asset"] for i in cof}) == len(cof)


def test_board_items_and_flag():
    c = owner()
    d = c.get("/lib1/boards/MB-444/items").json()
    assert d["items"] and all(i["category"] and i["rooms"] and i["thumb"]["how"] for i in d["items"])
    assert any(i["thumb"]["how"] == "board crop" for i in d["items"])
    f = c.get("/lib1/boards/MB-062/items").json()
    assert not any(i["thumb"]["how"] == "board crop" for i in f["items"])
    assert "item list doesn't match picture" in str(f), f"MB-062 response has no flag; keys={list(f)}"


def test_hidden_kinds_absent():
    c = owner()
    rows = aisle(c, "lib1:lights") + aisle(c, "coffee") + aisle(c, "lib1:storage") + \
        c.get("/woa/items", params={"q": "Perimeter Cubby", "limit": 500}).json()["items"] + \
        c.get("/woa/items", params={"q": "TEST_", "limit": 500}).json()["items"]
    s = str(rows)
    assert not any(h in s for h in HIDDEN)
    assert not any(i["title"].upper().startswith("TEST_") for i in rows)


def test_search_coverage():
    c = owner()
    j = c.get("/lib1/search", params={"q": "jhoola"}).json()["items"]
    assert any("jhoola" in (i.get("title") or "").lower() and i["method"] in ("board crop", "rule") for i in j)  # REL3: the LIB1 live reader re-filed it by rule
    s = c.get("/lib1/search", params={"category": "Coffee table", "q": "slate"}).json()["items"]
    assert len(s) >= 1 and all("slate" in i["title"].lower() for i in s)
    assert re.fullmatch(r"[\d,]+ images · [\d,]+ filed · [\d,]+ need a look", c.get("/lib1/coverage").json()["line"])  # REL3: counts grow with imports


def test_safety_cost_and_switch():
    req = pathlib.Path("/app/backend/requirements.txt").read_text().lower()
    assert "torch" not in req and "open_clip" not in req
    c = owner()
    f = next(x for x in c.get("/paid-ai/overview").json()["features"] if x["key"] == "lib1")
    assert f["on"] is False and f["month_inr"] <= 1000
    assert c.get("/woa/lib1-switch").json()["on"] is True
