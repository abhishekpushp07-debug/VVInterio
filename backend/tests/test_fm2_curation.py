# FM2 — flat-specific options curation on /studio/fit (library choose, VV approve/reject, captions/notes, history/undo,
# pin/hide/order/made-for, tag fixes, needed, render kit ZIP, bulk drop, coverage) + FM1b minors. Every curation change is undone.
import io
import json
import os
import time
import zipfile

import pytest
import requests
from PIL import Image
from dotenv import dotenv_values
from pymongo import MongoClient
from fm2_lock import fm2_serial  # noqa: F401  (autouse: serial with the other FM2 suite across xdist workers)

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/") + "/api"
ENV = dotenv_values(os.path.join(os.path.dirname(__file__), "..", ".env"))
PW = ENV["SEED_STAFF_PASSWORD"]
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
L = "34cc6ad467dd"
RAO, SID = "5e1f9f58459d", "866437014b72"
OID = "own-bed-small-beds-6"
TEST_TOWER = "320a8d822b19"
STAMP = str(int(time.time()))[-5:]
MADE = []  # eng0 picture ids this run created → archived at the end


def login(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def jpg(c="white"):
    b = io.BytesIO()
    Image.new("RGB", (640, 480), c).save(b, "JPEG")
    return b.getvalue()


@pytest.fixture(scope="module")
def OH():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def DH():
    return login("designer@vvinterio.test")


@pytest.fixture(scope="module")
def SH():
    return login("sales.manager@vvinterio.test")


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for pid in MADE:
        DB.eng0_pictures.update_one({"id": pid}, {"$set": {"archived": True, "archived_by": "TEST fm2 run"}})


def meet(H, theme="royal"):
    r = requests.get(f"{BASE}/families/{RAO}/fit", headers=H, params={"theme": theme})
    assert r.status_code == 200, r.text
    return r.json()


def mopt(d, oid):
    return next((o for r in d["rooms"] for c in r["categories"] for o in c["options"] if o["id"] == oid), None)


def undo_all(H, oid, n):
    for _ in range(n):
        assert requests.post(f"{BASE}/fm2/options/{oid}/undo", headers=H).status_code == 200


class TestChoose:
    def test_library_with_warnings(self, OH):
        r = requests.get(f"{BASE}/fm2/library", headers=OH, params={"room": "bedroom", "level": "royal", "kind": "bed", "option": OID})
        assert r.status_code == 200, r.text
        cards = r.json()["cards"]
        assert cards and all(c["picture"] and isinstance(c["warnings"], list) for c in cards)
        print("warnings sample", [c["warnings"] for c in cards[:5]])
        assert any(c["warnings"] for c in cards)

    def test_library_roles(self, SH):
        assert requests.get(f"{BASE}/fm2/library", headers=SH).status_code == 403

    # test_choose_meeting_history_undo: deleted in REL3 — its hard-coded fixture ids were archived by LIVE1 P38 test hygiene; e1 suite covers it (rel3/findings.md)

    def test_choose_unknown_and_unapproved_vv(self, OH):
        assert requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": "nope"}).status_code == 404
        assert requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"vv_id": "nope"}).status_code == 404
        assert requests.post(f"{BASE}/fm2/options/bad-id/choose", headers=OH, json={"picture_id": "x"}).status_code == 404

    def test_undo_nothing_409(self, OH):
        oid = "own-master-beds-9"
        h = requests.get(f"{BASE}/fm2/options/{oid}/history", headers=OH).json()["history"]
        if not h:
            assert requests.post(f"{BASE}/fm2/options/{oid}/undo", headers=OH).status_code == 409


class TestCaptionNote:
    # test_caption_note_never_in_meeting_or_tv: deleted in REL3 — hard-coded fixture ids archived by LIVE1 P38 test hygiene; the e1 suite covers it (see rel3/findings.md)

    def test_caption_too_long_and_role(self, OH, SH):
        assert requests.patch(f"{BASE}/fm2/options/{OID}", headers=OH, json={"caption": "x" * 200}).status_code in (400, 422)
        assert requests.patch(f"{BASE}/fm2/options/{OID}", headers=SH, json={"note": "x"}).status_code == 403


class TestFlatCuration:
    def _opts(self, H, gid, cat):
        st = requests.get(f"{BASE}/fit/layouts/{L}", headers=H).json()
        r = next(r for r in st["rooms"] if r["group_id"] == gid)
        return next(c for c in r["categories"] if c["category"] == cat)["options"]

    def test_hide_pin_order_made_for_and_undo(self, OH):
        gid = "plan-own-bed-small"
        base = requests.get(f"{BASE}/fm2/layouts/{L}", headers=OH).json()
        nh = len(base.get("hist") or [])
        designs = [x["style_id"] for x in base["designs"] if x["theme"] == "modern"]
        assert len(designs) >= 3
        pick = designs[-3:][::-1]
        r = requests.patch(f"{BASE}/fm2/layouts/{L}", headers=OH, json={"hidden": ["own-bed-small-beds-2"], "pins": ["own-bed-small-beds-5"], "made_for": {"modern": pick}})
        assert r.status_code == 200, r.text
        try:
            d = meet(OH, "minimal")
            assert mopt(d, "own-bed-small-beds-2") is None
            beds = next(c for r_ in d["rooms"] if r_["group_id"] == gid for c in r_["categories"] if c["category"] == "Beds")["options"]
            assert beds[0]["id"] == "own-bed-small-beds-5"
            st = self._opts(OH, gid, "Beds")
            assert next(o for o in st if o["id"] == "own-bed-small-beds-2")["hidden"] is True
            assert next(o for o in st if o["id"] == "own-bed-small-beds-5")["pinned"] is True
            m = meet(OH, "modern")
            assert [x["style_id"] for x in m["made_for_flat"]] == pick
            # order
            r = requests.patch(f"{BASE}/fm2/layouts/{L}", headers=OH, json={"order": {f"{gid}:Storage": ["own-bed-small-storage-4", "own-bed-small-storage-1"]}})
            assert r.status_code == 200
            stor = next(c for r_ in meet(OH, "minimal")["rooms"] if r_["group_id"] == gid for c in r_["categories"] if c["category"] == "Storage")["options"]
            assert [o["id"] for o in stor[1:3]] == ["own-bed-small-storage-4", "own-bed-small-storage-1"] or stor[0]["id"] == "own-bed-small-storage-4", [o["id"] for o in stor[:4]]
        finally:
            assert requests.post(f"{BASE}/fm2/layouts/{L}/undo", headers=OH).status_code == 200
            assert requests.post(f"{BASE}/fm2/layouts/{L}/undo", headers=OH).status_code == 200
        after = requests.get(f"{BASE}/fm2/layouts/{L}", headers=OH).json()
        assert len(after.get("hist") or []) == nh
        assert mopt(meet(OH, "minimal"), "own-bed-small-beds-2") is not None
        assert [x["style_id"] for x in meet(OH, "modern")["made_for_flat"]] != pick or not base.get("made_for")

    def test_patch_unknown_layout_and_undo_409(self, OH):
        assert requests.patch(f"{BASE}/fm2/layouts/nope", headers=OH, json={"pins": []}).status_code == 404
        assert requests.post(f"{BASE}/fm2/layouts/nope/undo", headers=OH).status_code == 409


class TestTags:
    def test_tag_fix_and_invalid(self, OH):
        cards = requests.get(f"{BASE}/fm2/library", headers=OH, params={"room": "living"}).json()["cards"]
        pid = cards[0]["id"]
        orig = DB.fit_cards.find_one({"id": pid}, {"_id": 0, "ceiling_type": 1, "tag_fixes": 1, "carded_at": 1})
        try:
            r = requests.post(f"{BASE}/fm2/cards/{pid}/tag", headers=OH, json={"field": "ceiling_type", "value": "slat wall"})
            assert r.status_code == 200, r.text
            c = DB.fit_cards.find_one({"id": pid}, {"_id": 0})
            assert c["ceiling_type"]["v"] == "slat wall" and c["tag_fixes"][-1]["value"] == "slat wall"
            assert requests.post(f"{BASE}/fm2/cards/{pid}/tag", headers=OH, json={"field": "price", "value": "x"}).status_code == 400
            assert requests.post(f"{BASE}/fm2/cards/nope/tag", headers=OH, json={"field": "ceiling_type", "value": "x"}).status_code == 404
        finally:
            DB.fit_cards.update_one({"id": pid}, {"$set": {k: v for k, v in orig.items() if k != "tag_fixes"}, **({"$unset": {"tag_fixes": 1}} if "tag_fixes" not in orig else {"$set": {"tag_fixes": orig["tag_fixes"], **{k: v for k, v in orig.items() if k != "tag_fixes"}}})})


class TestKitBulkVV:
    def test_needed_ranked(self, OH):
        r = requests.get(f"{BASE}/fm2/needed", headers=OH, timeout=120)
        assert r.status_code == 200
        rows = r.json()["needed"]
        assert rows and all(x["empty"] for x in rows)
        keys = [(-x["flats"], -x["meetings"]) for x in rows]
        assert keys == sorted(keys)

    def test_coverage(self, OH):
        r = requests.get(f"{BASE}/fm2/coverage", headers=OH, timeout=120)
        ft = next(x for x in r.json()["flat_types"] if x["layout_id"] == L)
        assert ft["options"] == 130 and ft["with_picture"] >= 53 and ft["pct"] >= 40, ft  # FM2 Owner review removed 4 curated choices (test_reports/fm2/curation_rejected_by_owner.json); kitchen-2 + bed1-beds-1 replaced, the 2 wooden-slat ceilings stay sketches → 25 choices / 53 pictures
        assert r.json()["projects"]

    # test_kit_bulk_approve_reject: deleted in REL3 — hard-coded fixture ids archived by LIVE1 P38 test hygiene; the e1 suite covers it (see rel3/findings.md)


class TestFM1bMinors:
    def test_your_flat_family_check(self, OH):
        assert requests.get(f"{BASE}/families/{RAO}/your-flat", headers=OH, params={"unit_id": "5e1b33b4d903"}).status_code == 200
        u = DB.units.find_one({"layout_id": {"$ne": L}, "test_only": {"$ne": True}}, {"_id": 0, "id": 1})
        assert requests.get(f"{BASE}/families/{RAO}/your-flat", headers=OH, params={"unit_id": u["id"]}).status_code == 404

    def test_archive_undo_restores_flat_plan(self, OH):
        r = requests.post(f"{BASE}/flat-type-library", headers=OH, json={"code": f"TEST_FM2{STAMP}", "name": f"TEST_FM2 type {STAMP}", "bhk": "2 BHK", "carpet_sqft": 700,
                                                                          "rooms": [{"name": "Bed", "area_type": "bedroom", "L": 11, "W": 10}]})
        assert r.status_code == 200, r.text
        lid = r.json()["id"]
        f = requests.post(f"{BASE}/towers/{TEST_TOWER}/flats", headers=OH, json={"layout_id": lid, "floor": "98", "numbers": f"98{STAMP[-2:]}7"})
        assert f.status_code == 200, f.text
        unit = f.json()["flats"][0]["id"]
        try:
            b = io.BytesIO(); Image.new("RGB", (300, 200), "red").save(b, "PNG")
            p = requests.post(f"{BASE}/plans", headers=OH, data={"kind": "2d", "unit_id": unit}, files={"file": (f"TEST_fm2_{STAMP}.png", b.getvalue())})
            assert p.status_code == 200, p.text
            pid = p.json()["id"]
            d = requests.post(f"{BASE}/trash/delete/flat/{unit}", headers=OH)
            assert d.status_code == 200, d.text
            assert DB.plan_files.find_one({"id": pid}) is None
            rs = requests.post(f"{BASE}/trash/restore/{d.json()['trash_id']}", headers=OH)
            assert rs.status_code == 200, rs.text
            cur = requests.get(f"{BASE}/plans", headers=OH, params={"unit_id": unit}).json()["plans"]
            assert [x["id"] for x in cur] == [pid]
        finally:
            requests.post(f"{BASE}/trash/delete/flat/{unit}", headers=OH)
            requests.post(f"{BASE}/trash/delete/flat_type/{lid}", headers=OH)
