"""SUPA1 — Supabase connection, private bucket, plan limit, storage adapter, fallbacks, switches.
Only tiny tscheck/ objects are written to the real bucket and they are deleted at the end. No existing asset is copied or re-pointed."""
import hashlib
import os
import subprocess
import sys
import time
import uuid

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402

__import__("dotenv").load_dotenv("/app/backend/.env")
_pid = subprocess.check_output("pgrep -f 'uvicorn server:app' | head -1", shell=True).decode().strip()
_env = dict(x.split("=", 1) for x in open(f"/proc/{_pid}/environ").read().split("\0") if "=" in x)
for _k in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"):
    os.environ.setdefault(_k, _env.get(_k, ""))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import supa1  # noqa: E402
import storage  # noqa: E402


RUN = uuid.uuid4().hex[:8]


@pytest.fixture(scope="module", autouse=True)
def tagged():
    tok = supa1.TEST.set(True)
    yield
    supa1.TEST.reset(tok)
    mine = [r["key"] for r in supa1._sdb.store_files.find({"key": {"$regex": f"^tscheck/.*/t/{RUN}/"}, "store": "supabase"}, {"key": 1})]
    if mine:  # only this file's own objects + records (parallel test files keep theirs)
        supa1._s.delete(f"{supa1._base()}/object/vv-assets", json={"prefixes": mine}, headers=supa1._h(), timeout=60)
    supa1._sdb.store_files.delete_many({"key": {"$regex": f"^tscheck/.*/t/{RUN}/"}})


def test_verify_bucket_limit_and_no_key_leak():
    r = client_for("owner@vvinterio.test").post("/storage/supabase/verify?probe=0")  # no limit re-probe: it briefly changes the bucket limit
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["connected"] and d["bucket"]["id"] == "vv-assets" and d["bucket"]["public"] is False and d["bucket"]["bucket_limit"] is None
    assert d["project_ref"] == d["project_ref_from_url"] and d["file_limit_bytes"] >= 1024 * 1024
    assert d["round_trip"]["write_read_ok"] and d["round_trip"]["signed_url_ok"]
    k = _env["SUPABASE_SERVICE_ROLE_KEY"]
    assert k and k[-30:] not in r.text
    for f in ("/var/log/supervisor/backend.err.log", "/var/log/supervisor/backend.out.log"):
        assert k[-30:] not in open(f, errors="ignore").read()


def test_adapter_writes_supabase_with_record_and_emergent_copy():
    body = os.urandom(300)
    rec = supa1.put_bytes(f"t/{RUN}/a.bin", body, "application/octet-stream", "tscheck")
    assert rec["store"] == "supabase" and rec["path"].startswith("sb://vv-assets/tscheck/") and rec["emergent_path"] and rec["project_ref"] == supa1.project_ref()
    assert storage.get_object(rec["path"])[0] == body
    row = supa1._sdb.store_files.find_one({"path": rec["path"]})
    assert row["bytes"] == 300 and row["sha256"] == hashlib.sha256(body).hexdigest() and row["bucket"] == "vv-assets"


def test_unreachable_and_over_limit_fall_back_to_emergent():
    saved = dict(supa1._down)
    supa1._down.update(until=time.time() + 30, why="Supabase unreachable: test")
    try:
        rec = supa1.put_bytes(f"t/{RUN}/b.bin", b"x" * 50, "application/octet-stream", "tscheck")
        assert rec["store"] == "emergent" and "unreachable" in rec["reason"] and storage.get_object(rec["path"])[0] == b"x" * 50
    finally:
        supa1._down.update(saved)
    lim = dict(supa1._lim)
    supa1._lim.update(at=time.time(), v=10)
    try:
        rec = supa1.put_bytes(f"t/{RUN}/c.bin", b"y" * 50, "application/octet-stream", "tscheck")
        assert rec["store"] == "emergent" and "limit" in rec["reason"]
    finally:
        supa1._lim.update(lim)


def test_read_falls_back_to_emergent_copy_when_supabase_lacks_the_file():
    body = os.urandom(120)
    rec = supa1.put_bytes(f"t/{RUN}/d.bin", body, "application/octet-stream", "tscheck")
    supa1._s.delete(f"{supa1._base()}/object/vv-assets", json={"prefixes": [rec["path"].split("vv-assets/", 1)[1]]}, headers=supa1._h(), timeout=30)
    assert storage.get_object(rec["path"])[0] == body


def test_switches_start_off_and_mirror_refuses():
    o = client_for("owner@vvinterio.test")
    h = o.get("/storage/supabase/health").json()
    assert h["switches"] == {"new_uploads": False, "mirror": False}
    assert supa1._route(10, "pat1") == supa1.OFF  # VV uploads stay on Emergent while the switch is off
    r = o.post("/storage/supabase/mirror/marine")
    assert r.status_code == 409 and "switched off" in r.text
    assert client_for("consultant@vvinterio.test").put("/storage/supabase/switches", json={"new_uploads": True}).status_code == 403
    assert client_for("consultant@vvinterio.test").get("/storage/supabase/health").status_code == 403


def test_existing_media_urls_unchanged():
    a = httpx.get(f"{BASE}/exp/media/marine/route.json", timeout=30)
    assert a.status_code == 200 and a.headers["etag"]
    b = httpx.get(f"{BASE}/exp/media/marine/walk.glb", headers={"Range": "bytes=0-99"}, timeout=60)
    assert b.status_code == 206 and len(b.content) == 100 and b.headers["content-type"].startswith("model/gltf-binary")
    m = supa1._sdb.exp_media.count_documents({"status": "stored", "$or": [{"sb_path": {"$ne": None}}, {"path": {"$regex": "^sb://"}}]})
    assert m == 0  # nothing existing was copied or re-pointed
