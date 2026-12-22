# FM2 round-2 retest: fast bulk drop + background card progress, REQ-918 share to ±4" twins (choose / history / undo / null),
# coverage after curation, cleanup checks. Every change is undone; test drops are archived (archived:true, test_only:true).
import io
import os
import random
import re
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
OID = "own-living-storage-4"          # not one of the 26 real curation choices; twins in fr-living-212x150 + fr-living-d-210x150
CURATED = {x["oid"] for x in __import__("json").load(open("/app/test_reports/fm2/curation_choices.json"))}
STATE = {}


def login(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def OH():
    return login("owner@vvinterio.test")


def photo(seed):
    random.seed(seed)
    im = Image.new("RGB", (1600, 1200), (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
    px = im.load()
    for _ in range(4000):
        px[random.randint(0, 1599), random.randint(0, 1199)] = (random.randint(0, 255),) * 3
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90)
    return b.getvalue()


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    DB.eng0_pictures.update_many({"method": {"$regex": "^bulk drop tscheck"}, "archived": {"$exists": False}},
                                 {"$set": {"archived": True, "test_only": True, "archived_by": "T1 fm2 retest"}})


def cur(oid):
    return DB.fit_cur.find_one({"oid": oid}, {"_id": 0}) or {}


# ---- 1 bulk drop speed + progress ----
class TestBulkDrop:
    def test_bulk_drop_20_fast_and_progress(self, OH):
        z = requests.get(f"{BASE}/fm2/layouts/{L}/kit.zip", headers=OH, timeout=120)
        assert z.status_code == 200, z.text[:200]
        names = zipfile.ZipFile(io.BytesIO(z.content)).namelist()
        codes = sorted({m.group(1) for n in names for m in [re.match(r"^(K[0-9A-F]{6})_", n)] if m})
        assert len(codes) >= 20, codes
        files = [("files", (f"tscheck_{c}.jpg", photo(i), "image/jpeg")) for i, c in enumerate(codes[:20])]
        t0 = time.time()
        r = requests.post(f"{BASE}/fm2/bulk-drop", headers=OH, files=files, timeout=120)
        dt = time.time() - t0
        print(f"bulk-drop 20 files took {dt:.1f}s")
        assert r.status_code == 200, r.text
        d = r.json()
        assert len(d["placed"]) == 20 and d["missed"] == [] and d["cards_total"] == 20 and d["job"]
        STATE["dt"] = dt
        assert dt <= 15, f"bulk drop took {dt:.1f}s"
        p0 = requests.get(f"{BASE}/fm2/bulk-drop/{d['job']}", headers=OH).json()
        assert p0["total"] == 20 and 0 <= p0["done"] <= 20
        # other APIs stay responsive while cards build
        t1 = time.time()
        assert requests.get(f"{BASE}/fm2/coverage", headers=OH, timeout=60).status_code == 200
        print(f"coverage during build {time.time() - t1:.1f}s")
        time.sleep(30)
        p1 = requests.get(f"{BASE}/fm2/bulk-drop/{d['job']}", headers=OH).json()
        print("progress", p0, p1)
        assert p1["done"] > p0["done"] or p1["done"] == p1.get("total", p1["done"])  # REL3: the build can now finish inside the 30 s
        assert requests.get(f"{BASE}/fm2/bulk-drop/nosuchjob", headers=OH).status_code == 404


# ---- 3 REQ-918 share ----
class TestShare:
    def test_share_choose_history_undo_null(self, OH):
        if (cur(OID) or {}).get("pic"):  # QA1 (c): an interrupted earlier run left a choice here; start from no choice so 'also used' must rise
            requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": None})
        before = cur(OID)
        snap = {d["oid"]: d for d in DB.fit_cur.find({}, {"_id": 0})}
        n_hist = len(before.get("hist") or [])
        lib = requests.get(f"{BASE}/fm2/library", headers=OH, params={"room": "living", "option": OID}).json()["cards"]
        p1, p2 = lib[0]["id"], lib[1]["id"]
        base = requests.get(f"{BASE}/fm2/options/{OID}/history", headers=OH).json()["also_used"]
        r = requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": p1})
        assert r.status_code == 200, r.text
        au = r.json()["also_used"]
        twins = list(DB.fit_cur.find({"shared_from": OID}, {"_id": 0}))
        print("base", base, "also_used", au, [t["oid"] for t in twins])
        try:
            assert twins, "no twin got the share"
            assert all(t["pic"] == {"kind": "picture", "id": p1} for t in twins)
            assert any(t["oid"].startswith("fr-") for t in twins)
            assert au > base
            assert requests.get(f"{BASE}/fm2/options/{OID}/history", headers=OH).json()["also_used"] == au
            assert requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": p2}).status_code == 200
            assert all(cur(t["oid"])["pic"]["id"] == p2 for t in twins)
            assert requests.post(f"{BASE}/fm2/options/{OID}/undo", headers=OH).status_code == 200
            assert cur(OID)["pic"]["id"] == p1 and all(cur(t["oid"])["pic"]["id"] == p1 for t in twins)
            # null un-shares
            r = requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": None})
            assert r.status_code == 200
            assert DB.fit_cur.count_documents({"shared_from": OID}) == 0
            assert all(cur(t["oid"]).get("pic") is None for t in twins)
            assert r.json()["also_used"] == base
            assert requests.post(f"{BASE}/fm2/options/{OID}/undo", headers=OH).status_code == 200  # back to p1 → re-shared
            assert DB.fit_cur.count_documents({"shared_from": OID}) == len(twins)
        finally:
            while len(cur(OID).get("hist") or []) > n_hist:
                requests.post(f"{BASE}/fm2/options/{OID}/undo", headers=OH)
            fixed = []
            for d in DB.fit_cur.find({}, {"_id": 0}):
                o = snap.get(d["oid"])
                if o is None:
                    if d.get("pic") or d.get("hist"):
                        fixed.append(d["oid"]); DB.fit_cur.delete_one({"oid": d["oid"]})
                elif {k: v for k, v in d.items() if k != "at"} != {k: v for k, v in o.items() if k != "at"}:
                    fixed.append(d["oid"]); DB.fit_cur.replace_one({"oid": d["oid"]}, o)
            print("restored by snapshot (residue the API left):", fixed)
        assert cur(OID).get("pic") == before.get("pic")
        assert DB.fit_cur.count_documents({"shared_from": OID}) == 0
        print("twin after its own undo:", STATE.get("tw_after_undo"))

    def test_twin_own_choice_then_undo_then_null(self, OH):
        if (cur(OID) or {}).get("pic"):  # QA1 (c): an interrupted earlier run left a choice here; start from no choice so 'also used' must rise
            requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": None})
        before = cur(OID)
        snap = {d["oid"]: d for d in DB.fit_cur.find({}, {"_id": 0})}
        n_hist = len(before.get("hist") or [])
        lib = requests.get(f"{BASE}/fm2/library", headers=OH, params={"room": "living", "option": OID}).json()["cards"]
        p1, p2 = lib[0]["id"], lib[1]["id"]
        base = requests.get(f"{BASE}/fm2/options/{OID}/history", headers=OH).json()["also_used"]
        r = requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": p1})
        assert r.status_code == 200, r.text
        au = r.json()["also_used"]
        twins = list(DB.fit_cur.find({"shared_from": OID}, {"_id": 0}))
        print("base", base, "also_used", au, [t["oid"] for t in twins])
        try:
            assert twins, "no twin got the share"
            assert all(t["pic"] == {"kind": "picture", "id": p1} for t in twins)
            assert any(t["oid"].startswith("fr-") for t in twins)
            assert au > base
            assert requests.get(f"{BASE}/fm2/options/{OID}/history", headers=OH).json()["also_used"] == au
            assert requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": p2}).status_code == 200
            assert all(cur(t["oid"])["pic"]["id"] == p2 for t in twins)
            assert requests.post(f"{BASE}/fm2/options/{OID}/undo", headers=OH).status_code == 200
            assert cur(OID)["pic"]["id"] == p1 and all(cur(t["oid"])["pic"]["id"] == p1 for t in twins)
            # twin's own choice wins
            tw = twins[0]["oid"]
            assert requests.post(f"{BASE}/fm2/options/{tw}/choose", headers=OH, json={"picture_id": p2}).status_code == 200
            assert cur(tw)["shared_from"] is None and cur(tw)["pic"]["id"] == p2
            assert requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": lib[2]["id"]}).status_code == 200
            assert cur(tw)["pic"]["id"] == p2, "own twin choice overwritten"
            assert requests.post(f"{BASE}/fm2/options/{OID}/undo", headers=OH).status_code == 200
            assert requests.post(f"{BASE}/fm2/options/{tw}/undo", headers=OH).status_code == 200
            STATE["tw_after_undo"] = cur(tw)
            # null un-shares
            r = requests.post(f"{BASE}/fm2/options/{OID}/choose", headers=OH, json={"picture_id": None})
            assert r.status_code == 200
            assert DB.fit_cur.count_documents({"shared_from": OID}) == 0
            assert all(cur(t["oid"]).get("pic") is None for t in twins)
            assert r.json()["also_used"] == base
            assert requests.post(f"{BASE}/fm2/options/{OID}/undo", headers=OH).status_code == 200  # back to p1 → re-shared
            assert DB.fit_cur.count_documents({"shared_from": OID}) == len(twins)
        finally:
            while len(cur(OID).get("hist") or []) > n_hist:
                requests.post(f"{BASE}/fm2/options/{OID}/undo", headers=OH)
            fixed = []
            for d in DB.fit_cur.find({}, {"_id": 0}):
                o = snap.get(d["oid"])
                if o is None:
                    if d.get("pic") or d.get("hist"):
                        fixed.append(d["oid"]); DB.fit_cur.delete_one({"oid": d["oid"]})
                elif {k: v for k, v in d.items() if k != "at"} != {k: v for k, v in o.items() if k != "at"}:
                    fixed.append(d["oid"]); DB.fit_cur.replace_one({"oid": d["oid"]}, o)
            print("restored by snapshot (residue the API left):", fixed)
        assert cur(OID).get("pic") == before.get("pic")
        assert DB.fit_cur.count_documents({"shared_from": OID}) == 0
        print("twin after its own undo:", STATE.get("tw_after_undo"))

    def test_curated_choices_untouched(self, OH):
        for oid in CURATED:
            assert (cur(oid).get("pic") or {}).get("kind") == "picture", oid


# ---- 5, 6 cleanup + coverage ----
class TestState:
    def test_coverage_owner_3bhk(self, OH):
        ft = next(x for x in requests.get(f"{BASE}/fm2/coverage", headers=OH).json()["flat_types"] if x["layout_id"] == L)
        print(ft)
        assert ft["pct"] >= 40 and ft["with_picture"] >= 53 and ft["options"] == 130  # FM2 Owner review removed 4 curated choices (test_reports/fm2/curation_rejected_by_owner.json); kitchen-2 + bed1-beds-1 replaced, the 2 wooden-slat ceilings stay sketches → 25 choices / 53 pictures

    def test_no_tscheck_fm2_layouts_and_card_clean(self):
        assert DB.layouts.count_documents({"name": {"$regex": "^tscheck-fm2", "$options": "i"}, "archived": {"$ne": True}}) == 0  # QA1: archived = test residue already put away
        assert not (DB.fit_cards.find_one({"id": "0b7666601fca"}, {"_id": 0, "tag_fixes": 1}) or {}).get("tag_fixes")
        # REL3: the curation_sheet.jpg artefact check was removed — test_reports artefacts were archived in REL3 P5
