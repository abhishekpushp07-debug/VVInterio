import time

import sys
sys.path.insert(0, "/app/backend")
import pymupdf
import pytest
from smoke_api import call, login
from p7_fixture import db, fixture, op
from test_vv_phase8a import raw

SFX = str(int(time.time()) % 100000).zfill(5)
OUT = "/app/test_reports"


@pytest.fixture(scope="module")
def C():
    return login("consultant@vvinterio.test")


def code(name):
    return db.boards.find_one({"type": "editorial", "name": name}, {"_id": 0, "code": 1})["code"]


def pdf_of(C, fid):
    c1 = call("POST", f"/families/{fid}/confirm", token=C)[1]
    assert c1["template_version"] == "v2"
    return pymupdf.open("pdf", raw(f"/families/{fid}/selections/{c1['ref']}/pdf", C)[1])


def no_upscale(doc):
    for p in doc:
        for im in p.get_image_info():
            assert im["bbox"][2] - im["bbox"][0] <= im["width"] * 0.75 + 1.5


def test_editorial_pages_per_distinct_board_and_rich_rooms(C):
    f = fixture(C, "TEST P8C Boards", "97" + SFX + "821")
    try:
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        mb = next((r for r in fb["rooms"] if "master" in r["room"].lower()), fb["rooms"][0])
        op(C, f["id"], {"op": "board_flat", "value": code("Wabi-Sabi")})
        op(C, f["id"], {"op": "board_room", "room_id": mb["room_id"], "value": code("Maroon & Gold Heritage")})
        op(C, f["id"], {"op": "mood_words", "room_id": mb["room_id"], "note": "regal, festive"})
        doc = pdf_of(C, f["id"])
        texts = [p.get_text() for p in doc]
        mini = [i for i, t in enumerate(texts) if "EDITORIAL BOARD · MINIMAL" in t]
        luxe = [i for i, t in enumerate(texts) if "EDITORIAL BOARD · LUXE" in t]
        room_pg = next(i for i, t in enumerate(texts) if "Room board" in t and "Maroon & Gold Heritage" in t)
        for i, n in ((mini[0], "minimal"), (luxe[0], "luxe"), (room_pg, "room_page")):
            doc[i].get_pixmap(dpi=150).save(f"{OUT}/cycle8c_{'editorial_' if n != 'room_page' else ''}{n}.png")
        assert len(mini) == 1 and len(luxe) == 1
        assert "WABI-SABI" in texts[mini[0]] and "ROOMS USING THIS BOARD" in texts[mini[0]]
        assert "MAROON & GOLD HERITAGE" in texts[luxe[0]] and "regal, festive" in texts[luxe[0]] and mb["room"] in texts[luxe[0]]
        assert len(doc[mini[0]].get_images()) >= 4 and len(doc[luxe[0]].get_images()) >= 6
        assert len(doc[room_pg].get_images()) >= 5
        assert not any(w in "\n".join(texts) for w in ("budget", "supplier", "staff note", "cost price"))
        no_upscale(doc)
    finally:
        db.projects.delete_one({"id": f["id"]})


def test_no_board_fallback_to_style_editorial(C):
    f = fixture(C, "TEST P8C Fallback", "97" + SFX + "822", swaps=0, extra=False)
    try:
        doc = pdf_of(C, f["id"])
        texts = [p.get_text() for p in doc]
        d = db.projects.find_one({"id": f["id"]}, {"_id": 0})
        import json
        meta = json.loads(json.dumps(d, default=str).split('"template_meta": ')[1].split("}")[0] + "}")
        sid = d["selection"]["chosen"]["style_id"] if "selection" in d and "chosen" in d["selection"] else None
        st = db.indesign_styles.find_one({"id": sid} if sid else {"name": "Rice Paper"}, {"_id": 0, "editorial": 1, "name": 1})
        ed = db.boards.find_one({"code": st["editorial"]}, {"_id": 0, "name": 1})
        assert meta["fallback"] is True and meta["theme_board"] == ed["name"] and meta["editorial_pages"] == [st["editorial"]]
        assert any("ROOMS USING THIS BOARD" in t for t in texts)
        assert f"THE FLAT'S MOOD BOARD · {ed['name']}" in texts[1]
        no_upscale(doc)
        doc[0].get_pixmap(dpi=150).save(f"{OUT}/cycle8c_fallback_cover.png")
        doc[1].get_pixmap(dpi=150).save(f"{OUT}/cycle8c_fallback_inner.png")
    finally:
        db.projects.delete_one({"id": f["id"]})


def test_every_material_has_its_own_tile():
    for b in db.boards.find({"type": "editorial"}, {"_id": 0, "code": 1, "materials": 1, "images": 1}):
        tiles = {i["slot"]: i for i in b["images"] if i["kind"] == "tile"}
        for k, m in enumerate(b["materials"]):
            t = tiles.get(f"tile{k + 1}")
            assert t and t["caption"] == m, (b["code"], m)


def test_material_tiles_ready_and_approved():
    n = 0
    for b in db.boards.find({"type": "editorial"}, {"_id": 0, "materials": 1, "images": 1}):
        t = {i["slot"]: i for i in b["images"]}
        for k in range(len(b["materials"])):
            assert t[f"tile{k + 1}"]["status"] == "ready" and t[f"tile{k + 1}"]["approved"] is True
            n += 1
    assert n >= 24 * 6


def test_tidy_dry_run_lists_only_unreferenced():
    import tidy_orphans
    live = db.boards.find_one({"type": "editorial"}, {"_id": 0, "images": 1})["images"][0]["asset_id"]
    db.assets.insert_one({"id": "TEST-ORPHAN-8C", "source": "editorial", "source_key": "editorial/TEST/orphan", "variants": {}})
    try:
        ids = {a["id"] for a in tidy_orphans.orphans()}
        assert "TEST-ORPHAN-8C" in ids and live not in ids
        assert db.assets.find_one({"id": "TEST-ORPHAN-8C"})
    finally:
        db.assets.delete_one({"id": "TEST-ORPHAN-8C"})
    assert tidy_orphans.orphans() == []


def test_all_frozen_pdfs_unchanged():
    import hashlib
    from storage import get_object
    from test_vv_phase8a import walk
    vs = list(walk(list(db.projects.find({"archived": {"$ne": True}, "name": {"$not": {"$regex": "^(tscheck|uitest)"}}}, {"_id": 0}))))  # REL3: archived test families' files go with their fixture
    assert vs
    for v in vs:
        assert hashlib.sha256(get_object(v["pdf_path"])[0]).hexdigest() == v["pdf_hash"], v["ref"]
    print("frozen PDFs verified:", len(vs), "v1:", sum(v.get("template_version") == "v1" for v in vs))
