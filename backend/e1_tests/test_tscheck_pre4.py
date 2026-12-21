"""PRE4 — Inspirational + WoA selectable: pool + From other homes by category, own items excluded, sha256 dedupe, labels, category / look hearts,
Replaced · Undo, Specific progress + row, Your picks with source, filters with counts, lazy rows, TV mirror, Coverage (Owner only), audit, no exposure."""
import os
import re
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_card1_fixture import db, drop  # noqa: E402
from uitest_pre4_fixture import make  # noqa: E402

NAME = "tscheck PRE4"


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    d = make(NAME)
    yield {"o": client_for("owner@vvinterio.test"), **d}
    drop(NAME)


def get(fx, tab="inspirational", who="A", **p):
    r = fx["o"].get(f"/card1/{fx[who]['session']}/{tab}", params=p or None)
    assert r.status_code == 200, r.text
    t = r.text
    assert "price" not in t.lower() and "₹" not in t and NAME not in t  # no prices, no family names
    return r.json()


def cards(d):
    return [c for g in d["groups"] for c in g["cards"]]


def heart(fx, c, rooms=None, whole=False, **kw):
    r = fx["o"].post(f"/card1/{fx['A']['session']}/heart", json={"key": c["key"], "kind": c["kind"], "title": c["title"], "asset_id": c.get("asset_id"), "img": c.get("img"),
                                                                 "source": c.get("source"), "rooms": rooms or [], "whole": whole, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def test_inspirational_groups_labels_own_excluded_dedupe(fx):
    d = get(fx, category="c:sofa", group="c:sofa")
    cs = cards(d)
    labels = {c["source"] for c in cs}
    assert "Pool" in labels and "From Pearl · Model P" in labels and "From Orion · Model O" in labels
    own = {i["id"] for i in db.vv_items.find({"owner_id": {"$in": [m["id"] for m in db.models.find({"name": "Model A", "site_id": fx["project"]})]}})}
    assert own and not any(c["key"].split(":", 1)[1] in own for c in cards(get(fx, group="c:sofa")))
    orion = [c for c in cs if c["source"] == "From Orion · Model O"]
    assert len(orion) == 1  # Orion's copy of Pearl's sofa (same sha256) is shown once
    shas = [db.vv_items.find_one({"id": c["key"].split(":", 1)[1]})["sha"] for c in cs if c["key"].startswith("product:")]
    assert len(shas) == len(set(shas))
    assert any(g["id"] == "other" for g in get(fx)["groups"])  # pool pictures with no category
    assert all(not re.search(r"\b(101|301|401)\b", c["source"] or "") for c in cs)  # no flat codes


def test_lazy_rows_and_filters_with_counts(fx):
    d = get(fx)
    big = next(g for g in d["groups"] if g["count"] > 12)
    assert len(big["cards"]) == 12
    full = next(g for g in get(fx, group=big["id"])["groups"] if g["id"] == big["id"])
    assert len(full["cards"]) == big["count"]
    kit = fx["spaces_A"]["Kitchen"]
    f = get(fx, room=kit, category="c:wardrobe")
    assert f["total"] == sum(g["count"] for g in f["groups"])
    assert next(x for x in d["rooms"] if x["id"] == kit)["count"] >= 0 and all("count" in x for x in d["categories"])
    first = cards(d)[:12]
    assert sum(1 for c in first if c.get("room_name")) >= 9  # Q-1851: ≥ 70% of the first 12 are for this flat's spaces


def test_pearl_sofa_counts_in_specific_then_pool_replaces_and_undo(fx):
    o, sa = fx["o"], fx["A"]["session"]
    liv = fx["spaces_A"]["Living room"]
    pearl = next(c for c in cards(get(fx, category="c:sofa", group="c:sofa")) if c["source"] == "From Pearl · Model P" and c["title"] == "Pearl sofa")
    assert pearl["category_name"] == "Sofa" and pearl["needs_category"]
    before = next(x for x in o.get(f"/card1/{sa}/inspo").json()["spaces"] if x["id"] == liv)["chosen"]
    r = heart(fx, pearl, [liv], category_name="Sofa")
    assert r["hearts"][pearl["key"]]["chip"] == "Living room"
    sp = o.get(f"/card1/{sa}/inspo", params={"space": liv}).json()
    assert next(x for x in sp["spaces"] if x["id"] == liv)["chosen"] == before + 1
    row = next(r for r in sp["space"]["categories"] if r["name"] == "Sofa")
    assert row["cards"][0]["key"] == pearl["key"] and row["cards"][0]["source"] == "From Pearl · Model P"
    pool = next(c for c in cards(get(fx, category="c:sofa", group="c:sofa")) if c["source"] == "Pool")
    r2 = heart(fx, pool, [liv], category_name="Sofa")
    assert r2["replaced"] and pearl["key"] not in r2["hearts"]
    u = o.post(f"/card1/{sa}/undo", json={"undo_id": r2["undo_id"]})
    assert u.status_code == 200 and pearl["key"] in u.json()["hearts"] and pool["key"] not in u.json()["hearts"]
    log = o.get(f"/card1/{sa}/audit").json()["entries"]
    acts = [e["action"] for e in log[:4]]
    assert acts[:3] == ["undo", "heart", "replaced"] and all(e["by"] and e["at"] and e["family_id"] for e in log[:3])
    sel = [x for x in o.get(f"/card1/{sa}/selections").json()["selections"] if x["key"] == pearl["key"]]
    assert sel and sel[0]["source"] == "From Pearl · Model P" and sel[0]["room"] == "Living room"  # Choose items / Summary "Your picks"


def test_pool_without_category_saved_with_chosen_category(fx):
    pic = next(c for c in cards(get(fx, group="other")) if c.get("needs_category") and not c.get("category_name"))
    r = heart(fx, pic, [fx["spaces_A"]["Study"]], category_name="Study table")
    row = next(x for x in fx["o"].get(f"/card1/{fx['A']['session']}/selections").json()["selections"] if x["key"] == pic["key"])
    assert row["category"] == "Study table" and row["category_id"] == "name:study table" and r["hearts"][pic["key"]]["chip"] == "Study"


def test_woa_cards_board_look_and_whole_home(fx):
    d = get(fx, "woa")
    cs = [c for g in d["groups"] if "ceiling" not in g["name"].lower() for c in g["cards"]]  # INSP6: with the False ceiling swap on, WoA's False ceiling shows Inspirational's
    assert cs and {c["source"] for c in cs} == {"World of Aesthetics"}
    boards = next(g for g in d["groups"] if g["id"] == "boards")["cards"]
    assert len(boards) >= 2 and all(b["look_ok"] for b in boards)
    b2 = fx["spaces_A"]["Bedroom 2"]
    r = heart(fx, boards[0], [b2], look=True)
    assert r["hearts"][boards[0]["key"]]["chip"] == "Bedroom 2 · Look"
    r = heart(fx, boards[1], whole=True)
    assert r["hearts"][boards[1]["key"]]["chip"] == "Whole home"
    item = next(c for c in cs if c["kind"] == "item")
    assert item["needs_category"]


def test_tv_mirrors_tab_room_and_labels(fx):
    o, sa = fx["o"], fx["A"]["session"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": o.post(f"/present/{sa}/tv").json()["code"]}).json()["token"]
    kit = fx["spaces_A"]["Kitchen"]
    t0 = time.time()
    o.patch(f"/present/{sa}", json={"chapter": "inspiration", "sub": "inspirational", "focus": {"p3_room": kit}})
    tv = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
    assert time.time() - t0 < 2 and tv["p3"]["tab"] == "Inspirational" and tv["p3"]["space"] == "Kitchen" and tv["p3"]["cards"]
    t = str(tv["p3"]).lower()
    assert "price" not in t and "staff" not in t and NAME.lower() not in t and all(c["label"] for c in tv["p3"]["cards"])
    assert httpx.get(f"{BASE}/public/tv/media/{tv['p3']['cards'][0]['asset_id']}/card", params={"token": tok}).status_code == 200
    o.patch(f"/present/{sa}", json={"sub": "woa", "focus": {}})
    tv = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
    assert tv["p3"]["tab"] == "World of Aesthetics" and tv["p3"]["space"] == "All rooms"
    o.post(f"/present/{sa}/tv/end")


def test_coverage_owner_only(fx):
    r = fx["o"].get("/vv/coverage", params={"include_tests": True})
    assert r.status_code == 200
    rows = [x for x in r.json()["rows"] if x["project"] == NAME]
    p = next(x for x in rows if x["tower"] == "Pearl" and x["model"] == "Model P")
    assert p["total"] == 14 and p["used_by_flats"] == p["total"] and p["shown_in_inspirational"] <= p["total"]
    o2 = next(x for x in rows if x["tower"] == "Orion")
    assert o2["total"] == 5 and o2["shown_in_inspirational"] <= o2["total"] - 1  # the image shared with Pearl counts once (across all projects)
    assert NAME not in str(fx["o"].get("/vv/coverage").json())  # test projects hidden by default
    assert client_for("consultant@vvinterio.test").get("/vv/coverage").status_code == 403


def test_isolation_family_b(fx):
    hb = fx["o"].get(f"/card1/{fx['B']['session']}/selections").json()["hearts"]
    assert not hb
