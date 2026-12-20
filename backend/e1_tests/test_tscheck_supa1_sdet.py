"""SUPA1 SDET — read-only checks: health/verify, access control, switches off, marine media, secret safety. Writes nothing to Supabase except verify's own self-cleaning tscheck round trip."""
import json
import os
import subprocess
import sys

import httpx
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402

_pid = subprocess.check_output("pgrep -f 'uvicorn server:app' | head -1", shell=True).decode().strip()
_env = dict(x.split("=", 1) for x in open(f"/proc/{_pid}/environ").read().split("\0") if "=" in x)
KEY = _env.get("SUPABASE_SERVICE_ROLE_KEY", "")
MAN = json.load(open("/app/memory/product/exp6/manifest.json"))
FILES = [v for a in MAN["assets"] for v in a["variants"]]


def _db():
    __import__("dotenv").load_dotenv("/app/backend/.env")
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def test_health_and_verify_connected():
    c = client_for("owner@vvinterio.test")
    n0 = _db().store_files.count_documents({"key": {"$regex": "^tscheck/health-"}})  # TST1: only health/verify's own probe keys (other workers upload tscheck/ rows meanwhile)
    for r in (c.get("/storage/supabase/health"), c.post("/storage/supabase/verify")):
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["connected"] and d["project_ref"] == "pjmqdgsylfsnjfrmohhc"
        assert d["bucket"]["id"] == "vv-assets" and d["bucket"]["public"] is False
        assert d["file_limit_bytes"] >= 52428800  # the bucket/global limit set in the Supabase dashboard (200 MB since the Owner raised it)
        assert KEY and KEY[-30:] not in r.text
    assert _db().store_files.count_documents({"key": {"$regex": "^tscheck/health-"}}) == n0  # health / verify write no file rows


def test_access_control():
    cons = client_for("consultant@vvinterio.test")
    anon = httpx.Client(base_url=BASE, timeout=60)
    routes = [("get", "/storage/supabase/health", None), ("post", "/storage/supabase/verify", None),
              ("put", "/storage/supabase/switches", {"new_uploads": False, "mirror": False}),
              ("post", "/storage/supabase/mirror/marine", None), ("get", "/storage/supabase/mirror/marine", None)]
    for m, p, body in routes:
        kw = {"json": body} if body is not None else {}
        assert getattr(cons, m)(p, **kw).status_code == 403, (m, p)
        assert getattr(anon, m)(p, **kw).status_code == 401, (m, p)


def test_switches_off_mirror_409_no_supabase_records():
    c = client_for("owner@vvinterio.test")
    d = c.get("/storage/supabase/health").json()
    assert d["switches"]["mirror"] is False
    r = c.post("/storage/supabase/mirror/marine")
    assert r.status_code == 409, r.text
    sb = {"store": "supabase", "key": {"$not": {"$regex": "^tscheck/"}}}
    assert _db().store_files.count_documents({**sb, "area": "marine"}) == 0  # Mirror never ran
    # STO3: new uploads are Supabase only — no Emergent backup copy is made any more
    assert _db().store_files.count_documents({**sb, "created_at": {"$gte": "2026-12-20T16:40"}, "emergent_path": {"$nin": [None, ""]}, "moved_at": None}) == 0


def test_marine_media_serving():
    assert len(FILES) == 61
    c = httpx.Client(base_url=BASE, timeout=120)
    for f in FILES:
        r = c.request("HEAD", f"/exp/media/marine/{f['file']}")
        if r.status_code == 405:
            r = c.get(f"/exp/media/marine/{f['file']}", headers={"Range": "bytes=0-0"})
        assert r.status_code in (200, 206), (f["file"], r.status_code)
    glb = next(f for f in FILES if f["file"].endswith(".glb"))
    r = c.get(f"/exp/media/marine/{glb['file']}", headers={"Range": "bytes=0-99"})
    assert r.status_code == 206 and len(r.content) == 100
    assert r.headers["content-type"].startswith("model/gltf-binary")
    et = r.headers.get("etag")
    assert et
    r2 = c.get(f"/exp/media/marine/{glb['file']}", headers={"If-None-Match": et})
    assert r2.status_code == 304


def test_secret_not_in_frontend():
    r = httpx.get("http://localhost:3000/", timeout=60)
    assert KEY[-30:] not in r.text
    out = subprocess.run(["grep", "-rl", KEY[-30:], "/app/frontend/src", "/app/frontend/public"], capture_output=True, text=True)
    assert out.stdout.strip() == ""
    b = httpx.get("http://localhost:3000/static/js/bundle.js", timeout=120)
    if b.status_code == 200:
        assert KEY[-30:] not in b.text and "SERVICE_ROLE" not in b.text
