import json, time
import httpx, pytest
from cat1_helpers import BASE, DB, uid, add_cat, archive

PW = "VVstudio#2026"


def login(email):
    c = httpx.Client(base_url=BASE, timeout=60)
    c.headers["Authorization"] = "Bearer " + c.post("/auth/login", json={"email": email, "password": PW}).json()["token"]
    return c


@pytest.fixture(scope="module")
def o():
    return login("owner@vvinterio.test")


def gal(c, q=""):
    r = c.get("/inspiration/boards?" + ("" if "&per=" in q else "per=100") + q)
    assert r.status_code == 200, r.text
    d = r.json()
    if "&per=" not in q:
        pg = 1
        while len(d["boards"]) < d["total"]:
            more = c.get(f"/inspiration/boards?per=100&page={pg}" + q).json()["boards"]
            if not more:
                break
            d["boards"] += more
            pg += 1
    return d


def test_jrn941_gallery_category_live_and_filter(o):
    g = gal(o)
    assert "category" in g["live"] and "category" in g["counts"]
    s = gal(o, "&category=tg-cat-sofa")
    assert 0 < s["total"] == g["counts"]["category"]["tg-cat-sofa"], s["total"]  # TST1: filter total = live facet count
    assert all("tg-cat-sofa" in b["categories"] for b in s["boards"])


def test_jrn941_943_new_and_renamed_category_live(o):
    name = f"tscheck-gal-{uid()}"
    t = add_cat(o, name)
    try:
        t0 = time.time()
        while True:
            live = gal(o, "&per=1&x=1")["live"]["category"]
            if any(x["value"] == t["id"] for x in live):
                break
            assert time.time() - t0 < 5, "new category not live within 5s"
            time.sleep(0.5)
        assert live[-1]["value"] == t["id"] or all(x["value"] != t["id"] for x in live[:3])  # empty sorts low
        new = name + "-r"
        assert o.patch(f"/tags/{t['id']}", json={"name": new}).status_code == 200
        live = gal(o, "&per=1&x=1")["live"]["category"]
        assert next(x for x in live if x["value"] == t["id"])["name"] == new
    finally:
        archive(o, t["id"])


def test_jrn946_protected_room_message(o):
    rid = next(t["id"] for t in o.get("/tags?group=rooms").json()["groups"][0]["tags"] if t["name"] == "Kitchen")
    r = o.post(f"/tags/{rid}/delete", json={"untag": True})
    assert r.status_code == 409
    assert "This room is used for fitting designs. Rename it instead." in r.text, r.text


def test_jrn940_usage_thumbnails(o):
    u = o.get("/tags/tg-cat-sofa/usage").json()
    assert u["count"] > 0 and u["examples"] and all(e.get("thumb_url") for e in u["examples"][:5])


def test_coverage_and_ignore(o):
    g = gal(o)
    covered = sum(1 for b in g["boards"] if b.get("categories"))
    approved = DB.boards.count_documents({"mb23_status": "approved", "archived": {"$ne": True}})
    assert 0 < g["total"] <= approved and 0 < covered <= g["total"], (g["total"], covered, approved)  # TST1: live library, not the 423 snapshot
    un, ig = o.get("/tags/unmapped").json(), o.get("/tags/ignored").json()
    assert len(un) == 0 and len(ig) == 22 and sum(u["reason"] == "Ignored: internal design ids" for u in ig) == 15, (len(un), len(ig))  # C1.19
    import re
    bad = [x["value"] for x in ig if x["reason"] == "Ignored: internal design ids" and not re.fullmatch(r"(minimal|modern|royal|general)-\d+", x["value"])]
    assert not bad, bad


def test_guard_no_changes():
    rep = json.load(open("/app/memory/product/cat1/migration_report.json"))
    gd = rep["guard"]
    assert gd["changed"] == [] and gd["before"] == gd["after"]
    for k in ("pictures", "fit_cards", "present_sessions", "slot_claims"):
        assert k in gd["collections"]
