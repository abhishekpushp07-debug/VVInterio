"""SUPA1 pocket 1 — Supabase connection, private bucket, plan per-file limit. Writes only a tiny tscheck/ object, deleted at once."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402


def _key():
    pid = subprocess.check_output("pgrep -f 'uvicorn server:app' | head -1", shell=True).decode().strip()
    env = dict(x.split("=", 1) for x in open(f"/proc/{pid}/environ").read().split("\0") if "=" in x)
    return env.get("SUPABASE_SERVICE_ROLE_KEY", "")


def test_verify_bucket_limit_and_no_key_leak():
    r = client_for("owner@vvinterio.test").post("/storage/supabase/verify")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["connected"] and d["bucket"]["id"] == "vv-assets" and d["bucket"]["public"] is False and d["bucket"]["bucket_limit"] is None
    assert d["file_limit_bytes"] >= 1024 * 1024 and d["round_trip"]["write_read_ok"] and d["round_trip"]["signed_url_ok"]
    assert all(x["bytes"] > d["file_limit_bytes"] for x in d["too_large_stay_on_emergent"])
    k = _key()
    assert k and k[-30:] not in r.text
    for f in ("/var/log/supervisor/backend.err.log", "/var/log/supervisor/backend.out.log"):
        assert k[-30:] not in open(f, errors="ignore").read()


def test_owner_only():
    assert client_for("consultant@vvinterio.test").get("/storage/supabase/health").status_code == 403
    h = client_for("owner@vvinterio.test").get("/storage/supabase/health")
    assert h.status_code == 200 and h.json()["usage"] is not None
