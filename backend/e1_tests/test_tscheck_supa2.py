"""SUPA2 — 7-day uploads trial + Where files landed. Uses the separate test trial (trial:tscheck), the test clock header and tscheck/ keys only;
the real preview trial is never touched. Tiny files plus one ~5 MB timing image, all deleted at the end."""
import hashlib
import io
import os
import random
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402

__import__("dotenv").load_dotenv("/app/backend/.env")
_pid = subprocess.check_output("pgrep -f 'uvicorn server:app' | head -1", shell=True).decode().strip()
_env = dict(x.split("=", 1) for x in open(f"/proc/{_pid}/environ").read().split("\0") if "=" in x)
for _k in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"):
    os.environ.setdefault(_k, _env.get(_k, ""))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import storage  # noqa: E402
import supa1  # noqa: E402

NAME = "tscheck SUPA2"
T0 = datetime.now(timezone.utc).replace(microsecond=0)
TEXTS = []


def at(dt):
    return {"X-VV-Test-Now": dt.isoformat()}


DOWN = {"X-VV-Test-Supabase": "down"}


def jpg(i, size=(320, 240)):
    random.seed(i)
    b = io.BytesIO()
    Image.new("RGB", size, (random.randint(40, 230), random.randint(40, 230), random.randint(40, 230))).save(b, "JPEG")
    return b.getvalue()


def _cleanup():
    db = supa1._sdb
    for s in db.sites.find({"vv1": True, "test_only": True, "name": NAME}):
        for c in ("vv_items", "vv_categories", "units", "floors", "towers", "vv1_log", "models"):
            db[c].delete_many({"site_id": s["id"]})
        db.sites.delete_one({"id": s["id"]})
    db.supa1_state.delete_one({"id": "trial:tscheck:supa2"})


@pytest.fixture(scope="module")
def fx():
    _cleanup()
    o = client_for("owner@vvinterio.test")
    o.headers["X-VV-Test-Ns"] = "supa2"  # own test trial + rows, so parallel test files never collide
    p = o.post("/vv/projects", json={"name": NAME}).json()
    aq = next(t["id"] for t in p["towers"] if t["name"] == "Aqua")
    o.post(f"/vv/towers/{aq}/paste", json={"text": "101"})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{aq}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{aq}/models", json={"ref_unit_id": fl["101"]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": "Living room", "size_l": 14, "size_w": 11}]}).json()
    sp = m["spaces"][0]["id"]
    cat = o.post(f"/vv/models/{m['id']}/spaces/{sp}/categories", json={"names": ["Sofa"]}).json()["categories"][0]["id"]
    yield {"o": o, "site": p["project"]["id"], "mid": m["id"], "sp": sp, "cat": cat}
    o.post(f"/storage/supabase/trial/drop-site/{p['project']['id']}")
    _cleanup()


def pattern(fx, i, h=None, img=None):
    r = fx["o"].post(f"/vv/models/{fx['mid']}/spaces/{fx['sp']}/patterns", files=[("files", (f"p{i}.jpg", img or jpg(i), "image/jpeg"))], headers=h or {})
    assert r.status_code == 200, r.text
    return r


def files(fx, h=None, **q):
    r = fx["o"].get("/storage/supabase/trial/files", params=q, headers=h or {})
    assert r.status_code == 200, r.text
    TEXTS.append(r.text)
    return r.json()


def test_start_refused_when_unreachable_then_starts(fx):
    o = fx["o"]
    r = o.post("/storage/supabase/trial/start", headers={**DOWN, **at(T0)})
    assert r.status_code == 409 and "Supabase not reachable — trial not started" in r.text
    assert o.get("/storage/supabase/trial").json()["status"] is None
    t = o.post("/storage/supabase/trial/start", headers=at(T0)).json()
    assert t["status"] == "running" and t["days_left"] == 7 and t["new_uploads_on"]
    assert datetime.fromisoformat(t["ends_at"]) - datetime.fromisoformat(t["started_at"]) == timedelta(days=7) and "IST" in t["ends_ist"]
    assert supa1._sdb.supa1_state.find_one({"id": "trial:tscheck:supa2"})["status"] == "running"  # its own test record, never the real trial


def test_uploads_land_on_supabase_with_backup_and_folders(fx):
    o, h = fx["o"], at(T0 + timedelta(hours=1))
    t = time.perf_counter()
    big = io.BytesIO()
    Image.frombytes("RGB", (2400, 1800), os.urandom(2400 * 1800 * 3)).save(big, "JPEG", quality=95)
    assert big.tell() > 4_000_000
    pattern(fx, 1, h, big.getvalue())
    secs = time.perf_counter() - t
    assert secs <= 6, f"5 MB pattern upload took {secs:.1f}s"  # Q-1828 Must
    assert o.post(f"/vv/categories/{fx['cat']}/products", files=[("files", ("sofa.jpg", jpg(2), "image/jpeg"))], headers=h).status_code == 200
    b = io.BytesIO()
    Image.new("RGB", (400, 300), (200, 200, 190)).save(b, "PNG")
    assert o.post(f"/vv/models/{fx['mid']}/plans/2d", files={"file": ("plan.png", b.getvalue(), "image/png")}, headers=h).status_code == 200
    d = files(fx, h)
    types = {r["type"] for r in d["rows"]}
    assert {"Pattern", "Product", "Plan", "Plan thumbnail"} <= types
    for r in d["rows"]:
        assert r["landed"] == "Supabase" and r["backup"] is True and "IST" in r["at_ist"] and NAME in r["place"], r
        assert r["key"].startswith("tscheck/local/")  # environment folder; real preview files go under preview/
    assert [r["at"] for r in d["rows"]] == sorted([r["at"] for r in d["rows"]], reverse=True)
    pat = next(r for r in d["rows"] if r["type"] == "Pattern" and r["name"].startswith("p1.jpg · original"))
    rec = supa1._sdb.store_files.find_one({"id": pat["id"]})
    data, _ = storage.get_object(rec["path"])  # original quality: exact bytes back
    assert hashlib.sha256(data).hexdigest() == rec["sha256"] == hashlib.sha256(big.getvalue()).hexdigest()


def test_fallback_and_over_limit_rows(fx):
    pattern(fx, 3, {**DOWN, **at(T0 + timedelta(hours=2))})
    tok, ns = supa1.TEST.set(True), supa1.TEST_NS.set("supa2")
    lim = dict(supa1._lim)
    supa1._lim.update(at=time.time(), v=10)
    try:
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as fh:
            fh.write(b"z" * 100)
        supa1.put_file("sync/blobs/tscheck-big", fh.name, "video/mp4", "sync1:marine", "0" * 64)
    finally:
        supa1._lim.update(lim)
        supa1.TEST.reset(tok)
        supa1.TEST_NS.reset(ns)
    d = files(fx, at(T0 + timedelta(hours=3)))
    fb = [r for r in d["rows"] if r["landed"] == "Emergent fallback"]
    assert fb and all("unreachable" in r["reason"] for r in fb) and all(r["backup"] is None for r in fb)
    assert any(r["landed"] == "Emergent – over 50 MB" and r["type"] == "Sync import" for r in d["rows"])
    assert supa1._sdb.supa1_state.find_one({"id": "state"}, {"_id": 0, "last_warning": 1}).get("last_warning") is None  # tests never warn the real app


def test_totals_filters_and_csv(fx):
    o, h = fx["o"], at(T0 + timedelta(hours=3))
    d = files(fx, h)
    assert sum(v["files"] for v in d["totals"].values()) == d["total"] == len(d["rows"])
    s = files(fx, h, landed_on="Supabase")
    assert s["count"] == d["totals"]["Supabase"]["files"] == len(s["rows"])
    sp = files(fx, h, landed_on="Supabase", type="Pattern")
    assert sp["count"] == len(sp["rows"]) > 0 and all(r["type"] == "Pattern" and r["landed"] == "Supabase" for r in sp["rows"])
    c = o.get("/storage/supabase/trial/files.csv", headers=h)
    assert c.status_code == 200 and c.headers["content-type"].startswith("text/csv")
    lines = c.content.decode("utf-8-sig").strip().splitlines()
    assert lines[0].startswith("File,Type,Project / tower / model,Size (bytes),Landed on,Reason,Time (IST),Backup") and len(lines) == d["total"] + 1


def test_check_trial_files_and_served_from_backup(fx):
    o, h = fx["o"], at(T0 + timedelta(hours=4))
    c = o.post("/storage/supabase/trial/check", headers=h).json()
    assert c["checked"] > 0 and c["ok"] == c["checked"] and c["label"] == f"{c['checked']}/{c['checked']} OK"
    row = next(r for r in files(fx, h)["rows"] if r["type"] == "Product" and "original" in r["name"])
    rec = supa1._sdb.store_files.find_one({"id": row["id"]})
    w = supa1._s.post(f"{supa1._base()}/object/vv-assets/{rec['key']}", data=b"damaged", headers=supa1._h({"Content-Type": "image/jpeg", "x-upsert": "true"}), timeout=30)
    assert w.status_code == 200, (w.status_code, rec["key"], rec["store"])
    c = o.post("/storage/supabase/trial/check", headers=h).json()
    assert c["ok"] == c["checked"] - 1 and row["name"] in c["failing"]
    after = next(r for r in files(fx, h)["rows"] if r["id"] == row["id"])
    assert after["served_from_backup"] is True
    data, _ = storage.get_object(rec["path"])
    assert hashlib.sha256(data).hexdigest() == rec["sha256"]  # shown from its Emergent backup


def test_trial_end_keep_and_stop(fx):
    o = fx["o"]
    end = at(T0 + timedelta(days=7, minutes=1))
    t = o.get("/storage/supabase/trial", headers=end).json()
    assert t["status"] == "ended" and not t["new_uploads_on"]
    n = files(fx, end)["total"]
    pattern(fx, 4, end)
    d = files(fx, end)
    assert d["total"] > n and all(r["landed"] == "Emergent" for r in d["rows"][: d["total"] - n])
    assert o.post("/storage/supabase/trial/stop", headers=end).status_code == 409
    assert o.post("/storage/supabase/trial/keep", json={"on": True}, headers=end).json()["status"] == "kept_on"
    assert o.post("/storage/supabase/trial/stop", headers=end).json()["status"] == "stopped"
    first = next(r for r in d["rows"] if r["landed"] == "Supabase" and not r["served_from_backup"])
    data, _ = storage.get_object(supa1._sdb.store_files.find_one({"id": first["id"]})["path"])  # earlier Supabase files still display
    assert data
    o.post("/storage/supabase/trial/start", headers=at(T0 + timedelta(days=8)))
    assert o.post("/storage/supabase/trial/stop", headers=at(T0 + timedelta(days=8, hours=1))).json()["status"] == "stopped"
    m = files(fx, at(T0 + timedelta(days=8, hours=2)))["total"]
    pattern(fx, 5, at(T0 + timedelta(days=8, hours=2)))
    d = files(fx, at(T0 + timedelta(days=8, hours=2)))
    assert d["total"] > m and all(r["landed"] == "Emergent" for r in d["rows"][: d["total"] - m])


def test_roles_mirror_off_marine_unchanged_and_no_key():
    c = client_for("consultant@vvinterio.test")
    for u in ("/storage/supabase/trial", "/storage/supabase/trial/files", "/storage/supabase/trial/files.csv"):
        assert c.get(u).status_code == 403
        assert httpx.get(BASE + u, timeout=30).status_code == 401
    assert c.post("/storage/supabase/trial/start").status_code == 403
    o = client_for("owner@vvinterio.test")
    assert o.post("/storage/supabase/mirror/marine").status_code == 409
    assert supa1._sdb.exp_media.count_documents({"status": "stored", "collection": {"$in": [None, "marine"]}}) == 61
    assert supa1._sdb.exp_media.count_documents({"status": "stored", "$or": [{"sb_path": {"$ne": None}}, {"path": {"$regex": "^sb://"}}]}) == 0
    k = _env["SUPABASE_SERVICE_ROLE_KEY"][-30:]
    assert all(k not in t for t in TEXTS)
    for f in ("/var/log/supervisor/backend.err.log", "/var/log/supervisor/backend.out.log"):
        assert k not in open(f, errors="ignore").read()


def test_drop_site_deletes_only_that_fixture(fx):
    o = fx["o"]
    mine = supa1._sdb.store_files.count_documents({"area": {"$regex": f"^mod1:{fx['mid']}/"}})
    other = supa1._sdb.store_files.count_documents({"area": "sync1:marine", "key": {"$regex": "^tscheck/"}, "test_ns": "supa2"})
    assert mine > 0 and other > 0
    assert o.post(f"/storage/supabase/trial/drop-site/{fx['site']}").json()["deleted_records"] > 0
    assert supa1._sdb.store_files.count_documents({"area": {"$regex": f"^mod1:{fx['mid']}/"}}) == 0
    assert supa1._sdb.store_files.count_documents({"area": "sync1:marine", "key": {"$regex": "^tscheck/"}, "test_ns": "supa2"}) == other
    real = supa1._sdb.sites.find_one({"vv1": True, "test_only": {"$ne": True}}, {"_id": 0, "id": 1})
    if real:
        assert o.post(f"/storage/supabase/trial/drop-site/{real['id']}").status_code == 400
