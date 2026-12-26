"""BOOK3 New design book (REQ-2850..2857): Owner switch (default OFF), the fixture book's structure, no amounts (PDF text), pictures
(heroes present, calm tile + Missing pictures), frozen-data equality, profile flow r(N+1) with older copies untouched, size / time, 0 paid AI.
Fixture: e1_tests/uitest_book3_fixture.py (memory/product/book3/fixture.json)."""
import asyncio
import copy
import json
import os
import re
import sys
import time

import fitz
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

SERIAL = "meet3"  # shares the MEET3 job flow with other modules
FX = json.load(open("/app/memory/product/book3/fixture.json"))
LEAK = re.compile(r"₹|\bprices?\b|\brates?\b|\bgst\b|\bmrp\b|\brs\.?\s?\d", re.I)
LOOP = asyncio.new_event_loop()


def run(coro):
    return LOOP.run_until_complete(coro)


@pytest.fixture(scope="module")
def d3():
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import design3
    return design3


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def v():
    return db.pre5_versions.find_one({"id": FX["version"]}, {"_id": 0})


@pytest.fixture(scope="module", autouse=True)
def no_ai():
    a0 = db.ai_calls.count_documents({"mock": {"$ne": True}})
    yield
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == a0


def leaks(pages):
    """Word matches in the text + letter-spaced eyebrows (compacted)."""
    return [(i + 1, m.group()) for i, t in enumerate(pages) for m in LEAK.finditer(t)] + \
        [(i + 1, m.group()) for i, t in enumerate(pages) for m in re.finditer(r"₹|price|gst|mrp", "".join(t.split()).lower())]


def text_of(data):
    doc = fitz.open(stream=data, filetype="pdf")
    return [pg.get_text() for pg in doc], doc


def test_switch_owner_only(o):
    was = o.get("/design3/settings").json()["new_design"]
    c = client_for("consultant@vvinterio.test")
    assert c.patch("/design3/settings", json={"new_design": not was}).status_code == 403
    assert o.get("/design3/settings").json()["new_design"] is was


def test_structure(d3, v):
    b = run(d3.compose(v))
    kinds = [p["kind"] for p in b["pages"]]
    assert kinds[:3] == ["d3_cover", "d3_contents", "d3_home"] and kinds[-1] == "d3_closing"
    for k in ("d3_room", "d3_items", "d3_jewels", "d3_colours", "d3_said"):
        assert k in kinds, k
    cv = b["pages"][0]
    assert cv["family"] and cv["place"] and cv["flat_type"] and cv["version"] == f"Version {v['n']}" and cv["date"] and cv["heroes"]
    home = b["pages"][2]
    assert all(r["ftin"] and r["metres"].endswith(" m") for r in home["rooms"]) and home["plan"]
    rooms = [p for p in b["pages"] if p["kind"] == "d3_room"]
    assert {p["title"] for p in rooms} >= set(FX["rooms"]) and all(p["heroes"] for p in rooms)
    room_assets = {sp["name"]: {i["asset_id"] for i in sp["looks"] + sp["picks"]} for sp in v["rich"]["heart"]["rooms"]}
    for p in rooms:  # a room's hero candidates are that room's own pictures (its gallery photo aside)
        if p["title"] in room_assets:
            assert p["heroes"][0] in room_assets[p["title"]], p["title"]
            sp = next(i for i in v["rich"]["heart"]["rooms"] if i["name"] == p["title"])
            assert p["look"] == (sp["looks"][0]["title"] if sp["looks"] else None)  # the room's own chosen look, else no line
    assert any(p["swatches"] for p in rooms) and any(p["materials"] for p in rooms) and any(p["notes"] for p in rooms)
    by_n = {p["n"]: p for p in b["pages"]}
    for e in b["pages"][1]["entries"]:  # contents page numbers point at their sections
        assert by_n[e["n"]].get("section") == e["title"]
    its = [i for p in b["pages"] if p["kind"] == "d3_items" for i in p["items"]]
    assert any(i.get("note") for i in its) and all(i["title"] and i["category"] for i in its)
    assert all(len(p["items"]) >= 2 for p in b["pages"] if p["kind"] == "d3_items" and "(continued)" in p["title"])  # no lonely last card
    said = " ".join(t for p in b["pages"] if p["kind"] == "d3_said" for col in p["cols"] for _, t in col)
    for s in ("Site measurement on Saturday", "Sage and ivory", "Family note 1", "Brass and cane accents"):
        assert s in said, s


def test_no_amounts_anywhere(d3, v):
    w = copy.deepcopy(v)
    x = w["rich"]
    x["notes"].append([x["heart"]["rooms"][0]["id"], ["Sofa price ₹ 45,000 + GST 18% at a special rate"]])
    x["remarks"].append("Budget Rs 3 lakh, MRP shown later")
    x["heart"]["rooms"][0]["looks"][0]["title"] = "Teak look — price on request"
    b = run(d3.compose(w))
    data, _ = run(d3.pdf(b))
    pages, _ = text_of(data)
    assert leaks(pages) == [], leaks(pages)[:10]


def test_pictures_and_missing_tile(d3, v):
    w = copy.deepcopy(v)
    sp = w["rich"]["plan"][0]
    sp["products"].append({"title": "Brass floor lamp", "category": "lighting", "label": "You chose ♥", "source": "hearted", "item_ref": "item:book3-nopic", "asset_id": None})
    b = run(d3.compose(w))
    assert any("Brass floor lamp" in m for m in b["missing_pictures"])
    data, missing = run(d3.pdf(b))
    assert any("Brass floor lamp" in m for m in missing)
    pages, doc = text_of(data)
    assert "picturetofollow" in "".join("".join(pages).split()).lower()
    assert "chosencolours&finishes" in "".join("".join(pages).split()).lower()  # flat colour items as chips, not big blocks
    for i, (pg, p) in enumerate(zip(doc, b["pages"])):
        assert pages[i].strip() or pg.get_images(), f"page {i + 1} is empty"
        if p["kind"] in ("d3_room", "d3_cover"):
            assert pg.get_images(), f"page {i + 1} ({p['kind']}) has no hero picture"
    import design3_pdf
    heroes = [p.get("hero") for p in b["pages"] if "heroes" in p]  # render() resolved them on this book
    assert all(heroes) and len(set(heroes)) == len(heroes)
    pics = design3_pdf.Pics(run(d3.paths(b)))
    pics.fetch({(a, "small") for a in heroes})
    hs = [design3_pdf.dhash(pics.get(a)) for a in heroes]
    assert all(bin(x ^ y).count("1") > 10 for i, x in enumerate(hs) for y in hs[i + 1:]), "a hero picture repeats"
    assert len(data) <= 25e6


def test_frozen_only(d3, v):
    b1 = run(d3.compose(v))
    row = {"id": "book3frz01", "family_id": FX["family"], "unit_id": FX["unit"], "key": "picture:book3-later", "kind": "picture", "title": "Added after confirm",
           "asset_id": None, "img": None, "room_id": b1 and v["rich"]["heart"]["rooms"][0]["id"], "room": "Living room", "at": "2026-12-30T00:00:00+00:00", "by": "uitest"}
    db.card1_selections.insert_one(dict(row))
    db.sum_notes.update_one({"family_id": FX["family"], "unit_id": FX["unit"], "key": "remarks"}, {"$push": {"points": "Added after confirm"}})
    try:
        b2 = run(d3.compose(v))
    finally:
        db.card1_selections.delete_one({"id": "book3frz01"})
        db.sum_notes.update_one({"family_id": FX["family"], "unit_id": FX["unit"], "key": "remarks"}, {"$pull": {"points": "Added after confirm"}})
    assert b1 == b2 and "Added after confirm" not in json.dumps(b2)


def test_older_version_without_snapshot_is_marked(d3, v):
    w = {**copy.deepcopy(v), "rich": None}
    b = run(d3.compose(w))
    assert b.get("footer_note") == "Built from current choices" and b["total"] > 5


def test_profile_flow_new_design_keeps_older_copies(o):
    fid, vid = FX["family"], FX["version"]
    before = {p["rev"]: p["sha256"] for p in db.pre5_versions.find_one({"id": vid})["pdfs"]}
    was = o.get("/design3/settings").json()["new_design"]
    assert o.patch("/design3/settings", json={"new_design": True}).status_code == 200
    try:
        t = time.perf_counter()
        assert o.post(f"/meet3/families/{fid}/versions/{vid}/pdf").status_code == 200
        while True:
            row = next(x for x in o.get(f"/meet3/families/{fid}/confirmed").json()["rows"] if x["id"] == vid)
            if row["pdf"] != "making":
                break
            assert time.perf_counter() - t < 90
            time.sleep(1)
        took = time.perf_counter() - t
    finally:
        o.patch("/design3/settings", json={"new_design": was})
    assert row["pdf"] == "ready" and took < 90
    last = row["revisions"][-1]
    assert last["design"] == "new" and last["rev"] == max(before or {0: 0}) + 1
    after = {p["rev"]: p["sha256"] for p in db.pre5_versions.find_one({"id": vid})["pdfs"]}
    assert {k: after[k] for k in before} == before  # older copies untouched
    data = o.get(f"/meet3/families/{fid}/versions/{vid}/pdf/{last['rev']}", timeout=120).content
    assert data[:4] == b"%PDF" and len(data) <= 25e6
    pages, _ = text_of(data)
    assert "In this book" in pages[1] and not leaks(pages)
    print(f"new design r{last['rev']}: {took:.1f} s, {len(data) / 1e6:.1f} MB, {len(pages)} pages")


def test_front_desk_cannot_make():
    fd = client_for("frontdesk@vvinterio.test")
    assert fd.post(f"/meet3/families/{FX['family']}/versions/{FX['version']}/pdf").status_code == 403
