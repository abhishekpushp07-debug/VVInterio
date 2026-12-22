"""LIVE1 P1–P9 API: missing-picture report (de-duplicated, real-read check), list/count/roles, Re-upload into the SAME asset (id + source_key kept,
new picture served, Undo restores the previous reference), Mark as gone, TEST WRITE GUARD, Live setup state + dismiss/looked per build, the import
job (progress ≤5 s, single run, failure in Crops → stage rollback + Ref → Retry resumes, Undo job) on the fixture bundle, and the job functions on a
throwaway DB (restart resume + idempotent re-run). 0 paid calls."""
import asyncio
import io
import os
import sys
import time

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db, standing  # noqa: E402

M1, M2 = "live1-missing-1", "live1-missing-2"


@pytest.fixture(scope="module")
def fx():
    f = standing()
    f["ai0"] = db.ai_calls.count_documents({"mock": {"$ne": True}})
    yield f
    standing()


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def de():
    return client_for("designer@vvinterio.test")


def png(color=(180, 120, 60)):
    b = io.BytesIO()
    Image.new("RGB", (300, 200), color).save(b, "PNG")
    return b.getvalue()


def test_report_is_deduplicated_and_checked_server_side(fx, o):
    assert o.get(f"/media/{M1}/card").status_code == 502
    for s in ("studio-image-library", "studio-image-library", "staff-woa"):
        r = o.post("/live1/missing", json={"asset_id": M1, "surface": s}).json()
        assert r == {"missing": True, "status": "missing"}
    rows = [x for x in o.get("/live1/missing").json()["rows"] if x["asset_id"] == M1]
    assert len(rows) == 1 and rows[0]["reports"] == 3 and sorted(rows[0]["surfaces"]) == ["staff-woa", "studio-image-library"] and rows[0]["title"].startswith("Brass")
    ok = next(a for a in db.assets.find({"source": "drm1", "variants.card.path": {"$regex": "^sb://vv-assets/preview/"}, "gone": {"$ne": True}}, {"_id": 0, "id": 1}).limit(20)
              if o.get(f"/media/{a['id']}/card").status_code == 200)
    assert o.post("/live1/missing", json={"asset_id": ok["id"], "surface": "x"}).json()["missing"] is False  # a file that reads is never logged
    assert db.media_missing.count_documents({"asset_id": ok["id"]}) == 0
    assert o.get("/live1/missing/count").json()["count"] >= 1


def test_roles(fx):
    for who, code in (("estimator@vvinterio.test", 403), ("consultant@vvinterio.test", 403), ("frontdesk@vvinterio.test", 403)):
        c = client_for(who)
        assert c.get("/live1/missing").status_code == code
        assert c.post(f"/live1/reupload/{M1}", files={"file": ("a.png", png(), "image/png")}).status_code == 403
        assert c.get("/live1/setup").status_code == 403 and c.get("/lib1/live/bundle/import-job").status_code == 403
    d = client_for("designer@vvinterio.test")
    assert d.get("/live1/missing").status_code == 200 and d.get("/live1/setup").status_code == 403


def test_reupload_keeps_id_and_key_and_undo_restores(fx, de, o):
    before = db.assets.find_one({"id": M1}, {"_id": 0})
    vids = [v["id"] for v in db.pre5_versions.find({"family_id": fx["family"]}, {"_id": 0, "id": 1})]  # exact fixture version ids only
    ver0 = {v["id"]: v.get("pdf_sha256") for v in db.pre5_versions.find({"id": {"$in": vids}}, {"_id": 0, "id": 1, "pdf_sha256": 1})}
    o.post("/live1/missing", json={"asset_id": M1, "surface": "studio-image-library"})
    r = de.post(f"/live1/reupload/{M1}", files={"file": ("new.png", png(), "image/png")})
    assert r.status_code == 200, r.text
    after = db.assets.find_one({"id": M1}, {"_id": 0})
    assert after["id"] == M1 and after["source_key"] == before["source_key"] and after["sha256"] == before["sha256"]
    assert after["variants"]["card"]["path"] != before["variants"]["card"]["path"]
    for v in ("card", "thumb", "large", "original"):
        assert o.get(f"/media/{M1}/{v}").status_code == 200
    assert db.lib1_inventory.find_one({"id": "live1-inv-missing"})["path"] == after["variants"]["card"]["path"]
    assert db.card1_selections.find_one({"id": "live1-heart-1"})["asset_id"] == M1  # the heart still points at the same asset → shows the new picture
    assert not [x for x in o.get("/live1/missing").json()["rows"] if x["asset_id"] == M1]
    u = de.post(f"/live1/reupload/undo/{r.json()['undo']}")
    assert u.status_code == 200
    back = db.assets.find_one({"id": M1}, {"_id": 0})
    assert back["variants"] == before["variants"] and back["id"] == M1
    assert o.get(f"/media/{M1}/card").status_code == 502
    assert {v["id"]: v.get("pdf_sha256") for v in db.pre5_versions.find({"id": {"$in": vids}}, {"_id": 0, "id": 1, "pdf_sha256": 1})} == ver0  # REQ-2473


def test_mark_as_gone_and_guard(fx, o):
    o.post("/live1/missing", json={"asset_id": M2, "surface": "gallery-admin"})
    assert o.post(f"/live1/missing/{M2}/gone").json()["ok"]
    assert not [x for x in o.get("/live1/missing").json()["rows"] if x["asset_id"] == M2]
    assert o.post("/live1/missing", json={"asset_id": M2, "surface": "x"}).json()["status"] == "gone"  # staff tiles: "Picture removed"
    assert db.assets.find_one({"id": M2}) is not None  # nothing deleted
    real = db.assets.find_one({"id": {"$not": {"$regex": "^live1-"}}}, {"_id": 0, "id": 1})["id"]
    assert o.post(f"/live1/reupload/{real}", files={"file": ("a.png", png(), "image/png")}).status_code == 409  # TEST WRITE GUARD


def test_live_setup_state_and_dismiss(fx, o):
    s = o.get("/live1/setup").json()
    assert s["label"] == "Preview" and [x["id"] for x in s["steps"]] == ["owner", "origin", "logo", "supabase", "import", "hj_import", "vibe_import", "vibe_504", "hj_count", "reader", "fresh", "looked"]  # LIVE1 P38 adds 4 steps
    st = {x["id"]: x for x in s["steps"]}
    assert st["owner"]["done"] is True and st["fresh"]["status_only"] and st["fresh"]["done"] is None and st["looked"]["manual"]
    assert all(x["go"].startswith("/") for x in s["steps"])
    db.settings.update_one({"id": "live1_setup"}, {"$unset": {"dismissed_version": 1}}, upsert=True)
    assert o.get("/live1/setup").json()["auto_show"] is True
    o.post("/live1/setup/dismiss")
    assert o.get("/live1/setup").json()["auto_show"] is False
    db.settings.update_one({"id": "live1_setup"}, {"$set": {"dismissed_version": "older-build"}})  # simulate a new deploy
    assert o.get("/live1/setup").json()["auto_show"] is True
    o.post("/live1/setup/looked", json={"done": True})
    assert {x["id"]: x for x in o.get("/live1/setup").json()["steps"]}["looked"]["done"] is True
    o.post("/live1/setup/looked", json={"done": False})
    o.post("/live1/setup/dismiss")


def wait_job(o, state=("done", "failed"), limit=120):
    t, last, gaps = time.time(), None, []
    while time.time() - t < limit:
        j = o.get("/lib1/live/bundle/import-job").json()["job"]
        if last and j["updated_at"] != last:
            gaps.append(time.time())
        last = j["updated_at"]
        if j["state"] in state:
            return j, gaps
        time.sleep(0.5)
    raise AssertionError("job did not finish")


def test_import_job_progress_single_run_failure_resume_undo(fx, o):
    r = o.post("/lib1/live/bundle/import-job", json={"confirm": "IMPORT", "slow": 0.15})
    assert r.status_code == 200, r.text
    jid = r.json()["id"]
    assert o.post("/lib1/live/bundle/import-job", json={"confirm": "IMPORT"}).status_code == 409  # REQ-2479
    seen = []
    t = time.time()
    while True:
        j = o.get("/lib1/live/bundle/import-job").json()["job"]
        seen.append((time.time(), j["updated_at"], j["pct"], j["stage"]))
        if j["state"] != "running":
            break
        time.sleep(0.5)
    assert j["state"] == "done" and j["pct"] == 100 and j["counts"]["copied"] == 600 and j["counts"]["crops"] == 800 and j["counts"]["boards"] == 400
    ups = sorted({u for _, u, _, _ in seen})
    from datetime import datetime
    gaps = [(datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() for a, b in zip(ups, ups[1:])]
    print("import updates:", len(ups), "max gap", max(gaps) if gaps else 0, "s, took", round(time.time() - t, 1))
    assert gaps and max(gaps) <= 5  # Q-2473
    assert len({s for *_, s in seen}) >= 3 and any(0 < p < 100 for _, _, p, _ in seen)
    assert db.lib1_inventory.find_one({"id": "live1-inv-0001"})["ai"]["tags"][0] == "fixture"
    st = {x["id"]: x for x in o.get("/live1/setup").json()["steps"]}
    assert st["import"]["done"] is True
    u = o.post(f"/lib1/live/bundle/undo-job/{jid}")
    assert u.status_code == 200
    uj, _ = wait_job(o)
    assert uj["kind"] == "undo" and uj["state"] == "done" and uj["counts"]["restored"] == 600
    assert db.lib1_inventory.find_one({"id": "live1-inv-0001"}).get("ai") is None and db.lib1_bundle_inv.count_documents({"_batch": jid}) == 0
    # failure in Crops: that stage rolled back, Ref shown, Retry resumes from Crops
    r = o.post("/lib1/live/bundle/import-job", json={"confirm": "IMPORT", "fail_at": "crops"})
    jid2 = r.json()["id"]
    j, _ = wait_job(o)
    assert j["state"] == "failed" and j["stage"] == "crops" and len(j["ref"]) == 8
    assert db.lib1_bundle_crops.count_documents({"_batch": jid2}) == 0  # the failing stage left nothing
    assert db.lib1_bundle_undo.count_documents({"batch": jid2}) == 600  # earlier stages kept
    assert o.post(f"/lib1/live/bundle/import-job/{jid2}/resume").status_code == 200
    j, _ = wait_job(o)
    assert j["state"] == "done" and db.lib1_bundle_crops.count_documents({"_batch": jid2}) == 800
    o.post(f"/lib1/live/bundle/undo-job/{jid2}")
    wait_job(o)
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == fx["ai0"]


def test_job_functions_on_a_throwaway_db_resume_and_rerun():
    import json
    from motor.motor_asyncio import AsyncIOMotorClient
    sys.path.insert(0, "/app/backend")
    import lib1_import
    bundle = json.load(open("/app/memory/product/live1/fixture_bundle.json"))

    async def go():
        cli = AsyncIOMotorClient(os.environ["MONGO_URL"])
        await cli.drop_database("vvtest_live1_import")
        t = cli["vvtest_live1_import"]
        try:
            await t.lib1_inventory.insert_many([{"id": f"live1-inv-{i:04d}", "owned": False, "ai": None, "rule": {"category": "vase"}, "staff": None} for i in range(600)])
            j = await lib1_import.start("import", "test", db=t, bundle=bundle, spawn=False)
            await t.lib1_import_jobs.update_one({"id": j["id"]}, {"$set": {"stage": "copy"}})  # as if the backend stopped mid-run after Read
            await lib1_import.s_read({**j, "bundle": bundle}, t, lib1_import.Ticker(t, {**j}))
            await lib1_import.run(j["id"], t)  # restart → resumes from Copy
            d = await t.lib1_import_jobs.find_one({"id": j["id"]})
            assert d["state"] == "done" and await t.lib1_bundle_undo.count_documents({"batch": j["id"]}) == 600
            await t.lib1_import_jobs.update_one({"id": j["id"]}, {"$set": {"state": "running", "stage": "copy"}})  # re-run a finished stage: idempotent
            await t.lib1_import_lock.insert_one({"_id": "single", "job": j["id"]})
            await lib1_import.run(j["id"], t)
            assert await t.lib1_bundle_undo.count_documents({"batch": j["id"]}) == 600 and await t.lib1_bundle_inv.count_documents({"_batch": j["id"]}) == 2400
            assert await t.lib1_bundle_crops.count_documents({"_batch": j["id"]}) == 800
        finally:
            await cli.drop_database("vvtest_live1_import")
    asyncio.run(go())
