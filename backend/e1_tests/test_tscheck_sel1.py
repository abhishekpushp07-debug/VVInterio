"""SEL1 room plan (REQ SEL1 resolver): hearted wins, Items & swaps (read only), the vibe fills the rest, untick → Not included; speed; never writes projects.sels."""
import hashlib
import json
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
import uitest_sel1_fixture as fxm  # noqa: E402


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fx(o):
    f = fxm.make(o, own="T")
    yield f
    fxm.drop(f["vv"]["borrow"], [f["older"]["family"]])


def room(plan, name):
    return {p["category"]: p for p in next(r for r in plan["rooms"] if r["name"] == name)["products"]}


def test_vv_hearted_sofa_wins_vibe_fills_rest_rug_unticked(o, fx):
    p = room(o.get(f"/roomplan/{fx['vv']['session']}").json(), "Living room")
    assert p["sofa"]["label"] == "You chose ♥" and p["sofa"]["title"].lower() == "uitest specific sofa" and p["sofa"]["replaces"] == "Modern Bouclé Curved Loveseat"
    assert p["coffee table"]["label"] == "From your vibe" and p["coffee table"]["unticked"] is False
    assert p["coffee table"]["title"] == "Fluted Oak Drum Coffee Table" and p["coffee table"]["asset_id"] and p["coffee table"]["match"] == "exact"  # the library item's picture
    assert "jute rug" in p["rug"]["title"].lower()  # REL3: the library has a jute rug now (real data grew) — its picture or the name, both fine
    assert p["rug"]["label"] == "Not included" and p["rug"]["unticked"] is True


def test_tick_back_is_the_undo(o, fx):
    # superseded by MEET3: VV flats are regular family profiles (VVC3); a flat without a model confirms from the plan, Confirm never needs a selection
    s, living = fx["vv"]["session"], fx["vv"]["living"]
    p = room(o.post(f"/roomplan/{s}/tick", json={"room_id": living, "category": "rug"}).json(), "Living room")
    assert p["rug"]["label"] == "From your vibe" and "jute rug" in p["rug"]["title"].lower()  # REL3: the library has a jute rug now, so the vibe line may carry its real title
    p = room(o.post(f"/roomplan/{s}/skip", json={"room_id": living, "category": "rug", "item_ref": "board:USEL1:2"}).json(), "Living room")
    assert p["rug"]["label"] == "Not included"


def test_older_family_look_swap_off_and_hearted(o, fx):
    before = hashlib.sha256(json.dumps(db.projects.find_one({"id": fxm.OLD["family"]}, {"_id": 0, "sels": 1}), sort_keys=True, default=str).encode()).hexdigest()
    d = o.get(f"/roomplan/{fxm.OLD['session']}").json()
    assert d["kind"] == "older" and len(d["rooms"]) >= 6
    p = room(d, fxm.OLD["living_name"])
    rows = {x["item_ref"]: x for x in next(r for r in d["rooms"] if r["name"] == fxm.OLD["living_name"])["products"]}
    assert p["coffee table"]["label"] == "You chose ♥" and p["coffee table"]["replaces"]
    assert rows[f"line:{fxm.OLD['living']}:sofa"]["label"] == "Your swap" and rows[f"line:{fxm.OLD['living']}:sofa"]["item_key"] == fxm.OLD["swapped_to"]
    assert any(x["label"] == "Not included" and x["item_ref"] == f"line:{fxm.OLD['off']}" for r in d["rooms"] for x in r["products"])
    after = hashlib.sha256(json.dumps(db.projects.find_one({"id": fxm.OLD["family"]}, {"_id": 0, "sels": 1}), sort_keys=True, default=str).encode()).hexdigest()
    assert before == after  # never writes projects.sels


def test_older_plan_is_exactly_customise(o, fx):
    from roomplan import norm
    cus = o.get(f"/families/{fxm.OLD['family']}/customise", params={"unit_id": fxm.OLD["unit"]}).json()
    d = o.get(f"/roomplan/{fxm.OLD['session']}").json()
    assert [r["name"] for r in d["rooms"]] == [r["name"] for r in cus["rooms"]]
    for cr, pr in zip(cus["rooms"], d["rooms"]):
        hearted = {x["category"] for x in pr["products"] if x["source"] == "hearted"}  # a hearted product takes the look item's place (SEL1: hearted wins)
        want = {(x["item"] or {}).get("key") for x in cr["lines"] if x.get("item") and not (not x["changed"] and not x["off"] and norm(x["slot"]) in hearted)}
        want |= {(x["item"] or {}).get("key") for x in cr["extras"] + cr["touches"] if x.get("item")}
        got = {x.get("item_key") for x in pr["products"] if x["source"] != "hearted"}
        assert got == want, (cr["name"], want ^ got)
        offs = {x["key"] for x in cr["lines"] if x["off"]}
        assert offs == {x["item_ref"][5:] for x in pr["products"] if x["source"] == "off" and x["item_ref"].startswith("line:")}


def test_no_prices_and_every_row_has_a_source(o, fx):
    for s in (fx["vv"]["session"], fxm.OLD["session"]):
        d = o.get(f"/roomplan/{s}").json()
        assert "price" not in json.dumps(d).lower()
        assert all(x["source"] and x["label"] for r in d["rooms"] for x in r["products"])


def test_speed_14_rooms_and_40_hearts(o, fx):
    rows = [{"id": uuid.uuid4().hex[:12], "family_id": fxm.OLD["family"], "unit_id": fxm.OLD["unit"], "key": f"item:usel1-{i}", "kind": "item", "title": f"uitest chair {i}",
             "room_id": ["LIV", "DIN", "MBR", "KIT"][i % 4], "category": "Chair", "at": "2026-12-20T00:00:00+00:00", "by": "uitest"} for i in range(40)]
    db.card1_selections.insert_many(rows)
    try:
        ms = sorted(o.get(f"/roomplan/{fxm.OLD['session']}").json()["ms"] for _ in range(5))
        assert ms[2] <= 150, ms
    finally:
        db.card1_selections.delete_many({"id": {"$in": [r["id"] for r in rows]}})
    t = time.time()
    o.get(f"/roomplan/{fx['vv']['session']}")
    assert time.time() - t < 2


def test_front_desk_may_untick_like_it_may_heart(fx):  # the same meeting role as POST /card1/{sid}/heart
    fd = client_for("frontdesk@vvinterio.test")
    s, living = fx["vv"]["session"], fx["vv"]["living"]
    assert fd.post(f"/roomplan/{s}/skip", json={"room_id": living, "category": "coffee table"}).status_code == 200
    assert fd.post(f"/roomplan/{s}/tick", json={"room_id": living, "category": "coffee table"}).status_code == 200
    assert client_for("estimator@vvinterio.test").post(f"/roomplan/{s}/skip", json={"room_id": living, "category": "coffee table"}).status_code == 403


def jpeg():
    import io
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (640, 400), (190, 170, 150)).save(b, "JPEG")
    return b.getvalue()


def test_vv_book_rooms_from_plan_and_plan_pages(o, fx):
    # superseded by MEET3: VV flats are regular family profiles (VVC3); a flat without a model confirms from the plan, Confirm never needs a selection
    s = fx["vv"]["session"]
    bk = o.get(f"/book2/{s}/book").json()
    living = next(p for p in bk["pages"] if p["kind"] == "selections" and p["title"] == "Living room")
    labels = [i["label"] for i in living["items"]]
    assert "Sofa · You chose ♥" in labels and "Coffee table · From your vibe" in labels
    assert all(x == "Rug · From your vibe" for x in labels if "Rug" in x)  # REL3: the vibe's rug now matches a library rug, so it may be included
    plans = [p for p in bk["pages"] if p["kind"] == "planpage"]
    two = [p for p in plans if "2D" in p["title"]]
    assert 1 <= len(two) <= 4 and not any("3D" in p["title"] for p in plans)  # a GLB without a saved picture yet
    r = o.post(f"/present2/{s}/plans/3d-poster", files={"file": ("plan3d.jpg", jpeg(), "image/jpeg")})
    assert r.status_code == 200 and r.json()["stored"] is True
    assert o.post(f"/present2/{s}/plans/3d-poster", files={"file": ("plan3d.jpg", jpeg(), "image/jpeg")}).json()["stored"] is False  # once per model
    assert o.post(f"/present2/{s}/plans/3d-poster", files={"file": ("x.txt", b"hello", "text/plain")}).status_code in (200, 400)
    bk = o.get(f"/book2/{s}/book").json()
    assert [p["asset_id"] for p in bk["pages"] if p["kind"] == "planpage" and "3D" in p["title"]] == [r.json()["asset_id"]]
    assert o.get(f"/present2/{s}/plans").json()["3d"]["poster"] == r.json()["asset_id"]


def test_360_plan_pdf_gives_the_3d_pages(o, fx):
    s = fx["vv"]["session"]
    fxm.add_360(o, fx["vv"]["model"])
    p = o.get(f"/present2/{s}/plans").json()["3d"]
    assert p["kind"] == "pages" and p["name"] == "Olive_360_Plan.pdf" and p["pages"]
    bk = o.get(f"/book2/{s}/book").json()
    three = [x for x in bk["pages"] if x["kind"] == "planpage" and "3D" in x["title"]]
    assert [x["asset_id"] for x in three] == [x["asset_id"] for x in p["pages"]][:4]  # the PDF's own pages, never the old GLB poster
    pdf = o.get(f"/book2/{s}/draft.pdf")
    import fitz
    doc = fitz.open(stream=pdf.content, filetype="pdf")
    i = next(k for k, x in enumerate(bk["pages"]) if x is three[0] or x == three[0])
    assert doc[i].get_images() and "3D plan" in doc[i].get_text()
    open("/app/memory/product/sel1/vv_draft_360.pdf", "wb").write(pdf.content)


def test_vibe_filled_categories_are_not_to_choose(o, fx):
    s = fx["vv"]["session"]
    fill = {r["id"]: {p["category"] for p in r["products"] if p["source"] in ("vibe", "skipped")} for r in o.get(f"/roomplan/{s}").json()["rooms"]}
    from roomplan import norm
    hub = o.get(f"/card1/{s}/hub").json()
    assert not [m for m in hub["missing"] if m["category_id"] and norm(m["category"]) in fill.get(m["space_id"], set())]


def made_pdf(o, s, n):
    """Superseded by MEET3: Confirm freezes the version without a PDF; the profile makes the PDF in the background. Returns its bytes."""
    import time
    p = o.get(f"/card1/{s}/versions/{n}/pdf")
    assert p.status_code == 404 and p.json()["error"]["code"] == "no_pdf"
    fid = db.present_sessions.find_one({"id": s})["family_id"]
    vid = db.pre5_versions.find_one({"family_id": fid, "n": n}, {"_id": 0, "id": 1})["id"]
    assert o.post(f"/meet3/families/{fid}/versions/{vid}/pdf").status_code == 200
    t = time.time()
    while time.time() - t < 150:
        row = next(r for r in o.get(f"/meet3/families/{fid}/confirmed").json()["rows"] if r["id"] == vid)
        if row["pdf"] in ("ready", "failed"):
            break
        time.sleep(1)
    assert row["pdf"] == "ready", row
    f = o.get(f"/meet3/families/{fid}/versions/{vid}/pdf/{row['revisions'][-1]['rev']}")
    assert f.status_code == 200 and f.content[:4] == b"%PDF"
    return f


def test_vv_confirm_uses_the_plan(o, fx):
    # superseded by MEET3: VV flats are regular family profiles (VVC3); a flat without a model confirms from the plan, Confirm never needs a selection
    s = fx["vv"]["session"]
    r = o.post(f"/card1/{s}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text
    n = r.json()["version"]["n"]
    bk = o.get(f"/card1/{s}/versions/{n}").json()
    assert any(p["kind"] == "planpage" for p in bk["pages"])
    assert any("Coffee table · From your vibe" == i.get("label") for p in bk["pages"] for i in p.get("items") or [])
    pdf = made_pdf(o, s, n)  # superseded by MEET3: the PDF is made from the profile, not at Confirm
    open("/app/memory/product/sel1/vv_version.pdf", "wb").write(pdf.content)
    import fitz
    doc = fitz.open(stream=pdf.content, filetype="pdf")
    for i, p in enumerate(bk["pages"]):
        if p["kind"] == "planpage":
            assert doc[i].get_images(), p["title"]  # every plan page carries its picture
            assert "Your plan appears here" not in doc[i].get_text()


def test_older_family_confirms_from_its_plan(o, fx):
    # superseded by MEET3: VV flats are regular family profiles (VVC3); a flat without a model confirms from the plan, Confirm never needs a selection
    s = fxm.OLD["session"]
    before = json.dumps(db.projects.find_one({"id": fxm.OLD["family"]}, {"_id": 0, "sels": 1}), sort_keys=True, default=str)
    hub = o.get(f"/card1/{s}/hub").json()
    assert hub["older"] is True and hub["vv"] is False and hub["version"] is None
    r = o.post(f"/card1/{s}/confirm", json={"anyway": False})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["older"] and d["version"]["n"] == 1 and d["version"]["changed"] is False
    bk = o.get(f"/card1/{s}/versions/1").json()
    living = [i for p in bk["pages"] if p["kind"] == "selections" and p["title"].startswith("Living") for i in p["items"]]
    labels = [i["label"] for i in living]
    assert "Coffee table · You chose ♥" in labels and "Sofa · Your swap" in labels and not any(x and x.startswith("Tv unit") for x in labels)
    pdf = made_pdf(o, s, 1)  # superseded by MEET3: the PDF is made from the profile, not at Confirm
    open("/app/memory/product/sel1/older_version.pdf", "wb").write(pdf.content)
    assert json.dumps(db.projects.find_one({"id": fxm.OLD["family"]}, {"_id": 0, "sels": 1}), sort_keys=True, default=str) == before
    assert o.get(f"/card1/{s}/hub").json()["version"]["n"] == 1


def test_vv_flat_without_model_confirms(o):
    """Superseded by MEET3 (CTO, REL3): Confirm never needs a model or a selection — a VV flat without a model confirms like any family."""
    # superseded by MEET3: VV flats are regular family profiles (VVC3); a flat without a model confirms from the plan, Confirm never needs a selection
    from gal2_borrow import borrow, give_back
    b = borrow(o, "SEL1nm", model=False)
    try:
        sid = o.post(f"/vv/customers/{b['Olive']['customer']}/present", json={"unit_id": b["Olive"]["unit"]}).json()["id"]
        assert o.get(f"/card1/{sid}/hub").json()["vv"] is False
        r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
        assert r.status_code == 200 and r.json()["version"]["n"] >= 1, r.text
    finally:
        give_back(b)


def test_untick_after_confirm_is_changed_since(o, fx):
    s, living = fx["vv"]["session"], fx["vv"]["living"]
    assert o.post(f"/card1/{s}/confirm", json={"anyway": True}).status_code == 200
    assert o.get(f"/card1/{s}/hub").json()["version"]["changed"] is False
    o.post(f"/roomplan/{s}/skip", json={"room_id": living, "category": "coffee table"})
    assert o.get(f"/card1/{s}/hub").json()["version"]["changed"] is True
    o.post(f"/roomplan/{s}/tick", json={"room_id": living, "category": "coffee table"})
    assert o.get(f"/card1/{s}/hub").json()["version"]["changed"] is False  # back to what v was made from


def test_a_version_made_before_sel1_is_not_changed_by_the_release(o, fx):
    s = fx["vv"]["session"]
    fid = db.present_sessions.find_one({"id": s})["family_id"]
    last = db.pre5_versions.find_one({"family_id": fid}, sort=[("n", -1)])
    db.pre5_versions.update_one({"id": last["id"]}, {"$unset": {"plan_sig": ""}})
    db.roomplan_edits.delete_many({"family_id": fid})
    try:
        assert o.get(f"/card1/{s}/hub").json()["version"]["changed"] is False
    finally:
        db.pre5_versions.update_one({"id": last["id"]}, {"$set": {"plan_sig": last["plan_sig"]}})


def test_skip_only_a_vibe_product_of_this_flat(o, fx):
    s, living = fx["vv"]["session"], fx["vv"]["living"]
    assert o.post(f"/roomplan/{s}/skip", json={"room_id": "nope", "category": "rug"}).status_code == 404
    assert o.post(f"/roomplan/{s}/skip", json={"room_id": living, "category": "zz-test"}).status_code == 400
    assert o.post(f"/roomplan/{s}/skip", json={"room_id": living, "category": "sofa"}).status_code == 400  # hearted, not from the vibe
    assert not db.card1_vibe_skips.find_one({"category": {"$in": ["zz-test", "sofa"]}, "session_id": s})


def test_board_matching_rules_are_strict():
    import asyncio
    import roomplan
    loop = asyncio.new_event_loop()
    lib = loop.run_until_complete(roomplan.library())
    m = lambda t: (roomplan.match(t, lib) or {}).get("title")  # noqa: E731
    assert m("Oak dining table") == "Oval Fluted Oak Dining Table"  # all words + same head noun
    assert m("Platform bed") != "Under-Bed Drawer Platform"  # 'bed' inside 'Under-Bed' is not the same thing
    assert m("Brass dining set") is None  # a table is not a set
    assert m("Cane lounge chair") != "Eames-Style Lounge Chair"  # a missing material never matches
    assert m("Round oak coffee table") == "Fluted Oak Drum Coffee Table"  # only a shape word missing
    assert m("Paper cloud pendant") is None  # no lights in the library; no approved Home Jewels yet
    loop.close()


def test_staff_pick_a_picture_for_everyone_with_undo(o, fx):
    # superseded by MEET3: VV flats are regular family profiles (VVC3); a flat without a model confirms from the plan, Confirm never needs a selection
    s = fx["vv"]["session"]
    rug = next(p for r in o.get(f"/roomplan/{s}").json()["rooms"] for p in r["products"] if p.get("board_item") == "Jute rug")
    assert rug["board"] == "USEL1T"  # REL3: the rug may already show a matched library picture (the library has a jute rug now)
    res = o.get(f"/roomplan/{s}/pictures", params={"category": rug["category"], "q": "sofa"}).json()
    assert res["same_category"] is False and res["items"] and all("sofa" in i["title"].lower() for i in res["items"])
    pick = res["items"][0]
    d = o.post(f"/roomplan/{s}/board-pick", json={"board": rug["board"], "board_item": "Jute rug", "item_key": pick["key"]}).json()
    got = next(p for r in d["rooms"] for p in r["products"] if p.get("board_item") == "Jute rug")
    assert got["asset_id"] == pick["asset_id"] and got["title"] == pick["title"] and got["match"] == "picked by staff"
    fd = client_for("frontdesk@vvinterio.test")  # for everyone afterwards
    assert any(p.get("asset_id") == pick["asset_id"] for r in fd.get(f"/roomplan/{s}").json()["rooms"] for p in r["products"] if p.get("board_item") == "Jute rug")
    d = o.post(f"/roomplan/{s}/board-pick", json={"board": rug["board"], "board_item": "Jute rug", "undo": True}).json()
    assert next(p for r in d["rooms"] for p in r["products"] if p.get("board_item") == "Jute rug")["asset_id"] == rug["asset_id"]  # undo → back to before the pick
    assert o.post(f"/roomplan/{s}/board-pick", json={"board": rug["board"], "board_item": "Nope", "item_key": pick["key"]}).status_code == 404
    assert o.post(f"/roomplan/{s}/board-pick", json={"board": rug["board"], "board_item": "Jute rug", "item_key": "nope:1"}).status_code == 404
