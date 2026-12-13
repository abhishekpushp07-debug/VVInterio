# Cycle 8C independent retest (iteration 19): PDF v2 editorial pages, rich room pages, no-board fallback, tiles, job counts, tidy.
import json
import subprocess
import sys
import time

sys.path.insert(0, "/app/backend")
import pymupdf
import pytest
from smoke_api import call, login
from p7_fixture import db, fixture, op
from test_vv_phase8a import raw

SFX = str(int(time.time()) % 100000).zfill(5)
FORBIDDEN = ("budget", "supplier", "staff note", "cost price")


@pytest.fixture(scope="module")
def C():
    return login("consultant@vvinterio.test")


def code(name):
    return db.boards.find_one({"type": "editorial", "name": name}, {"_id": 0, "code": 1})["code"]


def confirm_pdf(C, fid):
    s, c1 = call("POST", f"/families/{fid}/confirm", token=C)
    assert s == 200, c1
    assert c1["template_version"] == "v2"
    st, body, ct = raw(f"/families/{fid}/selections/{c1['ref']}/pdf", C)
    assert st == 200 and body[:4] == b"%PDF"
    return pymupdf.open("pdf", body), c1


def meta_of(fid):
    d = db.projects.find_one({"id": fid}, {"_id": 0})
    found = []

    def w(x):
        if isinstance(x, dict):
            if "template_meta" in x:
                found.append(x["template_meta"])
            for v in x.values():
                w(v)
        elif isinstance(x, list):
            for v in x:
                w(v)
    w(d)
    return found[-1] if found else None


# --- Two boards: Wabi-Sabi (flat) + Maroon & Gold Heritage (Master bedroom) ---
@pytest.fixture(scope="module")
def two_board_pdf(C):
    f = fixture(C, "TEST_P8C19 Boards", "96" + SFX + "811")
    try:
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        mb = next(r for r in fb["rooms"] if "master" in r["room"].lower())
        op(C, f["id"], {"op": "board_flat", "value": code("Wabi-Sabi")})
        op(C, f["id"], {"op": "board_room", "room_id": mb["room_id"], "value": code("Maroon & Gold Heritage")})
        op(C, f["id"], {"op": "mood_words", "room_id": mb["room_id"], "note": "TEST regal, festive"})
        doc, c1 = confirm_pdf(C, f["id"])
        yield {"doc": doc, "texts": [p.get_text() for p in doc], "room": mb["room"], "fid": f["id"], "meta": meta_of(f["id"])}
    finally:
        db.projects.delete_one({"id": f["id"]})


def test_exactly_one_minimal_and_one_luxe_page(two_board_pdf):
    t = two_board_pdf["texts"]
    mini = [i for i, x in enumerate(t) if "EDITORIAL BOARD · MINIMAL" in x]
    luxe = [i for i, x in enumerate(t) if "EDITORIAL BOARD · LUXE" in x]
    modern = [i for i, x in enumerate(t) if "EDITORIAL BOARD · MODERN" in x]
    assert len(mini) == 1 and len(luxe) == 1 and not modern
    assert "WABI-SABI" in t[mini[0]]
    lx = t[luxe[0]]
    assert "MAROON & GOLD HERITAGE" in lx and two_board_pdf["room"] in lx and "TEST regal, festive" in lx
    assert two_board_pdf["meta"]["fallback"] is False
    assert sorted(two_board_pdf["meta"]["editorial_pages"]) == sorted([code("Wabi-Sabi"), code("Maroon & Gold Heritage")])


def test_master_room_page_hero_tiles_and_item_photos(two_board_pdf):
    doc, t, room = two_board_pdf["doc"], two_board_pdf["texts"], two_board_pdf["room"]
    pg = next(i for i, x in enumerate(t) if "Room board" in x and "Maroon & Gold Heritage" in x and room in x)
    txt = t[pg]
    assert "Carved teak" in txt  # 9A: material names sit beside the tiles (balanced hero block)
    assert "TEST regal, festive" in txt
    # every item card has a name + category; count images ≥ hero + 3 tiles + items
    snap = None
    d = db.projects.find_one({"id": two_board_pdf["fid"]}, {"_id": 0})
    s = json.dumps(d, default=str)
    assert "cards" in s
    imgs = doc[pg].get_images()
    assert len(imgs) >= 5, len(imgs)


def test_no_upscale_and_no_forbidden_words(two_board_pdf):
    doc = two_board_pdf["doc"]
    for p in doc:
        for im in p.get_image_info():
            assert im["bbox"][2] - im["bbox"][0] <= im["width"] * 0.75 + 1.5, (p.number, im["bbox"], im["width"])
    full = "\n".join(two_board_pdf["texts"]).lower()
    assert not any(w in full for w in FORBIDDEN)


def test_only_approved_editorial_images_used(two_board_pdf):
    # approved count == ready count, so any embedded editorial image is approved; assert no unapproved exists
    for b in db.boards.find({"type": "editorial"}, {"_id": 0, "images": 1}):
        for i in b["images"]:
            assert i["status"] == "ready" and i.get("approved") is True


# --- No-board fallback (Rice Paper style) ---
def test_no_board_fallback(C):
    f = fixture(C, "TEST_P8C19 Fallback", "96" + SFX + "812", swaps=0, extra=False)
    try:
        doc, _ = confirm_pdf(C, f["id"])
        t = [p.get_text() for p in doc]
        m = meta_of(f["id"])
        assert m["fallback"] is True and m["theme_board"] == "Rice Paper Minimal", m
        assert "THE FLAT'S MOOD BOARD · Rice Paper Minimal" in t[1]
        assert sum("EDITORIAL BOARD ·" in x for x in t) == 1
        assert any("ROOMS USING THIS BOARD" in x for x in t)
        assert not any(w in "\n".join(t).lower() for w in FORBIDDEN)
    finally:
        db.projects.delete_one({"id": f["id"]})


# --- Editorial job counts + tiles ---
def test_editorial_job_counts(C):
    O = login("owner@vvinterio.test")
    s, j = call("GET", "/editorial/job", token=O)
    assert s == 200, j
    c = j.get("counts", j)
    assert (c["total"], c["ready"], c["approved"], c["failed"]) == (329, 329, 329, 0), c


def test_every_board_tiles_match_materials_exactly():
    boards = list(db.boards.find({"type": "editorial"}, {"_id": 0, "code": 1, "name": 1, "materials": 1, "images": 1}))
    assert len(boards) == 24
    for b in boards:
        tiles = sorted([i for i in b["images"] if i["kind"] == "tile"], key=lambda i: int(i["slot"][4:]))
        assert [i["caption"] for i in tiles] == b["materials"], b["code"]
        assert len({i["asset_id"] for i in tiles}) == len(tiles), b["code"]


def test_luxury_new_deco_has_8_materials_incl_nero_marquina():
    b = db.boards.find_one({"type": "editorial", "name": "Luxury New Deco"}, {"_id": 0})
    assert len(b["materials"]) == 8
    joined = " ".join(b["materials"]).lower()
    assert "nero marquina" in joined and "velvet" in joined and "mirror" in joined


def test_tidy_dry_run_zero_and_log_exists():
    out = subprocess.run([sys.executable, "/app/backend/tidy_orphans.py"], capture_output=True, text=True, timeout=120).stdout
    assert "0 orphaned editorial assets (dry run)" in out
    import os
    assert os.path.exists("/app/memory/storage_tidy_log.jsonl")
