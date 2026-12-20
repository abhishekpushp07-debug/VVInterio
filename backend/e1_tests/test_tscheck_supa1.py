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


def test_switches_and_mirror_refuses():  # STO3: uploads no longer depend on the switch (see test_tscheck_sto3.py)
    o = client_for("owner@vvinterio.test")
    h = o.get("/storage/supabase/health").json()
    assert h["switches"]["mirror"] is False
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
