"""HOME H1 (REQ-3028–3049, 3071–3074): the "InDesign in meeting" switch (default OFF, Owner only, data untouched), the per-model Home link
(https validation, roles, Edit / Delete / Undo / History), the Connected-check result + space matching, and the meeting resolver.
Fixture: memory/product/home1/fixture.json (uitest_home1_fixture.py). 0 paid AI."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402
import home1  # noqa: E402

FX = json.load(open("/app/memory/product/home1/fixture.json"))
A, B, C, NF = FX["a"], FX["b"], FX["c"], FX["noflat"]
BAD = "Paste the full https:// link of the Home site"


def ind_snap():
    return {"boards": sorted(json.dumps(x, sort_keys=True, default=str) for x in db.vv_items.find({"kind": "board"}, {"_id": 0})),
            "vibes": db.vibe_boards.count_documents({}), "board_hearts": db.card1_selections.count_documents({"key": {"$regex": "^(hboard|vibe|board):"}}),
            "versions": [json.dumps(v, sort_keys=True, default=str) for v in db.pre5_versions.find({}, {"_id": 0}).sort("id", 1)],
            "pdfs": db.meet3_pdf_jobs.count_documents({})}


@pytest.fixture(scope="module", autouse=True)
def guard():
    a0 = db.ai_calls.count_documents({"mock": {"$ne": True}})
    s0 = ind_snap()
    yield
    assert ind_snap() == s0  # Q-3034 / Q-3030: nothing in InDesign, versions or PDFs changed
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == a0


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def test_switch_default_off_owner_only_and_reversible(o):
    was = (db.settings.find_one({"id": "home1"}) or {}).get("indesign_in_meeting")
    assert not was  # REQ-3029: OFF unless the Owner turned it on
    assert o.get("/home1/settings").json() == {"indesign_in_meeting": False}
    assert o.get(f"/home1/meetings/{A['session']}").json()["indesign"] is False
    for who in ("designer", "consultant", "frontdesk", "estimator"):
        assert client_for(f"{who}@vvinterio.test").patch("/home1/settings", json={"indesign_in_meeting": True}).status_code == 403
    s0 = ind_snap()
    assert o.patch("/home1/settings", json={"indesign_in_meeting": True}).json()["indesign_in_meeting"] is True
    assert o.get(f"/home1/meetings/{A['session']}").json()["indesign"] is True
    assert ind_snap() == s0
    assert o.patch("/home1/settings", json={"indesign_in_meeting": False}).json()["indesign_in_meeting"] is False
    assert ind_snap() == s0  # OFF → ON → OFF: 0 boards / vibes / hearts / versions changed


@pytest.mark.parametrize("raw", ["vv-interio.site/home", "http://example.org/home", "javascript:alert(1)", "https://", "https://exa mple.org", "ftp://x.org/a",
                                 "https://user:pw@example.org/", "https://localhost/", "", "https://example.org/" + "a" * 2100])
def test_validation_refuses_non_https(o, raw):
    r = o.put(f"/vv/models/{C['model']}/home-link", json={"url": raw})
    assert r.status_code in (400, 422), r.text[:200]
    if r.status_code == 400:
        assert r.json()["error"]["message"] == BAD
    assert not db.models.find_one({"id": C["model"]}).get("home_link")


def test_link_crud_undo_history(o):
    mid = C["model"]
    r = o.put(f"/vv/models/{mid}/home-link", json={"url": "  https://Example.ORG/site/#living/2  "})
    assert r.status_code == 200, r.text
    assert r.json()["link"]["url"] == "https://example.org/site/#living/2" and r.json()["link"]["origin"] == "https://example.org"
    assert o.get(f"/home1/meetings/{C['session']}").json()["home"]["url"] == "https://example.org/site/#living/2"
    e = o.put(f"/vv/models/{mid}/home-link", json={"url": "https://other.example.org/"})  # Edit
    assert e.status_code == 200 and e.json()["link"]["origin"] == "https://other.example.org"
    assert o.post(f"/vv/changes/{e.json()['undo_id']}/undo").status_code == 200  # History: undo the edit
    assert db.models.find_one({"id": mid})["home_link"]["url"] == "https://example.org/site/#living/2"
    d = o.delete(f"/vv/models/{mid}/home-link")
    assert d.status_code == 200 and d.json()["removed"]
    assert o.get(f"/home1/meetings/{C['session']}").json()["home"] is None  # gone from the meeting
    assert o.delete(f"/vv/models/{mid}/home-link").status_code == 404
    row = db.vv1_log.find_one({"id": d.json()["undo_id"]})
    assert row["kind"] == "home_remove" and row["undo_until"] > row["at"]  # 30-day History restore
    assert o.post(f"/vv/changes/{d.json()['undo_id']}/undo").status_code == 200
    assert o.get(f"/home1/meetings/{C['session']}").json()["home"]["origin"] == "https://example.org"
    db.models.update_one({"id": mid}, {"$set": {"home_link": None}})  # Model C stays without a link


def test_roles(o):
    for who in ("consultant", "frontdesk", "estimator"):
        c = client_for(f"{who}@vvinterio.test")
        assert c.put(f"/vv/models/{A['model']}/home-link", json={"url": "https://evil.example.org/"}).status_code == 403
        assert c.delete(f"/vv/models/{A['model']}/home-link").status_code == 403
        assert c.put(f"/vv/models/{A['model']}/home-link/match", json={"site_space": "puja", "model_space": None}).status_code == 403
    assert db.models.find_one({"id": A["model"]})["home_link"]["url"] == FX["tsite"]
    assert client_for("consultant@vvinterio.test").get(f"/vv/models/{A['model']}/home-link").status_code == 200
    d = client_for("designer@vvinterio.test")
    assert d.put(f"/vv/models/{A['model']}/home-link/match", json={"site_space": "puja", "model_space": None}).status_code == 200


def test_check_and_matching(o):
    mid = A["model"]
    assert o.put(f"/vv/models/{mid}/home-link/check", json={"url": "https://other.example.org/", "connected": True, "spaces": []}).status_code == 409
    sp = {s["name"]: s["id"] for s in db.models.find_one({"id": mid})["spaces"]}
    r = o.put(f"/vv/models/{mid}/home-link/check", json={"url": FX["tsite"], "connected": True, "spaces": [{"id": "living", "name": "Living & Dining"}, {"id": "master", "name": "Master Bedroom"},
                                                                                                         {"id": "kitchen", "name": "Kitchen"}, {"id": "puja", "name": "Puja Corner"}]})
    m = {s["id"]: s["match"] for s in r.json()["link"]["check"]["spaces"]}
    assert r.json()["link"]["check"]["connected"] and m["living"] == sp["Living room"] and m["master"] == sp["Master bedroom"] and m["kitchen"] == sp["Kitchen"] and m["puja"] is None
    assert o.put(f"/vv/models/{mid}/home-link/match", json={"site_space": "puja", "model_space": "nope"}).status_code == 400
    assert o.put(f"/vv/models/{mid}/home-link/match", json={"site_space": "ghost", "model_space": None}).status_code == 404
    assert o.put(f"/vv/models/{mid}/home-link/match", json={"site_space": "puja", "model_space": sp["Balcony"]}).status_code == 200
    again = o.put(f"/vv/models/{mid}/home-link/check", json={"url": FX["tsite"], "connected": True, "spaces": [{"id": "puja", "name": "Puja Corner"}, {"id": "living", "name": "Living & Dining"}]})
    assert {s["id"]: s["match"] for s in again.json()["link"]["check"]["spaces"]}["puja"] == sp["Balcony"]  # an override survives a re-check
    assert o.get(f"/vv/models/{mid}/home-link").json()["link"]["check"]["spaces"][0]["match"] == sp["Balcony"]
    o.put(f"/vv/models/{mid}/home-link/check", json={"url": FX["tsite"], "connected": True, "spaces": [{"id": "living", "name": "Living & Dining"}, {"id": "master", "name": "Master Bedroom"},
                                                                                                    {"id": "kitchen", "name": "Kitchen"}, {"id": "puja", "name": "Puja Corner"}]})
    assert o.put(f"/vv/models/{mid}/home-link/match", json={"site_space": "puja", "model_space": None}).status_code == 200


def test_auto_match_words():
    ms = [{"id": "l", "name": "Living room"}, {"id": "d", "name": "Dining"}, {"id": "m", "name": "Master bedroom"}, {"id": "k", "name": "Kids' bedroom"}]
    got = home1.auto_match([{"id": "a", "name": "Living & Dining"}, {"id": "b", "name": "MASTER BEDROOM"}, {"id": "c", "name": "Bedroom 2"}, {"id": "x", "name": "Puja"}], ms)
    assert got["a"] == "l" and got["b"] == "m" and got["c"] == "k" and "x" not in got


def test_resolver_meetings_and_pack(o):
    a = o.get(f"/home1/meetings/{A['session']}").json()["home"]
    assert a["url"] == FX["tsite"] and a["origin"] == FX["tsite"].split("/api/")[0] and a["connected"] is True and len(a["spaces"]) == 4
    b = o.get(f"/home1/meetings/{B['session']}").json()["home"]
    assert b["origin"] == "https://vv-interio-olive-colour-studio.groovyvole65536.chatgpt.site" and b["connected"] is True  # the Owner added VV Connect to OLIVE (29 Dec)
    assert o.get(f"/home1/meetings/{C['session']}").json()["home"] is None
    assert o.get(f"/home1/meetings/{NF['session']}").json()["home"] is None
    assert o.get(f"/vv/flats/{A['unit']}/pack").json()["home"]["url"] == FX["tsite"]
    assert o.get(f"/vv/flats/{C['unit']}/pack").json()["home"] is None
    assert client_for("estimator@vvinterio.test").get(f"/home1/meetings/{A['session']}").status_code == 403
    assert o.patch(f"/present/{A['session']}", json={"chapter": "home"}).json()["chapter"] == "home"


def test_tsite_and_openapi(o):
    import requests
    BASE = FX["tsite"].split("/api/")[0]  # the external preview address (ingress headers included)
    t = requests.get(f"{BASE}/api/home1/tsite", timeout=20)
    assert t.status_code == 200 and "TEST-ONLY" in t.text and "vv: \"home\", v: 1" in t.text and "x-frame-options" not in {k.lower() for k in t.headers}
    spec = requests.get(f"{BASE}/api/openapi.json", timeout=30)
    assert spec.status_code == 200 and "/api/home1/tsite" not in spec.json()["paths"] and "/api/vv/{kind}/{oid}/home-link" in spec.json()["paths"]


def test_instruction_text_single_source():
    req = open("/app/memory/product/hlink1/requirement.md").read()
    blocks, cur = [], []
    for x in req.splitlines() + [""]:
        if x.startswith("> "):
            cur.append(x[2:])
        elif cur:
            blocks.append("\n".join(cur))
            cur = []
    js = open("/app/frontend/src/home/vvConnect.js").read()
    body = js.split("VV_CONNECT_INSTRUCTION = `", 1)[1].split("`;", 1)[0]
    update = js.split("VV_CONNECT_UPDATE = `", 1)[1].split("`;", 1)[0]
    assert len(blocks) == 2 and body == blocks[0] and update == blocks[1]  # REQ-3038 / REQ-3074 / REQ-3127: the exact texts, one copy each in the code
    assert js.count(blocks[0][:60]) == 1 and js.count(blocks[1][:60]) == 1
    hits = [p for p, _, fs in os.walk("/app/frontend/src") for f in fs if f.endswith((".js", ".jsx")) and "Please add \"VV Connect\"" in open(os.path.join(p, f)).read()]
    assert len(hits) == 1


def test_tower_link_inherited_overridden_and_undo(o):
    """REQ-3082 / JRN-2292: the tower's Home link reaches every model without its own; a model's own link wins; delete + Undo."""
    tid, home = FX["tower"], lambda x: o.get(f"/home1/meetings/{x['session']}").json()["home"]
    try:
        for who in ("consultant", "frontdesk", "estimator"):
            assert client_for(f"{who}@vvinterio.test").put(f"/vv/towers/{tid}/home-link", json={"url": "https://tower.example.org/"}).status_code == 403
        assert o.put(f"/vv/towers/{tid}/home-link", json={"url": "http://tower.example.org/"}).status_code == 400
        r = o.put(f"/vv/towers/{tid}/home-link", json={"url": "https://tower.example.org/site/#living/1"})
        assert r.status_code == 200 and r.json()["link"]["url"] == "https://tower.example.org/site/#living/1"
        c = home(C)
        assert c["url"] == "https://tower.example.org/site/#living/1" and c["inherited"] is True
        assert home(A)["url"] == FX["tsite"] and home(B)["origin"].startswith("https://vv-interio-olive") and home(A)["inherited"] is False
        g = o.get(f"/vv/models/{C['model']}/home-link").json()
        assert g["link"]["inherited"] and g["link"]["tower_name"] and g["tower"]["has_link"]
        assert o.get(f"/vv/flats/{C['unit']}/pack").json()["home"]["url"] == c["url"]  # pack resolver: flat → model → tower
        ck = o.put(f"/vv/models/{C['model']}/home-link/check", json={"url": c["url"], "connected": True, "spaces": [{"id": "living", "name": "Living & Dining"}, {"id": "puja", "name": "Puja"}]}).json()
        sp = {s["name"]: s["id"] for s in db.models.find_one({"id": C["model"]})["spaces"]}
        assert {s["id"]: s["match"] for s in ck["link"]["check"]["spaces"]} == {"living": sp["Living room"], "puja": None}  # per model, against the tower link
        assert o.put(f"/vv/models/{C['model']}/home-link/match", json={"site_space": "puja", "model_space": sp["Balcony"]}).status_code == 200
        assert home(C)["matches"]["puja"] == sp["Balcony"] and not db.towers.find_one({"id": tid})["home_link"].get("matches")
        own = o.put(f"/vv/models/{C['model']}/home-link", json={"url": "https://own.example.org/"})
        assert own.status_code == 200 and home(C)["url"] == "https://own.example.org/" and home(C)["inherited"] is False  # the model's own link overrides
        assert o.delete(f"/vv/models/{C['model']}/home-link").status_code == 200 and home(C)["url"] == "https://tower.example.org/site/#living/1"
        d = o.delete(f"/vv/towers/{tid}/home-link")
        assert d.status_code == 200 and home(C) is None and home(A)["url"] == FX["tsite"] and home(B) is not None  # only inheriting models lose Home
        assert o.post(f"/vv/changes/{d.json()['undo_id']}/undo").status_code == 200
        assert home(C)["url"] == "https://tower.example.org/site/#living/1" and home(C)["matches"]["puja"] == sp["Balcony"]
    finally:
        db.towers.update_one({"id": tid}, {"$set": {"home_link": None}})
        db.models.update_one({"id": C["model"]}, {"$set": {"home_link": None}, "$unset": {"home_tower": ""}})
