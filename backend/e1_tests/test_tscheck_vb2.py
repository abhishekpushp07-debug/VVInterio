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
    assert d["by_source"]["homevibe"] == ps["homevibe"]["included"] > 300 and d["by_source"]["design"] == ps["design"]["included"] > 50
    assert d["by_source"]["inspirational"] == 41 and d["by_source"]["palette"] == 60 and d["count"] >= 500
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
    assert len(every) == d["count"]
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
