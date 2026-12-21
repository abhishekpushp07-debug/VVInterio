"""LIB1 (REQ-2423..2440): taxonomy read layer, inventory tag rules (metadata → CLIP → staff), coverage, search, Need a look with one-tap /
bulk filing and Undo. No CLIP, AI or outside calls: CLIP results are stubbed as stored dicts."""
import pytest
from conftest import client_for
from uitest_card1_fixture import db

import lib1  # noqa: E402 — after the fixture module loads the backend env
import taxonomy as tx  # noqa: E402

IDS = [f"uitest-lib1-{i}" for i in range(4)]


def test_taxonomy_maps_every_woa_aisle_and_board_names():
    assert tx.of("Sofas & Sectionals") == "sofa" and tx.of("Bed Frames") == "bed" and tx.of("Coffee table lamp") == "table_lamp"
    assert tx.of("Paper cloud pendant") == "pendant" and tx.of("Jute rug") == "rug" and tx.of("Framed line art") == "wall_art" and tx.of("Potted olive tree") == "planters"
    assert {g["group"] for g in tx.tree()} >= {"Furniture", "Lighting", "Soft goods", "Decor", "Surfaces", "Kitchen & bath"}
    fams = db.items.distinct("family_name")
    assert sum(1 for f in fams if tx.of(f)) >= len(fams) - 3  # every aisle bar 'Studio designs' / 'Balcony furniture'


def test_clip_decides_only_where_metadata_could_not():
    meta = {"kind": "product", "category": "sofa", "conf": 0.9, "title": "Linen sofa"}
    assert lib1.current({"meta": meta, "clip": {"kind": "product", "kind_p": 0.9, "category": "rug", "category_p": 0.95}})["category"] == "sofa"
    weak = {"kind": "product", "category": None, "conf": 0.0}
    got = lib1.current({"meta": weak, "clip": {"kind": "product", "kind_p": 0.8, "category": "pendant", "category_p": 0.78}})
    assert got["category"] == "pendant" and got["method"] == "clip" and lib1.filed(got)
    low = lib1.current({"meta": weak, "clip": {"kind": "product", "kind_p": 0.8, "category": "pendant", "category_p": 0.5}})
    assert not lib1.filed(low)  # below 0.6 → Need a look
    st = lib1.current({"meta": weak, "clip": {"category": "pendant", "category_p": 0.5}, "staff": {"kind": "product", "category": "rug", "conf": 1.0}})
    assert st["category"] == "rug" and st["method"] == "staff" and lib1.filed(st)


@pytest.fixture
def rows():
    a = db.assets.find_one({"source": "pictures/pixabay"}, {"_id": 0, "id": 1})["id"]
    db.lib1_inventory.delete_many({"id": {"$in": IDS}})
    for i, x in enumerate(IDS):
        m = {"kind": "product", "category": None, "conf": 0.0, "title": f"uitest lib1 thing {i}", "rooms": [], "tags": ["uitest"], "material": ["brass"]}
        db.lib1_inventory.insert_one({"id": x, "assets": [a], "owned": True, "sources": ["uitest"], "meta": m, **lib1.current({"meta": m}), "filed": False})
    yield
    db.lib1_inventory.delete_many({"id": {"$in": IDS}})
    db.lib1_audit.delete_many({"id": {"$in": IDS}})


def test_need_a_look_one_tap_bulk_and_undo(rows):
    o = client_for("owner@vvinterio.test")
    before = o.get("/lib1/coverage").json()
    assert before["line"].endswith("need a look") and before["need_a_look"] >= 4
    r = o.post("/lib1/set", json={"ids": IDS[:1], "category": "pendant"}).json()
    assert db.lib1_inventory.find_one({"id": IDS[0]})["filed"] is True and db.lib1_inventory.find_one({"id": IDS[0]})["method"] == "staff"
    b = o.post("/lib1/set", json={"ids": IDS[1:], "category": "rug"}).json()
    assert b["n"] == 3 and o.get("/lib1/coverage").json()["filed"] == before["filed"] + 4
    assert o.post("/lib1/undo", json={"batch": b["batch"]}).json()["undone"] == 3
    assert [db.lib1_inventory.find_one({"id": x})["filed"] for x in IDS] == [True, False, False, False]
    assert db.lib1_audit.count_documents({"batch": r["batch"]}) == 1
    assert o.post("/lib1/set", json={"ids": IDS[:1], "category": "nope"}).status_code == 400
    assert client_for("frontdesk@vvinterio.test").post("/lib1/set", json={"ids": IDS[:1], "category": "rug"}).status_code == 403


def test_search_by_category_material_and_words(rows):
    o = client_for("owner@vvinterio.test")
    o.post("/lib1/set", json={"ids": IDS[:2], "category": "pendant"})
    got = o.get("/lib1/search", params={"category": "Pendant", "material": "brass", "q": "uitest lib1"}).json()["items"]
    assert sorted(x["id"] for x in got) == sorted(IDS[:2]) and all(x["category_label"] == "Pendant" and x["sources"] == ["uitest"] for x in got)
    assert "price" not in str(got).lower()


def test_no_to_scale_sketch_reaches_a_family_surface():
    from fm2_helpers import OWNER_L, meet
    o = client_for("owner@vvinterio.test")
    m = meet(o)
    opts = [x for r in m["rooms"] for c in r["categories"] for x in c["options"]]
    assert opts and all(x["picture"] for x in opts)  # an option without a real picture is left out of Present / TV / WoA
    studio = o.get(f"/fit/layouts/{OWNER_L}").json()
    assert any(not x.get("picture") for r in studio["rooms"] for c in r["categories"] for x in c["options"])  # Studio keeps them (Staff only)


def test_board_item_thumbnails_follow_the_lib1_order():
    o = client_for("owner@vvinterio.test")
    a = [x["id"] for x in db.assets.find({"source": "pictures/pixabay"}, {"_id": 0, "id": 1}).limit(4)]
    code = "ULIB1"
    db.boards.delete_many({"code": code})
    db.boards.insert_one({"id": "uitest-lib1-board", "code": code, "name": "uitest LIB1 board", "test_only": True, "furniture": ["Uitest velvet sofa", "Jute rug"], "lighting": ["Paper cloud pendant", "Uitest clip-only lamp"]})
    db.lib1_board_pictures.insert_many([{"board": code, "name": "Uitest velvet sofa", "how": "board picture", "asset_id": a[0]},
                                        {"board": code, "name": "Uitest velvet sofa", "how": "board crop", "asset_id": a[1]},
                                        {"board": code, "name": "Paper cloud pendant", "how": "clip", "asset_id": a[2]},
                                        {"board": code, "name": "Uitest clip-only lamp", "how": "clip", "asset_id": a[2]}])
    db.roomplan_board_overrides.insert_one({"code": code, "name": "Jute rug", "pick": {"key": "x:1", "title": "Picked rug", "asset_id": a[3]}})
    try:
        d = {x["name"]: x for x in o.get(f"/lib1/boards/{code}/items").json()["items"]}
        assert d["Uitest velvet sofa"]["thumb"] == {"asset_id": a[1], "how": "board crop", "title": None} and d["Uitest velvet sofa"]["category"] == "sofa"
        assert d["Jute rug"]["thumb"]["how"] == "picked by staff" and d["Jute rug"]["rooms"]
        # agreed order (LIB1 + VB1): staff override → own board crop → precise title match → ai_lookalike → CLIP → named tile
        has_la = bool(db.vb1_lookalikes.find_one({"key": "paper cloud pendant", "ok": True}))
        assert d["Paper cloud pendant"]["thumb"]["how"] == ("ai_lookalike" if has_la else "clip") and d["Paper cloud pendant"]["group"] == "Lighting"  # a verified look-alike beats CLIP
        assert d["Uitest clip-only lamp"]["thumb"]["how"] == "clip"  # no look-alike → CLIP
        assert o.get("/lib1/boards/NOPE-X/items").status_code == 404
        t = o.get("/lib1/taxonomy").json()
        assert t["room_fit"]["bed"] and "Lighting" in [g["group"] for g in t["groups"]]
    finally:
        db.boards.delete_many({"code": code})
        db.lib1_board_pictures.delete_many({"board": code})
        db.roomplan_board_overrides.delete_many({"code": code})
        db.roomplan_board_map.delete_many({"code": code})


def test_paid_pass_never_runs_with_the_switch_off(monkeypatch):
    """Isolated from the shared Owner switch (other workers flip it in the full parallel run): this process sees the switch OFF."""
    import asyncio
    import lib1 as L
    import paid_ai
    from core import AppError

    async def off(name):
        return False
    monkeypatch.setattr(paid_ai, "is_on", off)
    loop = asyncio.new_event_loop()
    with pytest.raises(AppError) as e:
        loop.run_until_complete(L.ai_call(b"", "x"))
    loop.close()
    assert e.value.status == 423
