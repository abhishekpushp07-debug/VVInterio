# SYNC1: incremental asset sync (REQ-1780..1787) against a local fake manifest server (no external calls); Marine stays 61/61.
import asyncio
import hashlib
import http.server
import json
import os
import sys
import threading
import uuid

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import client_for

load_dotenv("/app/backend/.env")
sys.path.insert(0, "/app/backend")
LOCAL = "http://localhost:8001/api"


class Fake:
    """Tiny manifest host: files[name] = bytes; manifest built from `meta` (what the manifest claims)."""

    def __init__(self, collection):
        self.collection, self.files, self.meta, self.revision = collection, {}, {}, 1
        fake = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _body(self):
                name = self.path.lstrip("/")
                if name == "manifest.json":
                    return json.dumps(fake.manifest()).encode(), "application/json"
                return fake.files.get(name), "application/octet-stream"

            def do_HEAD(self):
                b, t = self._body()
                self.send_response(200 if b is not None else 404)
                self.send_header("Content-Type", t)
                self.send_header("Content-Length", str(len(b or b"")))
                self.end_headers()

            def do_GET(self):
                b, t = self._body()
                if b is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", t)
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/manifest.json"

    def put(self, name, data, mime="image/jpeg", stable=None, claim=None):
        self.files[name] = data
        c = claim or data
        self.meta[name] = {"file": name, "bytes": len(c), "sha256": hashlib.sha256(c).hexdigest(), "mime": mime, "stableVariantId": stable or f"{self.collection}-{name}"}

    def manifest(self):
        vs = list(self.meta.values())
        return {"schemaVersion": 2, "collection": self.collection, "revision": self.revision, "fileCount": len(vs), "totalBytes": sum(v["bytes"] for v in vs),
                "assets": [{"id": v["stableVariantId"], "variants": [v]} for v in vs]}


@pytest.fixture(scope="module")
def mdb():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def col(mdb):
    c = f"tscheck-{uuid.uuid4().hex[:6]}"
    yield c
    sids = [s["id"] for s in mdb.sync_sources.find({"collection": c})]
    for k in ("exp_media", "sync_versions", "sync_checks", "sync_imports", "sync_log"):
        mdb[k].delete_many({"collection": c})
    mdb.sync_manifests.delete_many({"source_id": {"$in": sids}})
    mdb.sync_sources.delete_many({"collection": c})


def test_validate_rules():  # never a subset as a replacement; collection must match
    import sync1
    ok = {"schemaVersion": 2, "collection": "pearl", "fileCount": 1, "totalBytes": 3, "assets": [{"variants": [{"file": "a.jpg", "bytes": 3, "sha256": "a" * 64, "mime": "image/jpeg"}]}]}
    assert sync1.validate(ok, "pearl") == ([{"file": "a.jpg", "bytes": 3, "sha256": "a" * 64, "mime": "image/jpeg", "stable_id": "a.jpg", "path": None}], [])
    assert sync1.validate(ok, "olive")[1] == ["Manifest is for 'pearl', not 'olive'"]
    assert "fileCount 61 ≠ 1 files listed" in sync1.validate({**ok, "fileCount": 61}, "pearl")[1]
    assert sync1.validate({**ok, "schemaVersion": 1}, "pearl")[1] == ["Not a kit manifest (schemaVersion 2)"]
    bad = {**ok, "assets": [{"variants": [{"file": "../x", "bytes": 3, "sha256": "a" * 64, "mime": "x"}]}]}
    assert sync1.validate(bad, "pearl")[1][0].startswith("Bad or repeated file name")


def test_marine_source_unchanged():  # JRN-1340/1341/1347
    o = client_for("owner@vvinterio.test")
    s = next(x for x in o.get("/sync/sources").json()["sources"] if x["collection"] == "marine")
    assert (s["revision"], s["manifest_files"], s["files"], s["bytes"]) == (2, 61, 61, 184382924)
    c = o.post(f"/sync/sources/{s['id']}/check").json()
    assert c["counts"]["unchanged"] == 61 and c["bytes_to_fetch"] == 0 and not any(c["counts"][k] for k in ("new", "updated", "mismatch", "missing"))
    r = httpx.head(f"{LOCAL}/exp/media/marine/residence.glb", timeout=30)
    assert r.status_code == 200 and r.headers["content-type"].startswith("model/gltf-binary")


def test_roles_owner_only():  # JRN-1345
    for who in ("designer@vvinterio.test", "consultant@vvinterio.test", "frontdesk@vvinterio.test"):
        c = client_for(who)
        assert c.get("/sync/sources").status_code == 403
        assert c.post("/sync/sources", json={"collection": "x", "name": "X", "manifest_url": "https://example.com/m.json"}).status_code == 403
        assert c.post("/sync/sources/src-x/check").status_code == 403 and c.post("/sync/sources/src-x/import", json={"check_id": "c"}).status_code == 403


def test_http_source_refused(col):
    o = client_for("owner@vvinterio.test")
    r = o.post("/sync/sources", json={"collection": col, "name": "T", "manifest_url": "http://127.0.0.1:1/manifest.json"})
    assert r.status_code == 400 and "https" in r.json()["error"]["message"]


def test_fake_source_flow(col, mdb):  # JRN-1342/1343/1344/1346, Q-1780/1781
    import sync1
    o = client_for("owner@vvinterio.test")
    marine = httpx.get(f"{LOCAL}/exp/media/marine/route.json", timeout=30).content
    mpath = mdb.exp_media.find_one({"file": "route.json", "collection": "marine"})["path"]
    f = Fake(col)
    f.put("a.jpg", os.urandom(4000))
    f.put("b.jpg", os.urandom(5000))
    f.put("route-copy.json", marine, "application/json")
    me = {"name": "tscheck"}

    async def go():
        import supa1
        supa1.TEST.set(True)  # SUPA1: direct engine calls write under tscheck/ like test requests do
        out = {}
        s = await sync1.add_source(sync1.SourceIn(collection=col, name="Test source", manifest_url=f.url), me, allow_local=True)
        out["source"] = s
        src = await sync1.source(s["id"])
        c1 = await sync1.run_check(src, me)
        out["c1"] = c1["counts"]
        i1 = await sync1.approve(src, c1["id"], me, wait=True)
        out["i1"] = i1
        out["c2"] = (await sync1.run_check(src, me))["counts"]
        c2 = await db_last(src)
        out["i2"] = await sync1.approve(src, c2, me, wait=True)
        f.put("a.jpg", os.urandom(4100))  # same stable id, new bytes → v2
        f.revision = 2
        c3 = await sync1.run_check(src, me)
        out["c3"] = c3
        out["i3"] = await sync1.approve(src, c3["id"], me, wait=True)
        good = os.urandom(3000)
        f.put("b.jpg", os.urandom(3000), claim=good)  # same length, wrong bytes → fails on verify
        f.put("c.jpg", os.urandom(10), claim=os.urandom(900))  # length differs → mismatch at source
        f.revision = 3
        c4 = await sync1.run_check(src, me)
        out["c4"] = c4
        out["i4"] = await sync1.approve(src, c4["id"], me, wait=True)
        return out

    async def db_last(src):
        return (await sync1.db.sync_checks.find_one({"source_id": src["id"]}, sort=[("at", -1)]))["id"]

    # Isolated per test: a fresh loop and a fresh Motor client for every module this flow touches (never a loop another file closed)
    import sys as _s
    from motor.motor_asyncio import AsyncIOMotorClient
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    fresh = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    mods = {m: m.db for m in list(_s.modules.values()) if getattr(m, "__file__", "") and str(m.__file__).startswith("/app/backend/") and type(getattr(m, "db", None)).__name__ == "AsyncIOMotorDatabase"}
    try:
        for m in mods:
            m.db = fresh
        r = loop.run_until_complete(go())
    finally:
        for m, d in mods.items():
            m.db = d
        loop.close()
        asyncio.set_event_loop(__import__("conftest").LOOP)
    assert r["source"]["revision"] == 1 and r["source"]["manifest_files"] == 3
    assert r["c1"]["new"] == 3
    assert r["i1"]["counts"] == {"stored": 2, "linked": 1, "failed": 0, "skipped": 0} and r["i1"]["bytes_downloaded"] == 9000 and r["i1"]["by"] == "tscheck"
    assert mdb.exp_media.find_one({"collection": col, "file": "route-copy.json"})["path"] == mpath  # stored once, shared with Marine
    assert r["c2"]["unchanged"] == 3 and r["i2"]["counts"] == {"stored": 0, "linked": 0, "failed": 0, "skipped": 0} and r["i2"]["bytes_downloaded"] == 0  # Q-1780
    up = next(x for x in r["c3"]["rows"] if x["file"] == "a.jpg")
    assert up["status"] == "updated" and up["new_version"] == 2 and r["i3"]["counts"]["stored"] == 1
    got = httpx.get(f"{LOCAL}/exp/media/{col}/a.jpg", timeout=30)
    assert got.status_code == 200 and len(got.content) == 4100 and httpx.get(f"{LOCAL}/exp/media/{col}/a.jpg", headers={"Range": "bytes=0-9"}).status_code == 206
    vs = o.get(f"/sync/files/{col}/a.jpg/versions").json()["versions"]
    assert [(v["v"], v["current"]) for v in vs] == [(2, True), (1, False)]
    assert o.post(f"/sync/files/{col}/a.jpg/restore", json={"v": 1}).json()["current"] == 1
    assert len(httpx.get(f"{LOCAL}/exp/media/{col}/a.jpg", timeout=30).content) == 4000
    st = {x["file"]: x["status"] for x in r["c4"]["rows"]}
    assert st["b.jpg"] == "updated" and st["c.jpg"] == "mismatch"
    res = {x["file"]: x for x in r["i4"]["rows"]}
    assert res["b.jpg"]["result"] == "failed" and res["b.jpg"]["reason"].startswith("source sent 3,000 bytes") and res["c.jpg"]["result"] == "failed"
    assert len(httpx.get(f"{LOCAL}/exp/media/{col}/b.jpg", timeout=30).content) == 5000  # current kept
    assert not mdb.exp_media.find_one({"collection": col, "file": "c.jpg"})
    sid = r["source"]["id"]
    assert o.patch(f"/sync/sources/{sid}", json={"manifest_url": "http://example.com/m.json"}).status_code == 400  # https only
    assert o.patch(f"/sync/sources/{sid}", json={"manifest_url": "https://127.0.0.1:1/m.json"}).status_code == 400  # unreachable / invalid → not saved
    assert mdb.sync_sources.find_one({"id": sid})["manifest_url"] == f.url
    assert client_for("designer@vvinterio.test").patch(f"/sync/sources/{sid}", json={"manifest_url": "https://x.example/m.json"}).status_code == 403
    rep = o.get(f"/sync/imports/{r['i4']['id']}/report.md").text
    assert "Approved by tscheck" in rep and "failed 2" in rep and "| b.jpg | failed |" in rep
    log = o.get(f"/sync/sources/{r['source']['id']}/log").json()
    assert {x["kind"] for x in log["log"]} >= {"source", "check", "approve", "import", "restore"} and len(log["imports"]) == 4
    assert mdb.exp_media.count_documents({"collection": "marine", "status": "stored"}) == 61  # Marine untouched
    for k in ("assignments", "spec_items", "vv_items"):  # the engine never touches VV data
        assert mdb[k].count_documents({"sync_import": {"$exists": True}}) == 0
    f.srv.shutdown()
