"""VB2 P1–P10 (API, read only): every source in the merge, the quality gate with reasons, one entry per vibe, colour families (burgundy check),
room / style chips, LUX-22 found by 'burgundy', and no stored board / vibe_board record changed by reading."""
import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

sys.path.insert(0, "/app/backend")


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def boards(o):
    before = {"b": {b["id"]: h(b) for b in db.boards.find({}, {"_id": 0})}, "v": {b["id"]: h(b) for b in db.vibe_boards.find({}, {"_id": 0})}}
    d = o.get("/vb1/boards").json()
    s = o.get("/vb2/sources").json()
    after = {"b": {b["id"]: h(b) for b in db.boards.find({}, {"_id": 0})}, "v": {b["id"]: h(b) for b in db.vibe_boards.find({}, {"_id": 0})}}
    return d, s, before, after


def test_every_source_and_the_gate(boards):
    d, s, _, _ = boards
    ps = s["per_source"]
    assert ps["homevibe"]["included"] > 300 and ps["design"]["included"] > 50
    assert d["by_source"]["inspirational"] == 41 and d["by_source"]["palette"] == 60
    assert d["looks_total"] == ps["homevibe"]["included"] + ps["design"]["included"] + 41 + 60 >= 500  # every look; same titles share one card
    assert all(b["reason"] for b in s["boards"] if not b["included"]) and all(b["reason"] is None for b in s["boards"] if b["included"])
    assert set(k for p in ps.values() for k in p["excluded"]) <= {"no_picture", "not_loading", "too_small", "test", "rejected", "duplicate", "not_approved", "checking"}
    for b in s["boards"]:
        if b["included"]:
            assert min(b["w"], b["h"]) >= 800
    inc = {b["code"] for b in s["boards"] if b["included"]}
    gate = {g["asset_id"]: g for g in db.vb2_gate.find({}, {"_id": 0})}
    assert all(gate[b["asset_id"]]["ok"] for b in s["boards"] if b["code"] in inc)
    shas = [gate[b["asset_id"]]["sha"] for b in s["boards"] if b["code"] in inc]
    assert len(shas) == len(set(shas))  # Q-2491: no duplicate pictures


def test_one_entry_per_vibe_with_a_picture(boards):
    d, _, _, _ = boards
    every = {}
    for sec in d["sections"]:
        for v in sec["boards"]:
            every.setdefault(v["code"], v)
    assert len(every) == d["count"] < d["looks_total"]
    assert all(v["thumb_url"] for v in every.values() if not v["colours_only"])
    assert [s["key"] for s in d["sections"]][:7] == ["whole", "indian", "minimal", "modern", "royal", "curated", "palette"]


def test_burgundy_and_chips(boards):
    import vb2
    d, _, _, _ = boards
    every = {v["code"]: v for sec in d["sections"] for v in sec["boards"]}
    lux = every["LUX-22"]
    assert lux["title"] == "Burgundy Club" and "burgundy" in lux["colour_families"] and lux["family"] == "curated"
    assert vb2.colour_family("#5E1F2B") == "burgundy" and vb2.colour_family("#FFFFFF") == "white" and vb2.colour_family("#1F2E4D") == "navy"
    assert {c["key"] for c in d["chips"]["colour"]} >= {"burgundy", "beige", "grey"} and d["chips"]["room"] and d["chips"]["style"]
    q = [v for v in every.values() if "burgundy" in " ".join([v["title"], v["style"] or "", v["code"], *(v["colour_families"])]).lower()]
    assert "LUX-22" in {v["code"] for v in q}


def test_reading_changes_no_record(boards):
    _, _, before, after = boards
    assert before == after  # REQ-2496: VB2 is a read rule


def test_roles():
    for who in ("consultant@vvinterio.test", "estimator@vvinterio.test", "frontdesk@vvinterio.test"):
        assert client_for(who).get("/vb2/sources").status_code == 403
    assert client_for("designer@vvinterio.test").get("/vb2/sources").status_code == 200


def _fixture():
    return json.load(open("/app/memory/product/drm1/fixture.json"))["vb1"]


@pytest.mark.parametrize("code", ["VB-MB-208", "LUX-22"])
def test_use_this_vibe_for_home_vibe_and_design(o, code):
    f = _fixture()
    sid = f["session"]
    plan = o.get(f"/roomplan/{sid}").json()
    living = next(r for r in plan["rooms"] if r["name"] == "Living room")
    d = o.get(f"/vb1/boards/{code}").json()
    assert d["vibe"]["code"] and (d["in_board"] or d["also"]), d.get("empty")  # REQ-2493: products by room rules
    r = o.post(f"/card1/{sid}/heart", json={"key": f"board:{code}", "kind": "board", "title": d["vibe"]["title"], "asset_id": d["board"]["asset_id"],
                                             "rooms": [living["id"]], "planner": "vb1"})
    assert r.status_code == 200, r.text
    try:
        room = next(x for x in o.get(f"/roomplan/{sid}").json()["rooms"] if x["id"] == living["id"])
        vibe = [p for p in room["products"] if p["source"] == "vibe"]
        assert vibe, room.get("vibe")
        assert "price" not in json.dumps(room).lower()
    finally:
        o.post(f"/card1/{sid}/undo", json={"undo_id": r.json()["undo_id"]})


def test_looks_group_same_titles(o):
    d = o.get("/vb1/boards").json()
    titles = [v["title"].strip().lower() for s in d["sections"] if s["key"] != "palette" for v in {x["code"]: x for x in s["boards"]}.values()]
    every = {v["code"]: v for s in d["sections"] for v in s["boards"]}
    t = [v["title"].strip().lower() for v in every.values() if v["source"] != "palette"]
    assert len(t) == len(set(t))  # one card per title
    assert d["looks_total"] >= 500 and every["MB-207"]["looks"] > 1
    det = o.get("/vb1/boards/MB-207").json()
    assert len(det["looks"]) == every["MB-207"]["looks"] and sum(lk["on"] for lk in det["looks"]) == 1
    other = next(lk for lk in det["looks"] if not lk["on"])
    assert o.get(f"/vb1/boards/{other['code']}").json()["vibe"]["code"] == other["code"]
