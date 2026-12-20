"""STO3 — Supabase only: no Emergent backup copy, recorded fallbacks + Move later, the space guard, prefix isolation, SHA dedupe,
fake store for tests (zero real writes), Owner-only Clean up Supabase. No paid calls, no real file written."""
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402

__import__("dotenv").load_dotenv("/app/backend/.env")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import storage  # noqa: E402
import sto3  # noqa: E402
import supa1  # noqa: E402

RUN = uuid.uuid4().hex[:8]


def counters():
    return {k: v for k, v in (supa1._sdb.sto3_counters.find_one({"id": "writes"}, {"_id": 0, "id": 0}) or {}).items() if k.startswith("test_real_")}  # real work (HJ2) may write meanwhile


@pytest.fixture(scope="module", autouse=True)
def tagged():
    before = counters()
    tok = supa1.TEST.set(True)
    yield
    supa1.TEST.reset(tok)
    supa1._sdb.store_files.delete_many({"key": {"$regex": f"^tscheck/.*/sto3/{RUN}/"}})
    supa1._sdb.sto3_fake_files.delete_many({"path": {"$regex": f"/sto3/{RUN}/"}})
    assert counters() == before  # no real Emergent / Supabase write during this file


def test_uploads_go_to_supabase_only_no_emergent_copy():
    rec = supa1.put_bytes(f"sto3/{RUN}/a.bin", os.urandom(200), "application/octet-stream", "media")
    assert rec["store"] == "supabase" and rec["fake"] and rec["path"].startswith("fake://supabase/tscheck/") and "emergent_path" not in rec
    assert storage.get_object(rec["path"])[1] == "application/octet-stream"


def test_fallbacks_record_reason_and_wait_to_move():
    saved = dict(supa1._down)
    supa1._down.update(until=time.time() + 30, why="Supabase unreachable: test")
    try:
        rec = supa1.put_bytes(f"sto3/{RUN}/b.bin", b"x" * 40, "application/octet-stream", "media")
    finally:
        supa1._down.update(saved)
    assert rec["store"] == "emergent" and "unreachable" in rec["reason"] and rec["path"].startswith("fake://emergent/")
    lim = dict(supa1._lim)
    supa1._lim.update(at=time.time(), v=10)
    try:
        rec = supa1.put_bytes(f"sto3/{RUN}/c.bin", b"y" * 40, "application/octet-stream", "media")
    finally:
        supa1._lim.update(lim)
    assert rec["store"] == "emergent" and "limit" in rec["reason"]
    p = storage.put_object(f"vv-interio/sto3/{RUN}/d.bin", b"z", "text/plain")["path"]  # direct put_object callers go through the adapter too
    assert p.startswith("fake://supabase/tscheck/") and storage.get_object(f"vv-interio/sto3/{RUN}/d.bin")[0] == b"z"  # the caller's own path still reads
    assert storage._emergent_put(f"vv-interio/sto3/{RUN}/e.bin", b"z", "text/plain")["path"].startswith("fake://emergent/")


def test_space_guard_warns_at_80_and_switches_at_95(monkeypatch):
    monkeypatch.setattr(sto3, "plan_bytes", lambda: 1000)
    monkeypatch.setattr(sto3, "used_bytes", lambda: 940)
    assert sto3.space_reason(5) is None
    assert sto3.space_reason(20) == "Supabase space full"
    assert sto3.PLANS["free"] == 1024 ** 3 and sto3.PLANS["pro"] == 100 * 1024 ** 3 and sto3.WARN == 0.80 and sto3.FULL == 0.95
    assert sto3.DEFAULT_PLAN == "pro"  # Owner confirmed Pro 100 GB → warning at 80 GB, Emergent fallback at 95 GB


def test_prefixes_never_collide():
    assert supa1.HOME_ENV == "preview" or ".preview." not in (os.environ.get("APP_URL") or "")
    tok = supa1.TEST.set(False)
    try:
        for env, want in (("preview", "preview/"), ("live", "live/"), ("local", f"{supa1.HOME_ENV}/"), ("other", f"{supa1.HOME_ENV}/")):
            e = supa1.ENVF.set(env)
            assert supa1._scoped("hj/x.webp").startswith(want)
            supa1.ENVF.reset(e)
    finally:
        supa1.TEST.reset(tok)
    assert supa1._scoped("hj/x.webp").startswith("tscheck/")


def test_sha_dedupe_reuses_the_same_supabase_file():
    sha = uuid.uuid4().hex * 2
    key = f"tscheck/{supa1.HOME_ENV}/sto3/{RUN}/dedupe.bin"
    supa1._sdb.store_files.insert_one({"id": uuid.uuid4().hex, "key": key, "store": "supabase", "path": supa1.sb_path(key), "sha256": sha, "project_ref": supa1.project_ref(),
                                       "env": supa1.ENVF.get(), "deleted_at": None, "dedupe_of": None, "created_at": "2026-01-01"})
    assert supa1._dedupe(sha)["path"] == supa1.sb_path(key)
    assert supa1._dedupe("0" * 64) is None


def test_owner_endpoints_and_cleanup_guard():
    o, c = client_for("owner@vvinterio.test"), client_for("consultant@vvinterio.test")
    for u in ("/sto3/status", "/sto3/where", "/sto3/recent", "/sto3/cleanup"):
        assert c.get(u).status_code == 403
    s = o.get("/sto3/status").json()
    assert s["plan_gb"] > 0 and s["level"] in ("ok", "warn", "full") and "pending_move" in s
    w = o.get("/sto3/where").json()
    assert w["to"] in ("supabase", "emergent") and (w["to"] == "supabase") == (w["reason"] is None)
    r = o.get("/sto3/recent").json()["rows"]
    assert len(r) <= 10 and all(not x["file"].startswith("tscheck") for x in r)
    assert o.put("/sto3/plan", json={"plan": "custom"}).status_code == 422
    assert o.post("/sto3/cleanup", json={"confirm": "clean"}).status_code == 422
    assert o.post("/sto3/cleanup", json={"confirm": "CLEAN"}).status_code == 409  # test requests never delete
    d = o.get("/sto3/cleanup", timeout=300).json()
    assert set(d["groups"]) == {"HJ rejected / duplicate candidates", "GAL1 test / fake-site imports", "Rejected LIB1 crops", "tscheck/ leftovers"}


def test_cleanup_never_touches_unrecorded_media_or_referenced_keys():
    p = sto3.plan_cleanup()
    keys = [r["key"] for g in p["groups"].values() for r in g["rows"]]
    mine = {r["key"] for r in supa1._sdb.store_files.find({"key": {"$in": keys}, "store": "supabase"}, {"_id": 0, "key": 1})}
    assert set(keys) <= mine  # only keys this database's own records prove it wrote
    assert not any(f"/{n}/" in k for k in keys for n in sto3.NEVER)
    ids = {k.split("/")[k.split("/").index("catalogue") + 2] for k in keys if "catalogue" in k.split("/")}
    assert not (sto3._referenced(ids) & ids)
