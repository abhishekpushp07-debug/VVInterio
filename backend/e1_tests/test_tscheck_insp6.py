"""INSP6 API: the False ceiling swap (ON trades the Inspirational and WoA False ceiling cards, OFF is today's output byte for byte, Owner-only),
hearts on a swapped card stay linked; WoA aisles + chips main items first; friendly category names in the room plan (display only).
Exact-ID SEL1 meeting (read only) + a borrowed flat (dropped after). 0 paid calls."""
import asyncio
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

SID = json.load(open("/app/memory/product/sel1/fixture.json"))["vv"]["session"]
MAIN = ["sofa", "tv", "bed", "headboard", "ceiling", "kitchen", "wardrobe", "dining", "pooja", "study", "crockery", "shoe"]


@pytest.fixture(scope="module")
def o():
    c = client_for("owner@vvinterio.test")
    was = c.get("/insp6/settings").json()["fc_swap"]
    yield c
    c.patch("/insp6/settings", json={"fc_swap": was})


def fc(o, sid, tab):
    d = o.get(f"/card1/{sid}/{tab}").json()
    g = next(x for x in d["groups"] if "ceiling" in x["name"].lower())
    return g["count"], [c["key"] for c in o.get(f"/card1/{sid}/{tab}", params={"group": g["id"]}).json()["groups"][[x["id"] for x in d["groups"]].index(g["id"])]["cards"]]


def test_swap_on_trades_off_restores(o):
    assert o.patch("/insp6/settings", json={"fc_swap": False}).status_code == 200
    insp_off, woa_off = fc(o, SID, "inspirational"), fc(o, SID, "woa")
    o.patch("/insp6/settings", json={"fc_swap": True})
    insp_on, woa_on = fc(o, SID, "inspirational"), fc(o, SID, "woa")
    assert insp_on == woa_off and woa_on == insp_off and insp_off != woa_off
    assert client_for("consultant@vvinterio.test").patch("/insp6/settings", json={"fc_swap": False}).status_code == 403


def test_off_is_byte_identical_to_today(o):
    sys.path.insert(0, "/app/backend")
    import pre4

    async def go():
        o.patch("/insp6/settings", json={"fc_swap": False})
        now = {t: json.dumps(await pre4.build(t, SID), sort_keys=True, default=str) for t in ("inspirational", "woa")}
        real = pre4.shown_cards
        pre4.shown_cards = pre4.ranked  # today's code path (no swap)
        try:
            today = {"inspirational": json.dumps(await pre4.build("inspirational", SID), sort_keys=True, default=str)}
            fc_today = [g for g in (await pre4.build("woa", SID))["groups"] if "ceiling" in g["name"].lower()]
        finally:
            pre4.shown_cards = real
        assert now["inspirational"] == today["inspirational"]
        assert [g for g in json.loads(now["woa"])["groups"] if "ceiling" in g["name"].lower()] == json.loads(json.dumps(fc_today, default=str))
    asyncio.run(go())


def test_woa_main_items_first(o):
    d = o.get(f"/card1/{SID}/woa").json()
    rank = lambda n: next((i for i, w in enumerate(MAIN) if w in n.lower()), len(MAIN))  # noqa: E731
    r = [rank(c["name"]) for c in d["categories"]]
    assert r == sorted(r) or r[:r.index(len(MAIN))] == sorted(r[:r.index(len(MAIN))])
    assert "sofa" in d["categories"][0]["name"].lower() and [g["id"] for g in d["groups"]] == [c["id"] for c in d["categories"] if c["id"] in {g["id"] for g in d["groups"]}]
    print("order", [c["name"] for c in d["categories"]][:14])


def test_heart_on_swapped_card_and_friendly_labels(o):
    f = fxm.flat(o, "INSP6")
    try:
        sid = f["session"]
        o.patch("/insp6/settings", json={"fc_swap": True})
        d = o.get(f"/card1/{sid}/inspirational").json()
        g = next(x for x in d["groups"] if "ceiling" in x["name"].lower())
        g = next(x for x in o.get(f"/card1/{sid}/inspirational", params={"group": g["id"]}).json()["groups"] if x["id"] == g["id"])  # CONT1: the AI block leads the aisle (iter 167)
        c = next(x for x in g["cards"] if x["key"].startswith("item:"))  # a WoA false ceiling now shown in Inspirational
        r = o.post(f"/card1/{sid}/heart", json={"key": c["key"], "kind": c["kind"], "title": c["title"], "asset_id": c.get("asset_id"), "source": c.get("source"), "rooms": [f["rooms"]["Living room"]]})
        assert r.status_code == 200 and c["key"] in r.json()["hearts"], r.text[:200]
        o.patch("/insp6/settings", json={"fc_swap": False})
        assert c["key"] in o.get(f"/card1/{sid}/woa").json()["hearts"]  # same key in its own tab: the heart stays linked
        every = {v["code"]: v for v in o.get("/vb1/boards").json()["every"]}
        ds = every["LUX-22"]
        o.post(f"/card1/{sid}/heart", json={"key": "board:LUX-22", "kind": "board", "title": ds["title"], "asset_id": ds["asset_id"], "rooms": [f["rooms"]["Living room"]],
                                            "look": True, "source": "Vibe Board", "planner": "vb1"})
        liv = next(r for r in o.get(f"/roomplan/{sid}").json()["rooms"] if r["name"] == "Living room")
        labels = {p["category"]: p["category_label"] for p in liv["products"]}
        print("labels", labels)
        assert labels.get("bookshelves mahogany") == "Bookshelf" and all(lb and lb[0].isupper() and lb != lb.upper() or len(lb) <= 3 for lb in labels.values())
    finally:
        from gal2_borrow import give_back
        for col in ("card1_selections", "card1_vibe_skips", "card1_undo", "card1_audit", "roomplan_edits"):
            db[col].delete_many({"family_id": f["family"]})
        give_back(f["borrow"])
