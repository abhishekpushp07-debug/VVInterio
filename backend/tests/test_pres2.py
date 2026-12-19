# PRES2 — Mood posters (InDesign), World of Aesthetics room scenes + filters + hearts, Mood boards = colours per room, Review/PDF palette, TV payloads
import io
import os
import random

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/") + "/api"
ENV = dotenv_values("/app/backend/.env")
PW = ENV["SEED_STAFF_PASSWORD"]
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
AI0 = DB.ai_calls.count_documents({})  # TST1: ledger at module start
DEMO, RAO = "64591245f038", "5e1f9f58459d"
C1102 = "5c8e99951de3"  # Green Meadows C-1102 (test_only unit)
LABEL = "Colours for your home — your design sets the pieces, these boards set the colours"  # SIM2 REQ-990 plain words (supersedes the PRES2 wording)


def login(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def H():
    return login("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def fam(H):
    """TEST_ family on C-1102 with design minimal-1 chosen; deleted (by id) at the end."""
    mob = f"9{random.randint(100000000, 999999999)}"
    r = requests.post(f"{BASE}/families", headers=H, json={"name": "TEST_PRES2 colours", "mobile": mob, "unit_id": C1102})
    assert r.status_code == 200, r.text
    f = r.json()
    fid = f["id"]
    rooms = [x for x in f["flats"][0]["rooms"]]
    yield {"id": fid, "rooms": rooms, "unit": C1102}
    oh = login("owner@vvinterio.test")
    for s in DB.present_sessions.find({"family_id": fid}, {"id": 1}):
        requests.post(f"{BASE}/present/{s['id']}/end", headers=oh)
    DB.projects.delete_one({"id": fid})  # only the family this test created


def op(H, fid, body):
    v = requests.get(f"{BASE}/families/{fid}/colours", headers=H).json()["version"]
    return requests.patch(f"{BASE}/families/{fid}/selection", headers=H, json={"version": v, **body})


# --- Mood posters
class TestPosters:
    def test_posters_80(self, H):
        d = requests.get(f"{BASE}/families/{DEMO}/posters", headers=H).json()
        assert 0 < d["total"] == len(d["posters"]) == len({p["code"] for p in d["posters"]})  # TST1: live poster library (80 → grown)
        for p in d["posters"]:
            assert 4 <= len(p["colours"]) <= 6 and all(c["name"] and c["hex"].startswith("#") for c in p["colours"]), p["code"]
            assert p["levels"] and set(p["levels"]) <= {"minimal", "modern", "royal"}
            assert p["rooms"] and p["asset_id"]
        assert "hearts" in d and isinstance(d["version"], int)

    def test_min06_linked(self, H):
        d = requests.get(f"{BASE}/families/{DEMO}/posters", headers=H).json()
        m = next(p for p in d["posters"] if p["code"] == "MIN-06")
        assert m["name"] == "Chalk Linen" and any(x["style_id"] == "minimal-6" for x in m["designs"])

    def test_newest_render(self, H):
        d = requests.get(f"{BASE}/families/{DEMO}/posters", headers=H).json()
        for p in d["posters"][:10]:
            newest = DB.poster_renders.find({"board_code": p["code"], "asset_id": {"$ne": None}, "outdated": {"$ne": True}}).sort("version", -1).limit(1)[0]
            assert newest["id"] == p["id"], p["code"]

    def test_unauth_and_role(self):
        assert requests.get(f"{BASE}/families/{DEMO}/posters").status_code == 401
        assert requests.get(f"{BASE}/families/{DEMO}/posters", headers=login("estimator@vvinterio.test")).status_code == 403

    def test_unknown_family_404(self, H):
        assert requests.get(f"{BASE}/families/nope404/posters", headers=H).status_code == 404


# --- World of Aesthetics
class TestWoa:
    def test_scenes_only(self, H):
        d = requests.get(f"{BASE}/families/{DEMO}/inspiration", headers=H, params={"theme": "minimal", "level": "", "per": 500}).json()
        assert "Interior Library" not in d["counts"]
        allc = []
        for pg in range(0, (d["total"] // 24) + 1):
            allc += requests.get(f"{BASE}/families/{DEMO}/inspiration", headers=H, params={"theme": "minimal", "level": "", "page": pg}).json()["cards"]
        assert len(allc) == d["total"]
        assert {c["kind"] for c in allc} <= {"poster", "picture", "starter"}
        detail = {p["id"] for p in DB.pictures.find({"angle": "detail"}, {"id": 1})}
        assert not [c for c in allc if c["kind"] == "picture" and c["id"] in detail]

    def test_room_level_filter(self, H):
        d = requests.get(f"{BASE}/families/{DEMO}/inspiration", headers=H, params={"theme": "minimal", "room": "Bedroom", "level": "royal"}).json()
        assert d["total"] > 0 and d["room"] == "Bedroom" and d["level"] == "royal"
        assert all("Bedroom" in c["rooms"] and "royal" in c["levels"] for c in d["cards"])

    def test_all_levels(self, H):
        a = requests.get(f"{BASE}/families/{DEMO}/inspiration", headers=H, params={"theme": "minimal", "level": ""}).json()
        m = requests.get(f"{BASE}/families/{DEMO}/inspiration", headers=H, params={"theme": "minimal"}).json()
        # 'All levels' chip sends level='' — should list every level (posters of all 3 levels), not fall back to theme
        n = requests.get(f"{BASE}/families/{DEMO}/posters", headers=H).json()["total"]
        assert a["level"] in (None, "all") and a["counts"]["Poster Studio"] == n, (a["level"], a["counts"], n)  # TST1: every level = every poster


# --- Hearts (insp_heart)
class TestHearts:
    def test_heart_toggle_persist(self, H, fam):
        v = {"kind": "poster", "id": "MIN-06", "title": "Chalk Linen"}
        import json
        r = op(H, fam["id"], {"op": "insp_heart", "value": json.dumps(v)})
        assert r.status_code == 200, r.text
        d = requests.get(f"{BASE}/families/{fam['id']}/posters", headers=H).json()
        assert "poster:MIN-06" in d["hearts"]
        r = op(H, fam["id"], {"op": "insp_heart", "value": json.dumps(v), "note": "off"})
        assert r.status_code == 200
        assert "poster:MIN-06" not in requests.get(f"{BASE}/families/{fam['id']}/posters", headers=H).json()["hearts"]

    def test_heart_bad(self, H, fam):
        assert op(H, fam["id"], {"op": "insp_heart", "value": '{"kind":"item","id":"x"}'}).status_code == 400
        assert op(H, fam["id"], {"op": "insp_heart", "value": "not json"}).status_code == 400


# --- Mood boards = colours per room
class TestColours:
    def test_demo_no_design(self, H):
        d = requests.get(f"{BASE}/families/{DEMO}/colours", headers=H).json()
        if d["chosen"]:
            pytest.skip("PRES3 evidence: the proof family now has a design chosen")
        assert d["label"] == LABEL and d["chosen"] is False and d["hint"]
        assert d["rooms"] and all(1 <= len(r["boards"]) <= 12 for r in d["rooms"])

    def test_pick_edit(self, H, fam):
        d = requests.get(f"{BASE}/families/{fam['id']}/colours", headers=H).json()
        r0 = d["rooms"][0]
        b = r0["boards"][0]
        r = op(H, fam["id"], {"op": "palette_pick", "room_id": r0["room_id"], "value": b["code"]})
        assert r.status_code == 200, r.text
        d = requests.get(f"{BASE}/families/{fam['id']}/colours", headers=H).json()
        pal = next(x for x in d["rooms"] if x["room_id"] == r0["room_id"])["palette"]
        assert pal["board"] == b["code"] and [c["hex"] for c in pal["colours"]] == [c["hex"] for c in b["colours"]][:6]
        n = len(pal["colours"])
        hx = pal["colours"][0]["hex"]
        assert op(H, fam["id"], {"op": "palette_edit", "room_id": r0["room_id"], "value": hx, "note": "remove"}).status_code == 200
        d = requests.get(f"{BASE}/families/{fam['id']}/colours", headers=H).json()
        pal = next(x for x in d["rooms"] if x["room_id"] == r0["room_id"])["palette"]
        assert len(pal["colours"]) == n - 1 and hx not in [c["hex"] for c in pal["colours"]]
        assert op(H, fam["id"], {"op": "palette_edit", "room_id": r0["room_id"], "value": hx, "note": "add"}).status_code == 200
        d = requests.get(f"{BASE}/families/{fam['id']}/colours", headers=H).json()
        pal = next(x for x in d["rooms"] if x["room_id"] == r0["room_id"])["palette"]
        assert len(pal["colours"]) == n
        # colour not on board → 400
        assert op(H, fam["id"], {"op": "palette_edit", "room_id": r0["room_id"], "value": "#123456", "note": "add"}).status_code == 400
        # remove down to 1, then the last one is refused
        for c in pal["colours"][1:]:
            assert op(H, fam["id"], {"op": "palette_edit", "room_id": r0["room_id"], "value": c["hex"], "note": "remove"}).status_code == 200
        last = pal["colours"][0]["hex"]
        r = op(H, fam["id"], {"op": "palette_edit", "room_id": r0["room_id"], "value": last, "note": "remove"})
        assert r.status_code == 400 and "at least one" in r.text
        fam["room0"], fam["board0"] = r0, b

    def test_max6(self, H, fam):
        d = requests.get(f"{BASE}/families/{fam['id']}/colours", headers=H).json()
        r1 = d["rooms"][1]
        six = next((b for b in r1["boards"] if len(b["colours"]) == 6), None)
        if not six:
            pytest.skip("no 6-colour board in row")
        assert op(H, fam["id"], {"op": "palette_pick", "room_id": r1["room_id"], "value": six["code"]}).status_code == 200
        r = op(H, fam["id"], {"op": "palette_edit", "room_id": r1["room_id"], "value": six["colours"][0]["hex"], "note": "add"})
        assert r.status_code in (200, 400)  # already in palette → no-op or capped

    def test_errors(self, H, fam):
        rid = fam["rooms"][0]["room_id"]
        assert op(H, fam["id"], {"op": "palette_pick", "room_id": rid, "value": "NOPE-99"}).status_code == 404
        assert op(H, fam["id"], {"op": "palette_pick", "room_id": "ZZZ99", "value": "MIN-06"}).status_code == 400
        out = next((r for r in fam["rooms"] if r.get("scope") not in (None, "in")), None)
        unpicked = [r for r in requests.get(f"{BASE}/families/{fam['id']}/colours", headers=H).json()["rooms"] if not r["palette"]]
        if unpicked:
            assert op(H, fam["id"], {"op": "palette_edit", "room_id": unpicked[0]["room_id"], "value": "#FFFFFF", "note": "remove"}).status_code == 400

    def test_chosen_level_rows(self, H, fam):
        assert op(H, fam["id"], {"op": "choose", "style_id": "minimal-1"}).status_code == 200
        d = requests.get(f"{BASE}/families/{fam['id']}/colours", headers=H).json()
        assert d["chosen"] is True and d["level"] == "minimal" and "hint" not in d
        assert all("minimal" in b["levels"] for r in d["rooms"] for b in r["boards"])

    def test_review_and_pdf(self, H, fam):
        rv = requests.get(f"{BASE}/families/{fam['id']}/review", headers=H)
        assert rv.status_code == 200, rv.text
        rooms = rv.json().get("rooms") or []
        assert any(r.get("palette") for r in rooms), [list(r.keys()) for r in rooms][:1]
        c = requests.post(f"{BASE}/families/{fam['id']}/confirm", headers=H)
        assert c.status_code == 200, c.text
        ref = c.json()["ref"]
        pdf = requests.get(f"{BASE}/families/{fam['id']}/selections/{ref}/pdf", headers=H)
        assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
        import pymupdf
        txt = " ".join(p.get_text() for p in pymupdf.open(stream=pdf.content, filetype="pdf"))
        open("/app/test_reports/pres2/t1_confirm_check.pdf", "wb").write(pdf.content)
        assert "Colours ·" in txt or "Colours \u00b7" in txt, txt[:500]
        assert "COLOURS FOR THIS ROOM" in txt.upper()

    def test_tv_colours_and_posters(self, H, fam):
        s = requests.post(f"{BASE}/families/{fam['id']}/present", headers=H).json()
        sid = s["id"]
        r0 = fam["room0"]
        requests.patch(f"{BASE}/present/{sid}", headers=H, json={"chapter": "moodboards", "focus": {"room_id": r0["room_id"], "board": fam["board0"]["code"], "theme": "minimal"}})
        code = requests.post(f"{BASE}/present/{sid}/tv", headers=H).json()["code"]
        tok = requests.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
        d = requests.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
        txt = str(d)
        col = None

        def find(x, k):
            if isinstance(x, dict):
                if isinstance(x.get(k), dict):  # TST1: newer payloads also carry e.g. "colours": None on cards
                    return x[k]
                for v in x.values():
                    r = find(v, k)
                    if r is not None:
                        return r
            return None
        col = find(d, "colours")
        assert isinstance(col, dict) and col["board"]["code"] == fam["board0"]["code"] and col["label"] == LABEL
        assert all("boards" not in r for r in col["rooms"]) and "hint" not in col
        assert "mobile" not in txt
        requests.patch(f"{BASE}/present/{sid}", headers=H, json={"chapter": "indesign", "sub": "designs", "focus": {"theme": "minimal", "fit_mode": "posters", "poster": "MIN-06", "poster_level": "minimal"}})
        d = requests.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
        fit = find(d, "fit")
        assert fit and fit["mode"] == "posters" and fit["poster"]["code"] == "MIN-06" and len(fit["cards"]) <= 12
        # TV can fetch the poster image
        m = requests.get(f"{BASE}/public/tv/media/{fit['poster']['asset_id']}/large", params={"token": tok})
        assert m.status_code == 200, m.status_code
        requests.post(f"{BASE}/present/{sid}/end", headers=H)


def test_ai_calls_unchanged():
    import re  # QA1 (stale after FM2b): the owner-approved FM2b generation (fm2b_*) has its own ledger
    assert DB.ai_calls.count_documents({}) == AI0  # TST1: rule — this module adds no paid AI calls (the ledger grows only through Owner-approved runs)
