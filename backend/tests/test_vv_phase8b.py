import time

import sys
sys.path.insert(0, "/app/backend")
import pymupdf
import pytest
from smoke_api import call, login
from p7_fixture import db, fixture, op
from test_vv_phase8a import raw

SFX = str(int(time.time()) % 100000).zfill(5)
LABEL = "AI concept — VV Interio"
NINE = ["Scandinavian", "Japandi", "Wabi-Sabi", "Neutral Minimalism", "Warm Neutral", "Sage & Stone", "Luxury New Deco", "Industrial", "Modern Monochrome"]
FIFTEEN = ["Contemporary Indian", "Maroon & Gold Heritage", "Ivory Neo-classical", "Champagne Luxe", "Sapphire Hall", "Plum Library", "Warm Walnut Modern", "Mid-century Teak",
           "Terracotta Earth", "Coastal Calm", "Soft Pastel Modern", "Rattan Boho", "Concrete Calm", "Rice Paper Minimal", "Cinnamon Oak"]


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


def code(name):
    return db.boards.find_one({"type": "editorial", "name": name}, {"_id": 0, "code": 1})["code"]


def test_gallery_classic_unchanged_and_editorial_filter(tok):
    g = call("GET", "/moodboards", token=tok["consultant"])[1]
    assert g["total"] >= 60 and len(set(g["collections"]) - {"Board library"}) == 6 and all(b.get("type") != "editorial" for b in g["boards"])
    e = call("GET", "/moodboards?type=editorial", token=tok["consultant"])[1]
    names = {b["name"] for b in e["boards"]}
    assert e["total"] >= 24 and set(NINE + FIFTEEN) <= names and e["collections"] == ["Editorial"]
    assert {b["level"] for b in e["boards"]} == {"minimal", "modern", "royal"}
    assert call("GET", "/moodboards?type=editorial&level=royal", token=tok["consultant"])[1]["total"] == sum(b["level"] == "royal" for b in e["boards"])


def test_board_fields_req475(tok):
    d = call("GET", f"/moodboards/{code('Luxury New Deco')}", token=tok["consultant"])[1]
    assert d["type"] == "editorial" and d["subtitle"] and d["story"] and d["level"] == "royal" and d["mood_words"]
    assert 5 <= len(d["roles"]) <= 6 and all(r["name"] and r["hex"].startswith("#") for r in d["roles"])
    assert 6 <= len(d["materials"]) <= 9 and 4 <= len(d["furniture"]) <= 6 and 2 <= len(d["lighting"]) <= 3 and d["feature_wall"] and d["decor"]
    slots = {i["slot"] for i in d["images"]}
    assert {"hero", "room2", "room3", "flatlay", "tile1", "furn1", "light1"} <= slots and all(i["label"] == LABEL for i in d["images"])


def test_private_until_designer_approves(tok):
    b = db.boards.find_one({"type": "editorial", "images.status": "ready"}, {"_id": 0, "code": 1, "images": 1})
    c = b["code"]
    im = next(i for i in b["images"] if i["status"] == "ready")
    before = im.get("approved")
    try:
        assert call("PATCH", f"/editorial/{c}/images/{im['slot']}", {"approved": True}, tok["consultant"])[0] == 403
        assert call("PATCH", f"/editorial/{c}/images/{im['slot']}", {"approved": False}, tok["designer"])[0] == 200
        v = next(i for i in call("GET", f"/moodboards/{c}", token=tok["consultant"])[1]["images"] if i["slot"] == im["slot"])
        assert "asset_id" not in v and v["status"] == "rejected"
        s, r = call("PATCH", f"/editorial/{c}/images/{im['slot']}", {"approved": True}, tok["designer"])
        assert s == 200 and r["approved"] is True and r["reviewed_by"]
        v = next(i for i in call("GET", f"/moodboards/{c}", token=tok["consultant"])[1]["images"] if i["slot"] == im["slot"])
        assert v["asset_id"] == im["asset_id"] and v["status"] == "ready"
        assert raw(f"/public/media/{im['asset_id']}/card")[0] == 404
    finally:
        db.boards.update_one({"code": c, "images.slot": im["slot"]}, {"$set": {"images.$.approved": before}})


def test_forced_failure_pending_generation_and_board_still_usable(tok):
    c = code("Sage & Stone")
    b = db.boards.find_one({"code": c}, {"_id": 0, "images": 1})
    im = next(i for i in b["images"] if i["slot"] == "light1")
    try:
        assert call("POST", f"/editorial/{c}/images/light1/retry", token=tok["consultant"])[0] == 403
        import json, urllib.request
        from smoke_api import A
        req = urllib.request.Request(A + f"/editorial/{c}/images/light1/retry", method="POST", headers={"Authorization": f"Bearer {tok['designer']}", "X-VV-Force-Gen-Failure": "1", "User-Agent": "vv-smoke/1.0"})
        r = json.loads(urllib.request.urlopen(req, timeout=60).read())
        assert r["ok"] is False and r["image"]["status"] == "failed"
        d = call("GET", f"/moodboards/{c}", token=tok["consultant"])[1]
        v = next(i for i in d["images"] if i["slot"] == "light1")
        assert v["status"] == "Pending generation" and v.get("failed") and "asset_id" not in v
        assert d["roles"] and d["materials"] and len(d["images"]) == len(b["images"])
    finally:
        db.boards.update_one({"code": c, "images.slot": "light1"}, {"$set": {"images.$": im}})


def test_styles_link_editorial_keep_anchor(tok):
    st = [s for c in call("GET", "/indesign-styles", token=tok["consultant"])[1]["categories"] for s in c["styles"] if s["order"] <= 5]  # ID2: the 15 original styles = designs 01–05
    assert len(st) == 15 and all(s["editorial_board"] and s["anchor"].startswith("M") for s in st)
    assert len({s["editorial_board"]["code"] for s in st}) == 15


def test_assign_editorial_and_tv_privacy(tok):
    from moods import board_out
    C = tok["consultant"]
    f = fixture(C, "TEST P8B Board", "95" + SFX + "811", swaps=0, extra=False)
    try:
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        mb = next((r for r in fb["rooms"] if "master" in r["room"].lower()), fb["rooms"][0])
        op(C, f["id"], {"op": "board_flat", "value": code("Wabi-Sabi")})
        op(C, f["id"], {"op": "board_room", "room_id": mb["room_id"], "value": code("Maroon & Gold Heritage")})
        op(C, f["id"], {"op": "mood_words", "room_id": mb["room_id"], "note": "regal, festive"})
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        m = next(r for r in fb["rooms"] if r["room_id"] == mb["room_id"])
        assert m["state"] == "Custom" and m["board"]["name"] == "Maroon & Gold Heritage" and m["mood_words"] == "regal, festive"
        assert all(r["board"]["name"] == "Wabi-Sabi" for r in fb["rooms"] if r["room_id"] != mb["room_id"])
        op(C, f["id"], {"op": "board_undo"})
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        assert next(r for r in fb["rooms"] if r["room_id"] == mb["room_id"])["board"]["name"] == "Wabi-Sabi"
        tvb = board_out(db.boards.find_one({"code": code("Wabi-Sabi")}, {"_id": 0}))
        assert "mood_words" not in tvb and all(i.get("asset_id") is None or i["status"] == "ready" for i in tvb["images"])
        assert all("approved" not in i for i in tvb["images"])
    finally:
        db.projects.delete_one({"id": f["id"]})


def test_print_board_card_one_page(tok):
    s, d, ct = raw(f"/editorial/{code('Maroon & Gold Heritage')}/card.pdf", tok["consultant"])
    assert s == 200 and ct == "application/pdf"
    doc = pymupdf.open("pdf", d)
    pg = doc[0]
    assert doc.page_count == 1 and abs(pg.rect.width - 595) < 2 and abs(pg.rect.height - 842) < 2
    t = pg.get_text()
    assert "Maroon & Gold Heritage" in t and LABEL in t and "FURNITURE DIRECTION" in t
    assert any(dr.get("fill") and abs(dr["fill"][0] - 0x4A / 255) < 0.01 for dr in pg.get_drawings())
    assert raw(f"/editorial/{code('Maroon & Gold Heritage')}/card.pdf")[0] == 401
    pg.get_pixmap(dpi=110).save("/app/test_reports/cycle8b_board_card.png")
