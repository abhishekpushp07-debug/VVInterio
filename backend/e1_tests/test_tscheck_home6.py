"""HOME H6 backend checks: link guard (REQ-3148), test pages off in production (REQ-3149), rate limit (REQ-3151), Zoom memory only (REQ-3152),
retention (REQ-3153), tolerant parser (REQ-3147). TEST-ONLY fixture: home1/fixture.json."""
import json
import re
import os
import subprocess
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import BASE, client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

FX = json.load(open("/app/memory/product/home1/fixture.json"))
A, C = FX["a"], FX["c"]
EXT = FX["tsite"].split("/api/")[0]


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def py(code):
    r = subprocess.run([sys.executable, "-c", "import sys, asyncio; sys.path.insert(0, '/app/backend')\nfrom dotenv import load_dotenv; load_dotenv('/app/backend/.env')\n" + code],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_own_and_private_links_refused(o):  # REQ-3148
    mid = C["model"]
    try:
        bad = {f"{EXT}/api/health": "this app itself", f"{EXT}/vv/models": "this app itself",
               "https://127.0.0.1.nip.io/site": "private or local", "https://169.254.169.254.nip.io/": "private or local", "https://10.0.0.8.nip.io/": "private or local"}
        for url, why in bad.items():
            r = o.put(f"/vv/models/{mid}/home-link", json={"url": url})
            assert r.status_code == 400 and why in r.json()["error"]["message"], (url, r.text)
        assert o.put(f"/vv/models/{mid}/home-link", json={"url": FX["tsite"]}).status_code == 200  # preview test mode: the T-site only
        assert o.put(f"/vv/models/{mid}/home-link", json={"url": FX["olive"]}).status_code == 200
    finally:
        o.delete(f"/vv/models/{mid}/home-link")


def test_production_refuses_own_preview_and_tsite():  # REQ-3148/3149 with the app's own production rule (gal1.production)
    r = py("""
import home6
from core import AppError
class Q:
    def __init__(s, host): s.headers = {"host": host}
out = {}
for name, url in (("tsite", "https://vvinterio.com/api/home1/tsite#living/1"), ("own", "https://vvinterio.com/vv"), ("preview", "https://x.preview.emergentagent.com/api/home1/tsite"),
                  ("olive", "https://vv-interio-olive-colour-studio.groovyvole65536.chatgpt.site/")):
    try:
        asyncio.run(home6.guard_link(url, Q("vvinterio.com"))); out[name] = "ok"
    except AppError as e:
        out[name] = e.status
try:
    home6.test_pages_on(Q("vvinterio.com")); out["pages"] = "on"
except AppError as e:
    out["pages"] = e.status
home6.test_pages_on(Q("x.preview.emergentagent.com")); out["pages_preview"] = "on"
import json; print(json.dumps(out))""")
    assert r == {"tsite": 400, "own": 400, "preview": 400, "olive": "ok", "pages": 404, "pages_preview": "on"}, r
    for path in ("/api/home1/tsite", "/api/home1/tsite/deny", "/api/home1/tsite/hang"):  # a real request with a production host
        assert httpx.get(f"http://localhost:8001{path}", headers={"host": "vvinterio.com"}, timeout=20).status_code == 404
        assert httpx.get(f"http://localhost:8001{path}", timeout=10 if path.endswith("hang") else 20).status_code == 200 if not path.endswith("hang") else True


def test_rate_limit_and_tolerant_parser():  # REQ-3151 / REQ-3147
    r = py("""
import home6, home2
ok = [home6.rate_ok("t-sid") for _ in range(31)]
cols = home2.colours_of([["Teal", "2d7f7a"], ["Wall", "Sand", "#e6d5b8"], {"name": "Bad", "hex": "#zzz"}, " #ABC ", {"hex": 7}, "nonsense"])
fins = asyncio.run(home2.finishes_of([{"where": "Floor", "finish": "Walnut", "hex": "6b4a32"}, {"where": "Wall"}, {"nope": 1}, "x"]))
import json; print(json.dumps({"ok": ok.count(True), "last": ok[-1], "cols": cols, "fins": fins}))""")
    assert r["ok"] == 30 and r["last"] is False
    assert r["cols"] == [{"part": "", "name": "Teal", "hex": "#2D7F7A"}, {"part": "Wall", "name": "Sand", "hex": "#E6D5B8"}, {"part": "", "name": "", "hex": "#ABC"}]
    assert r["fins"] == [{"where": "Floor", "finish": "Walnut", "hex": "#6B4A32"}, {"where": "Wall", "finish": ""}]


def test_capture_with_variations_saves_clean_data(o):  # REQ-3147: string space, pairs, hex without #, no story, no swatches
    import io

    from PIL import Image
    sid = A["session"]
    buf = io.BytesIO()
    Image.new("RGB", (640, 400), (45, 127, 122)).save(buf, "JPEG")
    meta = {"reqId": f"h6-{time.time()}", "space": "Kitchen", "title": "Variation look", "link": f"{FX['tsite'].split('#')[0]}#kitchen/2/c1-2-3-4",
            "colours": [["Teal", "2d7f7a"], ["Bad", "#nothex"]], "finishes": [{"where": "Floor", "finish": "Walnut"}]}
    room = next(m["match"] for m in A["matches"] if m["id"] == "kitchen")
    r = o.post(f"/home2/{sid}/designs", data={"meta": json.dumps(meta), "room_id": room}, files={"picture": ("p.jpg", buf.getvalue(), "image/jpeg")})
    assert r.status_code == 200, r.text
    d = db.home_designs.find_one({"id": r.json()["design"]["id"]}, {"_id": 0})
    try:
        assert d["site_space"] == {"id": "Kitchen", "name": "Kitchen"} and d["colours"] == [{"part": "", "name": "Teal", "hex": "#2D7F7A"}]
        assert d["story"] == "" and d["finishes"] == [{"where": "Floor", "finish": "Walnut"}] and "Base64" not in json.dumps(d) and "data:" not in json.dumps(d)
    finally:
        o.delete(f"/home2/{sid}/designs/{d['id']}")
        db.home_designs.delete_one({"id": d["id"]})


def test_zoom_memory_only():  # REQ-3152: the Zoom TV picture lives in the process (15 min) — no collection, no storage call
    src = open("/app/backend/home4.py").read().split("# ---------- REQ-3112", 1)[1].split("# ---------- REQ-3107", 1)[0]
    assert "ZOOM_TTL, ZOOM_MAX = {}, 15 * 60" in src and "db." not in src.replace("db.present_sessions.update_one", "").replace("db.tv_links.find_one", "") and "storage" not in src


def test_retention_expires_only_unhearted_old_designs():  # REQ-3153 (dry-run listing of the existing tidy_orphans cleanup)
    from datetime import datetime, timedelta, timezone
    old = (datetime.now(timezone.utc) - timedelta(days=40)).isoformat()
    new = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat()
    rows = [{"id": "h6-old", "family_id": "h6-test", "removed_at": old}, {"id": "h6-new", "family_id": "h6-test", "removed_at": new},
            {"id": "h6-hearted", "family_id": "h6-test", "removed_at": old}]
    db.home_designs.insert_many([dict(x) for x in rows])
    db.card1_selections.insert_one({"id": "h6-sel", "family_id": "h6-test", "kind": "home", "key": "hdesign:h6-hearted"})
    try:
        r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '/app/backend'); from dotenv import load_dotenv; load_dotenv('/app/backend/.env'); import tidy_orphans, json; print(json.dumps([d['id'] for d in tidy_orphans.home_expired()]))"],
                           capture_output=True, text=True, timeout=120)
        ids = json.loads(r.stdout.strip().splitlines()[-1])
        assert "h6-old" in ids and "h6-new" not in ids and "h6-hearted" not in ids, ids
    finally:
        db.home_designs.delete_many({"family_id": "h6-test"})
        db.card1_selections.delete_many({"id": "h6-sel"})


def test_live_setup_home_section_req3156():
    """REQ-3156 · JRN-2356: Live setup → Home sites (status only, never blocks 'all done'): links, connected, last capture, errors 7 d."""
    from conftest import client_for
    r = client_for("owner@vvinterio.test").get("/live1/setup")
    assert r.status_code == 200
    s = next(x for x in r.json()["steps"] if x["id"] == "home")
    assert s["done"] is None and s["status_only"] and s["go"] == "/studio/home-sites"
    assert set(s["detail"]) == {"links", "connected", "last_capture", "errors_last_7_days"} and s["detail"]["connected"] <= s["detail"]["links"]
    assert s["label"] == "Home sites"  # the page adds "· status only" itself
    lc = s["detail"]["last_capture"]
    assert lc is None or re.fullmatch(r"\d{1,2} [A-Z][a-z]{2}, \d{1,2}:\d{2} (am|pm)", lc), lc  # friendly IST, not ISO


def test_live_setup_home_errors_are_real_only():
    """Home errors (7 d) skip test projects, gone records and 429 refusals; errors with no ids or on a real project count."""
    import uuid
    from datetime import datetime, timezone
    from conftest import client_for
    from uitest_live1_fixture import db
    fx = json.load(open("/app/memory/product/home1/fixture.json"))
    real_model = db.models.find_one({"site_id": {"$in": [x["id"] for x in db.sites.find({"vv1": True, "test_only": {"$ne": True}, "deleted_at": None})]}})["id"]
    now = datetime.now(timezone.utc).isoformat()
    tag = uuid.uuid4().hex[:8]
    rows = [{"path": f"/api/home2/{fx['a']['session']}/design", "ids": {"sid": fx['a']['session']}, "what": "HOME2 refused x"},  # test meeting
            {"path": "/api/home2/zzzz/design", "status": 429, "what": "HOME2 refused Too many saves in a minute"},  # rate limit
            {"path": "/api/home2/0123456789ab/design", "ids": {"sid": "0123456789ab"}, "what": "HOME2 gone"},  # gone record
            {"path": f"/api/vv/models/{real_model}/home-link", "ids": {"mid": real_model}, "what": "HOME1 real"},  # real project → counts
            {"path": "/api/home4/fonts.css", "what": "HOME4 no ids"}]  # no ids → counts
    o = client_for("owner@vvinterio.test")
    get = lambda: next(x for x in o.get("/live1/setup").json()["steps"] if x["id"] == "home")["detail"]["errors_last_7_days"]
    before = get()
    db.error_log.insert_many([{**r, "id": f"h6e-{tag}-{i}", "at": now} for i, r in enumerate(rows)])
    try:
        assert get() - before == 2
    finally:
        db.error_log.delete_many({"id": {"$regex": f"^h6e-{tag}-"}})
